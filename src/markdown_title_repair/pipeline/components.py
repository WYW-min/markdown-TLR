"""流水线组件装配与 mock 组件构建。"""

from __future__ import annotations

from dataclasses import dataclass

from markdown_title_repair.core.models import TitleRepairConfig
from markdown_title_repair.pipeline.models import PIPELINE_STAGE_ORDER
from markdown_title_repair.pipeline.protocols import BatchRunnableStageProtocol, CatalogLocateComponentProtocol, CatalogRecallComponentProtocol, RunComponentProtocol
from markdown_title_repair.pipeline.stages.block_split import MockBlockSplitBatchStage, MockBlockSplitComponent
from markdown_title_repair.pipeline.stages.body_label import MockBodyLabelBatchStage, MockBodyLabelComponent
from markdown_title_repair.pipeline.stages.catalog_locate import CatalogLocateConfig, MockCatalogLocateBatchStage, MockCatalogLocateComponent
from markdown_title_repair.pipeline.stages.catalog_recall import CatalogRecallConfig, MockCatalogRecallBatchStage, MockCatalogRecallComponent
from markdown_title_repair.pipeline.stages.final_mapping import MockFinalMappingBatchStage, MockFinalMappingComponent
from markdown_title_repair.pipeline.stages.markdown_rewrite import MockMarkdownRewriteBatchStage, MockMarkdownRewriteComponent
from markdown_title_repair.pipeline.stages.pattern_build import MockPatternBuildBatchStage, MockPatternBuildComponent


@dataclass(slots=True)
class PipelineComponents:
    catalog_recall: CatalogRecallComponentProtocol
    catalog_locate: CatalogLocateComponentProtocol
    block_split: RunComponentProtocol
    pattern_build: RunComponentProtocol
    body_label: RunComponentProtocol
    final_mapping: RunComponentProtocol
    markdown_rewrite: RunComponentProtocol


@dataclass(slots=True)
class PipelineBatchStages:
    catalog_recall: BatchRunnableStageProtocol
    catalog_locate: BatchRunnableStageProtocol
    block_split: BatchRunnableStageProtocol
    pattern_build: BatchRunnableStageProtocol
    body_label: BatchRunnableStageProtocol
    final_mapping: BatchRunnableStageProtocol
    markdown_rewrite: BatchRunnableStageProtocol

    def as_tuple(self) -> tuple[BatchRunnableStageProtocol, ...]:
        return tuple(getattr(self, stage_name) for stage_name in PIPELINE_STAGE_ORDER)


def build_mock_pipeline_components(title_config: TitleRepairConfig | None = None, recall_config: CatalogRecallConfig | None = None, locate_config: CatalogLocateConfig | None = None) -> PipelineComponents:
    return PipelineComponents(
        catalog_recall=MockCatalogRecallComponent(recall_config),
        catalog_locate=MockCatalogLocateComponent(locate_config),
        block_split=MockBlockSplitComponent(),
        pattern_build=MockPatternBuildComponent(title_config),
        body_label=MockBodyLabelComponent(),
        final_mapping=MockFinalMappingComponent(),
        markdown_rewrite=MockMarkdownRewriteComponent(),
    )


def build_mock_batch_stages(title_config: TitleRepairConfig | None = None, recall_config: CatalogRecallConfig | None = None, locate_config: CatalogLocateConfig | None = None) -> PipelineBatchStages:
    return PipelineBatchStages(
        catalog_recall=MockCatalogRecallBatchStage(recall_config),
        catalog_locate=MockCatalogLocateBatchStage(locate_config),
        block_split=MockBlockSplitBatchStage(),
        pattern_build=MockPatternBuildBatchStage(title_config),
        body_label=MockBodyLabelBatchStage(title_config),
        final_mapping=MockFinalMappingBatchStage(),
        markdown_rewrite=MockMarkdownRewriteBatchStage(title_config),
    )