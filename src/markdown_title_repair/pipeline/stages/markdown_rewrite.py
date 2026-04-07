"""Markdown 写回组件。"""

from __future__ import annotations

from markdown_title_repair.core.document import parse_markdown_lines, render_heading
from markdown_title_repair.core.models import (
    REASON_NORMALIZE_HEADING_LEVEL_BY_PATTERN,
    REASON_PROMOTE_PLAIN_NUMBERED_LINE,
    RepairDecision,
    RepairReason,
    TitleRepairConfig,
    TitleRepairResult,
)
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import MapBatchMixin
from markdown_title_repair.pipeline.stages.body_label import collect_heading_candidates
from markdown_title_repair.pipeline.stages.pattern_build import build_pattern_table_from_candidates


class MockMarkdownRewriteComponent:
    """Markdown 写回 mock 组件。"""

    def run(self, markdown_text: str, config: TitleRepairConfig) -> TitleRepairResult:
        return repair_markdown_text(markdown_text, config)


class MockMarkdownRewriteBatchStage(MapBatchMixin):
    """Markdown 写回的批量适配。"""

    stage_name = "markdown_rewrite"
    work_unit_scope = "document"

    def __init__(self, config: TitleRepairConfig | None = None) -> None:
        self._component = MockMarkdownRewriteComponent()
        self._config = config or TitleRepairConfig()

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [BatchWorkItem(document.document_id, document.markdown_text) for document in batch_context.ordered_documents()]

    def run_one(self, work_item: BatchWorkItem) -> TitleRepairResult:
        return self._component.run(work_item.payload, self._config)

    def merge_one(self, batch_context: PipelineBatchContext, work_item: BatchWorkItem, result: TitleRepairResult) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.repair_result = result
        document.record_stage_result(self.stage_name, serialize_rewrite_stage(result))


def repair_markdown_text(markdown_text: str, config: TitleRepairConfig) -> TitleRepairResult:
    lines = parse_markdown_lines(markdown_text)
    candidates = collect_heading_candidates(lines, config)
    pattern_table = build_pattern_table_from_candidates(candidates)
    pattern_levels = {row.pattern: row.level for row in pattern_table.rows}

    output_lines = [line.raw for line in lines]
    decisions: list[RepairDecision] = []

    for candidate in candidates:
        target_level = _resolve_target_level(candidate, pattern_levels)
        if target_level is None:
            continue

        repaired_line = render_heading(target_level, candidate.text)
        if repaired_line == candidate.original_line:
            continue

        output_lines[candidate.line_index] = repaired_line
        decisions.append(
            RepairDecision(
                line_index=candidate.line_index,
                original_level=candidate.original_level,
                repaired_level=target_level,
                reason=_build_reason(candidate),
            )
        )

    return TitleRepairResult(markdown_text="\n".join(output_lines), pattern_tables=[pattern_table], decisions=decisions)


def serialize_rewrite_stage(repair_result: TitleRepairResult) -> dict:
    payload = repair_result.to_dict()
    payload["decision_count"] = len(repair_result.decisions)
    return payload


def _resolve_target_level(candidate, pattern_levels: dict[str, int]) -> int | None:
    if candidate.numbering_pattern and candidate.numbering_pattern in pattern_levels:
        return pattern_levels[candidate.numbering_pattern]
    return candidate.original_level


def _build_reason(candidate) -> RepairReason:
    if candidate.original_level is None:
        return REASON_PROMOTE_PLAIN_NUMBERED_LINE
    return REASON_NORMALIZE_HEADING_LEVEL_BY_PATTERN