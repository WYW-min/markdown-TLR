"""正文标题候选判定组件。"""

from __future__ import annotations

from dataclasses import dataclass
import re

from markdown_title_repair.core.document import MarkdownLine
from markdown_title_repair.core.models import HeadingCandidate, PatternTable, TitleRepairConfig
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import MapBatchMixin

CHINESE_NUMERALS = "零〇一二三四五六七八九十百千万两"
TITLE_ENDING_PUNCTUATION = ("。", "，", "；", "!", "！", "?", "？")


@dataclass(slots=True, frozen=True)
class PatternMatch:
    pattern: str
    default_level: int


class MockBodyLabelComponent:
    """正文标题候选判定 mock 组件。"""

    def run(self, lines: list[MarkdownLine], config: TitleRepairConfig, pattern_table: PatternTable | None = None) -> list[HeadingCandidate]:
        """收集正文中的标题候选。"""
        _ = pattern_table
        return collect_heading_candidates(lines, config)


class MockBodyLabelBatchStage(MapBatchMixin):
    """正文标题候选判定的批量适配。"""

    stage_name = "body_label"
    work_unit_scope = "document"

    def __init__(self, config: TitleRepairConfig | None = None) -> None:
        self._component = MockBodyLabelComponent()
        self._config = config or TitleRepairConfig()

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [
            BatchWorkItem(document.document_id, (document.lines, document.pattern_table))
            for document in batch_context.ordered_documents()
            if document.pattern_table is not None
        ]

    def run_one(self, work_item: BatchWorkItem) -> list[HeadingCandidate]:
        lines, pattern_table = work_item.payload
        return self._component.run(lines, self._config, pattern_table)

    def merge_one(self, batch_context: PipelineBatchContext, work_item: BatchWorkItem, result: list[HeadingCandidate]) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.candidates = result
        document.record_stage_result(self.stage_name, serialize_body_label_stage(result))


def collect_heading_candidates(lines: list[MarkdownLine], config: TitleRepairConfig) -> list[HeadingCandidate]:
    candidates: list[HeadingCandidate] = []

    for index, line in enumerate(lines):
        if line.heading_level is not None:
            pattern_match = extract_pattern(line.text)
            candidates.append(
                HeadingCandidate(
                    line_index=index,
                    text=line.text,
                    original_line=line.raw,
                    original_level=line.heading_level,
                    numbering_pattern=pattern_match.pattern if pattern_match else None,
                    inferred_level=(pattern_match.default_level if pattern_match else line.heading_level),
                    is_existing_heading=True,
                )
            )
            continue

        if not config.promote_numbered_plain_lines:
            continue

        if not should_promote_plain_line(index, lines, config):
            continue

        pattern_match = extract_pattern(line.text)
        if pattern_match is None:
            continue

        candidates.append(
            HeadingCandidate(
                line_index=index,
                text=line.text,
                original_line=line.raw,
                original_level=None,
                numbering_pattern=pattern_match.pattern,
                inferred_level=pattern_match.default_level,
                is_existing_heading=False,
            )
        )

    return candidates


def serialize_body_label_stage(candidates: list[HeadingCandidate]) -> dict:
    items = [
        {
            "line_index": candidate.line_index,
            "text": candidate.text,
            "numbering_pattern": candidate.numbering_pattern,
            "inferred_level": candidate.inferred_level,
            "is_existing_heading": candidate.is_existing_heading,
        }
        for candidate in candidates
    ]
    return {
        "candidate_count": len(items),
        "items": items,
        "notes": ["mock_body_label_v1"],
    }


def should_promote_plain_line(line_index: int, lines: list[MarkdownLine], config: TitleRepairConfig) -> bool:
    line = lines[line_index]
    text = line.text.strip()
    if not text:
        return False
    if len(text) > config.max_promoted_title_length:
        return False
    if text.endswith(TITLE_ENDING_PUNCTUATION):
        return False

    previous_blank = line_index == 0 or lines[line_index - 1].is_blank
    next_blank = line_index == len(lines) - 1 or lines[line_index + 1].is_blank
    return previous_blank and next_blank


def extract_pattern(text: str) -> PatternMatch | None:
    text = text.strip()
    if not text:
        return None

    if re.match(rf"^第[{CHINESE_NUMERALS}\d]+编", text):
        return PatternMatch("第{n}编", 1)
    if re.match(rf"^第[{CHINESE_NUMERALS}\d]+章", text):
        return PatternMatch("第{n}章", 1)
    if re.match(rf"^第[{CHINESE_NUMERALS}\d]+节", text):
        return PatternMatch("第{n}节", 2)
    if re.match(rf"^第[{CHINESE_NUMERALS}\d]+条", text):
        return PatternMatch("第{n}条", 3)
    if re.match(rf"^[{CHINESE_NUMERALS}]+、", text):
        return PatternMatch("{cn}、", 3)
    if re.match(rf"^（[{CHINESE_NUMERALS}]+）", text):
        return PatternMatch("（{cn}）", 4)
    if re.match(r"^\([a-zA-Z]\)", text):
        return PatternMatch("({alpha})", 4)

    decimal_match = re.match(r"^(\d+(?:\.\d+)+)", text)
    if decimal_match:
        segment_count = len(decimal_match.group(1).split("."))
        pattern = ".".join("{n}" for _ in range(segment_count))
        return PatternMatch(pattern, segment_count)

    if re.match(r"^\d+[\.、]", text):
        return PatternMatch("{n}.", 4)

    return None