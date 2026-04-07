"""单文档流水线编排与产物写出。"""

from __future__ import annotations

from pathlib import Path

from markdown_title_repair.config import PipelineRuntimeConfig
from markdown_title_repair.core.document import parse_markdown_lines
from markdown_title_repair.core.json_utils import dump_json
from markdown_title_repair.core.logging import initialize_logging, logger
from markdown_title_repair.core.models import TitleRepairConfig
from markdown_title_repair.pipeline.components import build_mock_pipeline_components
from markdown_title_repair.pipeline.models import (
    PipelineRunResult,
    PipelineStageResult,
    STAGE_BLOCK_SPLIT,
    STAGE_BODY_LABEL,
    STAGE_CATALOG_LOCATE,
    STAGE_CATALOG_RECALL,
    STAGE_FINAL_MAPPING,
    STAGE_MARKDOWN_REWRITE,
    STAGE_PATTERN_BUILD,
)
from markdown_title_repair.pipeline.stages.body_label import serialize_body_label_stage
from markdown_title_repair.pipeline.stages.catalog_locate import CatalogLocateConfig
from markdown_title_repair.pipeline.stages.catalog_recall import CatalogRecallConfig
from markdown_title_repair.pipeline.stages.markdown_rewrite import serialize_rewrite_stage
from markdown_title_repair.pipeline.stages.pattern_build import serialize_pattern_stage


def run_mock_pipeline(
    markdown_text: str,
    config: TitleRepairConfig | None = None,
    runtime_config: PipelineRuntimeConfig | None = None,
) -> PipelineRunResult:
    """按主线顺序运行一版可观察、可落盘的 mock 流水线。"""
    initialize_logging()
    resolved_title_config = runtime_config.title_repair if runtime_config else (config or TitleRepairConfig())
    recall_config = runtime_config.catalog_recall if runtime_config else CatalogRecallConfig()
    locate_config = runtime_config.catalog_locate if runtime_config else CatalogLocateConfig()
    lines = parse_markdown_lines(markdown_text)
    logger.debug("流水线启动，line_count={}，use_runtime_config={}", len(lines), runtime_config is not None)

    components = build_mock_pipeline_components(
        title_config=resolved_title_config,
        recall_config=recall_config,
        locate_config=locate_config,
    )

    logger.debug("开始阶段: {}", STAGE_CATALOG_RECALL)
    recall_result = components.catalog_recall.run(markdown_text)
    logger.debug("阶段完成: {}，window_count={}", STAGE_CATALOG_RECALL, len(recall_result.windows))

    logger.debug("开始阶段: {}", STAGE_CATALOG_LOCATE)
    locate_result = components.catalog_locate.run(markdown_text, recall_result)
    logger.debug("阶段完成: {}，has_boundary={}", STAGE_CATALOG_LOCATE, locate_result.boundary is not None)

    logger.debug("开始阶段: {}", STAGE_BLOCK_SPLIT)
    block_split_payload = components.block_split.run(lines, locate_result)
    logger.debug("阶段完成: {}，block_count={}", STAGE_BLOCK_SPLIT, block_split_payload["block_count"])

    logger.debug("开始阶段: {}", STAGE_PATTERN_BUILD)
    pattern_table = components.pattern_build.run(lines)
    pattern_build_payload = serialize_pattern_stage(pattern_table)
    logger.debug("阶段完成: {}，table_count={}", STAGE_PATTERN_BUILD, pattern_build_payload["table_count"])

    logger.debug("开始阶段: {}", STAGE_BODY_LABEL)
    candidates = components.body_label.run(lines, resolved_title_config, pattern_table)
    body_label_payload = serialize_body_label_stage(candidates)
    logger.debug("阶段完成: {}，candidate_count={}", STAGE_BODY_LABEL, body_label_payload["candidate_count"])

    logger.debug("开始阶段: {}", STAGE_FINAL_MAPPING)
    final_mapping_payload = components.final_mapping.run(candidates, pattern_table)
    logger.debug("阶段完成: {}，mapping_count={}", STAGE_FINAL_MAPPING, final_mapping_payload["mapping_count"])

    logger.debug("开始阶段: {}", STAGE_MARKDOWN_REWRITE)
    repair_result = components.markdown_rewrite.run(markdown_text, resolved_title_config)
    rewrite_payload = serialize_rewrite_stage(repair_result)
    logger.debug("阶段完成: {}，changed_line_count={}", STAGE_MARKDOWN_REWRITE, repair_result.changed_line_count)

    stages = (
        PipelineStageResult(STAGE_CATALOG_RECALL, "mock", recall_result.to_dict()),
        PipelineStageResult(STAGE_CATALOG_LOCATE, "mock", locate_result.to_dict()),
        PipelineStageResult(STAGE_BLOCK_SPLIT, "mock", block_split_payload),
        PipelineStageResult(STAGE_PATTERN_BUILD, "mock", pattern_build_payload),
        PipelineStageResult(STAGE_BODY_LABEL, "mock", body_label_payload),
        PipelineStageResult(STAGE_FINAL_MAPPING, "mock", final_mapping_payload),
        PipelineStageResult(STAGE_MARKDOWN_REWRITE, "mock", rewrite_payload),
    )
    return PipelineRunResult(
        input_line_count=len(lines),
        stages=stages,
        final_markdown_text=repair_result.markdown_text,
        final_title_repair_result=repair_result,
    )


def write_pipeline_artifacts(result: PipelineRunResult, output_dir: str | Path) -> None:
    """将整体流水线的中间结果按阶段落盘。"""
    initialize_logging()
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    logger.debug("开始写出流水线产物到目录: {}", target_dir)

    for index, stage in enumerate(result.stages, start=1):
        filename = f"{index:02d}_{stage.name}.json"
        (target_dir / filename).write_text(dump_json(stage.payload), encoding="utf-8")

    (target_dir / "final_markdown.md").write_text(result.final_markdown_text, encoding="utf-8")
    (target_dir / "pipeline_result.json").write_text(result.to_json(), encoding="utf-8")
    logger.debug("流水线产物写出完成: {}", target_dir)