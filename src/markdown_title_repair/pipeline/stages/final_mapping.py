"""最终层级映射组件。"""

from __future__ import annotations

from markdown_title_repair.core.models import HeadingCandidate, PatternTable
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import MapBatchMixin


class MockFinalMappingComponent:
    """最终层级映射 mock 组件。"""

    def run(self, candidates: list[HeadingCandidate], pattern_table: PatternTable) -> dict:
        """根据候选项和模式表生成一版最小层级映射。"""
        pattern_levels = {row.pattern: row.level for row in pattern_table.rows}
        items = []
        for candidate in candidates:
            mapped_level = candidate.inferred_level
            if candidate.numbering_pattern and candidate.numbering_pattern in pattern_levels:
                mapped_level = pattern_levels[candidate.numbering_pattern]

            if mapped_level is None:
                continue

            items.append(
                {
                    "line_index": candidate.line_index,
                    "text": candidate.text,
                    "mapped_level": mapped_level,
                    "source": (
                        "numbering_pattern"
                        if candidate.numbering_pattern
                        else "original_heading"
                    ),
                }
            )

        return {
            "mapping_count": len(items),
            "items": items,
            "notes": ["mock_final_mapping_v1"],
        }


class MockFinalMappingBatchStage(MapBatchMixin):
    """最终层级映射的批量适配。"""

    stage_name = "final_mapping"
    work_unit_scope = "document_reduce"

    def __init__(self) -> None:
        self._component = MockFinalMappingComponent()

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [
            BatchWorkItem(
                document.document_id,
                (document.candidates, document.pattern_table),
            )
            for document in batch_context.ordered_documents()
            if document.candidates is not None and document.pattern_table is not None
        ]

    def run_one(self, work_item: BatchWorkItem) -> dict:
        candidates, pattern_table = work_item.payload
        return self._component.run(candidates, pattern_table)

    def merge_one(
        self,
        batch_context: PipelineBatchContext,
        work_item: BatchWorkItem,
        result: dict,
    ) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.final_mapping_payload = result
        document.record_stage_result(self.stage_name, result)