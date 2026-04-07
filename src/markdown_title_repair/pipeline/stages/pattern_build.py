"""模式表生成组件。"""

from __future__ import annotations

from markdown_title_repair.core.document import MarkdownLine
from markdown_title_repair.core.models import HeadingCandidate, PatternRow, PatternTable, TitleRepairConfig
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import MapBatchMixin
from markdown_title_repair.pipeline.stages.body_label import collect_heading_candidates


class MockPatternBuildComponent:
    """模式表生成 mock 组件。"""

    def __init__(self, config: TitleRepairConfig | None = None) -> None:
        self._config = config or TitleRepairConfig()

    def run(self, lines: list[MarkdownLine]) -> PatternTable:
        """根据文档行生成最小模式表。"""
        return build_pattern_table(lines, self._config)


class MockPatternBuildBatchStage(MapBatchMixin):
    """模式表生成的批量适配。"""

    stage_name = "pattern_build"
    work_unit_scope = "document"

    def __init__(self, config: TitleRepairConfig | None = None) -> None:
        self._component = MockPatternBuildComponent(config)

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [BatchWorkItem(document.document_id, document.lines) for document in batch_context.ordered_documents()]

    def run_one(self, work_item: BatchWorkItem) -> PatternTable:
        return self._component.run(work_item.payload)

    def merge_one(self, batch_context: PipelineBatchContext, work_item: BatchWorkItem, result: PatternTable) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.pattern_table = result
        document.record_stage_result(self.stage_name, serialize_pattern_stage(result))


def build_pattern_table(lines: list[MarkdownLine], config: TitleRepairConfig) -> PatternTable:
    candidates = collect_heading_candidates(lines, config)
    return build_pattern_table_from_candidates(candidates)


def build_pattern_table_from_candidates(candidates: list[HeadingCandidate]) -> PatternTable:
    rows_by_pattern: dict[str, PatternRow] = {}

    for candidate in candidates:
        if not candidate.numbering_pattern or candidate.inferred_level is None:
            continue

        existing = rows_by_pattern.get(candidate.numbering_pattern)
        if existing is None:
            rows_by_pattern[candidate.numbering_pattern] = PatternRow(
                pattern=candidate.numbering_pattern,
                level=candidate.inferred_level,
                source="body",
                title_hint=candidate.text,
            )
            continue

        if candidate.inferred_level < existing.level:
            rows_by_pattern[candidate.numbering_pattern] = PatternRow(
                pattern=candidate.numbering_pattern,
                level=candidate.inferred_level,
                source=existing.source,
                title_hint=existing.title_hint,
            )

    rows = tuple(sorted(rows_by_pattern.values(), key=lambda item: (item.level, item.pattern)))
    return PatternTable(block_id="global", rows=rows)


def serialize_pattern_stage(pattern_table: PatternTable) -> dict:
    """将模式表阶段结果转成可观察的字典。"""
    return {
        "table_count": 1,
        "tables": [
            {
                "block_id": pattern_table.block_id,
                "rows": [
                    {
                        "pattern": row.pattern,
                        "level": row.level,
                        "source": row.source,
                        "title_hint": row.title_hint,
                    }
                    for row in pattern_table.rows
                ],
            }
        ],
        "notes": ["mock_pattern_build_v1"],
    }