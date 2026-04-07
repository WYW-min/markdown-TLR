"""目录召回阶段的 mock 组件。"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import re

from markdown_title_repair.core.document import parse_markdown_lines
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import (
    CatalogRecallComponentProtocol,
    MapBatchMixin,
)
from markdown_title_repair.pipeline.stages.catalog_models import (
    CatalogRecallResult,
    CatalogRecallWindow,
)

CATALOG_TITLE_RE = re.compile(r"^(目录|目\s*录|contents?)$", re.IGNORECASE)
TOC_ENTRY_RE = re.compile(
    r"^(?:"
    r"第[一二三四五六七八九十百千\d]+(?:章|节|部分)"
    r"|[一二三四五六七八九十百千]+、"
    r"|（[一二三四五六七八九十百千]+）"
    r"|\d+(?:\.\d+)+"
    r"|\d+[\.、]"
    r")"
)
PAGE_NUMBER_RE = re.compile(r"(?:\.{2,}|…{2,}|\s{2,})\s*\d+\s*$|\s+\d+\s*$")


@dataclass(slots=True, frozen=True)
class CatalogRecallConfig:
    max_gap: int = 1


class MockCatalogRecallComponent(CatalogRecallComponentProtocol):
    """目录召回 mock 组件。"""

    def __init__(self, config: CatalogRecallConfig | None = None) -> None:
        self._config = config or CatalogRecallConfig()

    def run(self, markdown_text: str) -> CatalogRecallResult:
        """执行启发式目录召回。"""
        return recall_catalog(markdown_text, max_gap=self._config.max_gap)


class MockCatalogRecallBatchStage(MapBatchMixin):
    """目录召回的批量适配。"""

    stage_name = "catalog_recall"
    work_unit_scope = "document"

    def __init__(self, config: CatalogRecallConfig | None = None) -> None:
        self._component = MockCatalogRecallComponent(config)

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [
            BatchWorkItem(document.document_id, document.markdown_text)
            for document in batch_context.ordered_documents()
        ]

    def run_one(self, work_item: BatchWorkItem) -> CatalogRecallResult:
        return self._component.run(work_item.payload)

    def merge_one(
        self,
        batch_context: PipelineBatchContext,
        work_item: BatchWorkItem,
        result: CatalogRecallResult,
    ) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.recall_result = result
        document.record_stage_result(self.stage_name, result.to_dict())


def recall_catalog(markdown_text: str, *, max_gap: int = 1) -> CatalogRecallResult:
    """召回可能属于目录区域的候选窗口。"""
    lines = parse_markdown_lines(markdown_text)
    if not lines:
        return CatalogRecallResult(total_line_count=0, windows=())

    line_scores: dict[int, float] = {}
    line_reasons: dict[int, list[str]] = defaultdict(list)

    for line in lines:
        score = 0.0
        text = line.text.strip()
        if not text:
            continue

        if CATALOG_TITLE_RE.match(text):
            score += 4.0
            line_reasons[line.index].append("catalog_title")

        if TOC_ENTRY_RE.match(text):
            score += 1.5
            line_reasons[line.index].append("toc_pattern")

        if PAGE_NUMBER_RE.search(text):
            score += 1.0
            line_reasons[line.index].append("page_number_tail")

        if score > 0 and line.index <= max(10, int(len(lines) * 0.35)):
            score += 0.3
            line_reasons[line.index].append("early_section")

        if score > 0:
            line_scores[line.index] = score

    windows = _build_windows(lines, line_scores, line_reasons, max_gap=max_gap)
    return CatalogRecallResult(total_line_count=len(lines), windows=tuple(windows))


def _build_windows(
    lines,
    line_scores: dict[int, float],
    line_reasons: dict[int, list[str]],
    *,
    max_gap: int,
) -> list[CatalogRecallWindow]:
    candidate_indexes = sorted(line_scores)
    if not candidate_indexes:
        return []

    windows: list[CatalogRecallWindow] = []
    current_indexes: list[int] = [candidate_indexes[0]]

    for index in candidate_indexes[1:]:
        if index - current_indexes[-1] <= max_gap:
            current_indexes.append(index)
            continue
        windows.append(_make_window(lines, current_indexes, line_scores, line_reasons))
        current_indexes = [index]

    windows.append(_make_window(lines, current_indexes, line_scores, line_reasons))
    windows.sort(key=lambda item: (-item.score, item.start_line, item.end_line))
    return windows


def _make_window(
    lines,
    indexes: list[int],
    line_scores: dict[int, float],
    line_reasons: dict[int, list[str]],
) -> CatalogRecallWindow:
    start_line = indexes[0]
    end_line = indexes[-1]
    preview_lines = [lines[index].raw for index in indexes[:5]]
    reasons: list[str] = []
    for index in indexes:
        reasons.extend(line_reasons[index])

    unique_reasons = tuple(dict.fromkeys(reasons))
    return CatalogRecallWindow(
        start_line=start_line,
        end_line=end_line,
        score=round(sum(line_scores[index] for index in indexes), 3),
        signal_count=len(indexes),
        reasons=unique_reasons,
        preview="\n".join(preview_lines),
    )