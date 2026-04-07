"""目录边界定位阶段的 mock 组件。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.protocols import (
    CatalogLocateComponentProtocol,
    MapBatchMixin,
)
from markdown_title_repair.pipeline.stages.catalog_models import (
    CatalogBoundary,
    CatalogLocateResult,
    CatalogRecallResult,
)
from markdown_title_repair.pipeline.stages.catalog_recall import recall_catalog


@dataclass(slots=True, frozen=True)
class CatalogLocateConfig:
    strategy: Literal["heuristic", "llm"] = "heuristic"


class MockCatalogLocateComponent(CatalogLocateComponentProtocol):
    """目录边界定位 mock 组件。"""

    def __init__(self, config: CatalogLocateConfig | None = None) -> None:
        self._config = config or CatalogLocateConfig()

    def run(
        self,
        markdown_text: str,
        recall_result: CatalogRecallResult,
    ) -> CatalogLocateResult:
        """执行目录边界定位。"""
        if self._config.strategy != "heuristic":
            raise NotImplementedError(
                f"当前 mock 组件尚未实现该定位策略: {self._config.strategy}"
            )
        return locate_catalog(markdown_text, recall_result=recall_result)


class MockCatalogLocateBatchStage(MapBatchMixin):
    """目录边界定位的批量适配。"""

    stage_name = "catalog_locate"
    work_unit_scope = "document"

    def __init__(self, config: CatalogLocateConfig | None = None) -> None:
        self._component = MockCatalogLocateComponent(config)

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        return [
            BatchWorkItem(
                document.document_id,
                (document.markdown_text, document.recall_result),
            )
            for document in batch_context.ordered_documents()
            if document.recall_result is not None
        ]

    def run_one(self, work_item: BatchWorkItem) -> CatalogLocateResult:
        markdown_text, recall_result = work_item.payload
        return self._component.run(markdown_text, recall_result)

    def merge_one(
        self,
        batch_context: PipelineBatchContext,
        work_item: BatchWorkItem,
        result: CatalogLocateResult,
    ) -> None:
        document = batch_context.get_document(work_item.document_id)
        document.locate_result = result
        document.record_stage_result(self.stage_name, result.to_dict())


def locate_catalog(
    markdown_text: str,
    recall_result: CatalogRecallResult | None = None,
) -> CatalogLocateResult:
    """从目录召回结果中选出最终目录边界。"""
    resolved_recall = recall_result or recall_catalog(markdown_text)
    if not resolved_recall.windows:
        return CatalogLocateResult(
            total_line_count=resolved_recall.total_line_count,
            boundary=None,
            selected_window=None,
            candidates_considered=0,
            notes=("no_catalog_window_recalled",),
        )

    selected_window = sorted(
        resolved_recall.windows,
        key=lambda item: (-item.score, -item.signal_count, item.start_line, item.end_line),
    )[0]
    boundary = CatalogBoundary(
        start_line=selected_window.start_line,
        end_line=selected_window.end_line,
        score=selected_window.score,
        source="heuristic",
        reason="best_recalled_window",
    )
    return CatalogLocateResult(
        total_line_count=resolved_recall.total_line_count,
        boundary=boundary,
        selected_window=selected_window,
        candidates_considered=len(resolved_recall.windows),
        notes=("heuristic_locator_mvp",),
    )