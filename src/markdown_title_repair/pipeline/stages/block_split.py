"""模式块切分阶段的 mock 组件。"""

from __future__ import annotations

from markdown_title_repair.core.document import MarkdownLine
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import MapBatchMixin
from markdown_title_repair.pipeline.stages.catalog_models import CatalogLocateResult


class MockBlockSplitComponent:
    """根据目录边界切出最小模式块。"""

    def run(self, lines: list[MarkdownLine], locate_result: CatalogLocateResult) -> dict:
        """输出最小可观察的块切分结果。"""
        boundary = locate_result.boundary
        body_start = 0 if boundary is None else min(boundary.end_line + 1, len(lines))
        blocks = []

        if boundary is not None and boundary.start_line > 0:
            blocks.append(
                {
                    "block_id": "preface",
                    "kind": "preface",
                    "start_line": 0,
                    "end_line": boundary.start_line - 1,
                }
            )

        if body_start < len(lines):
            blocks.append(
                {
                    "block_id": "body_main",
                    "kind": "body",
                    "start_line": body_start,
                    "end_line": len(lines) - 1,
                }
            )

        return {
            "block_count": len(blocks),
            "blocks": blocks,
            "notes": ["mock_block_split_v1"],
        }


class MockBlockSplitBatchStage(MapBatchMixin):
    """模式块切分的批量适配。"""

    stage_name = "block_split"
    work_unit_scope = "document"

    def __init__(self) -> None:
        self._component = MockBlockSplitComponent()

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [
            BatchWorkItem(document.document_id, (document.lines, document.locate_result))
            for document in batch_context.ordered_documents()
            if document.locate_result is not None
        ]

    def run_one(self, work_item: BatchWorkItem) -> dict:
        lines, locate_result = work_item.payload
        return self._component.run(lines, locate_result)

    def merge_one(
        self,
        batch_context: PipelineBatchContext,
        work_item: BatchWorkItem,
        result: dict,
    ) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.block_split_payload = result
        document.record_stage_result(self.stage_name, result)