"""批量流水线编排、目录扫描与产物写出。"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from markdown_title_repair.core.json_utils import dump_json
from markdown_title_repair.core.logging import get_log_file_path, initialize_logging, logger
from markdown_title_repair.core.models import TitleRepairConfig
from markdown_title_repair.pipeline.components import build_mock_batch_stages
from markdown_title_repair.pipeline.models import PipelineBatchContext, PipelineBatchResult
from markdown_title_repair.pipeline.progress import BatchProgressTracker
from markdown_title_repair.pipeline.protocols import BatchRunnableStageProtocol
from markdown_title_repair.pipeline.runner import write_pipeline_artifacts
from markdown_title_repair.pipeline.stages.catalog_locate import CatalogLocateConfig
from markdown_title_repair.pipeline.stages.catalog_recall import CatalogRecallConfig


class BatchPipelineRunner:
    """按阶段串行、按工作单元批处理的最小 runner。"""

    def __init__(self, stages: Sequence[BatchRunnableStageProtocol], *, show_progress: bool = True) -> None:
        self._stages = tuple(stages)
        self._show_progress = show_progress

    def run(self, markdown_texts: Mapping[str, str], *, relative_paths: Mapping[str, Path] | None = None) -> PipelineBatchContext:
        initialize_logging()
        batch_context = PipelineBatchContext.from_markdown_texts(
            dict(markdown_texts),
            relative_paths=dict(relative_paths) if relative_paths is not None else None,
        )
        logger.debug(
            "开始批量流水线，document_count={}，stage_count={}，show_progress={}",
            batch_context.document_count,
            len(self._stages),
            self._show_progress,
        )
        if self._show_progress:
            logger.bind(console=True).info(
                "开始批量流水线，共 {} 个文档、{} 个阶段。详细日志: {}",
                batch_context.document_count,
                len(self._stages),
                get_log_file_path(),
            )

        progress_tracker = BatchProgressTracker.create(len(self._stages), enabled=self._show_progress)
        try:
            for stage in self._stages:
                logger.debug("开始批量阶段: {}，work_unit_scope={}", stage.stage_name, stage.work_unit_scope)
                stage.run_batch(batch_context, progress_tracker=progress_tracker)
                logger.debug("批量阶段完成: {}", stage.stage_name)
        finally:
            progress_tracker.close()

        if self._show_progress:
            logger.bind(console=True).info("批量流水线运行完成，共处理 {} 个文档。", batch_context.document_count)
        return batch_context


def collect_markdown_files(input_dir: str | Path, *, exclude_dir: str | Path | None = None) -> list[Path]:
    """递归收集目录中的 Markdown 文件。"""
    source_root = Path(input_dir)
    if not source_root.is_dir():
        raise NotADirectoryError(f"输入目录不存在或不是目录: {source_root}")

    resolved_exclude = Path(exclude_dir).resolve() if exclude_dir is not None else None
    source_files: list[Path] = []
    for path in sorted(source_root.rglob("*.md")):
        resolved_path = path.resolve()
        if resolved_exclude is not None and resolved_path.is_relative_to(resolved_exclude):
            continue
        source_files.append(path)
    return source_files


def run_mock_pipeline_batch(
    markdown_texts: Mapping[str, str],
    *,
    relative_paths: Mapping[str, Path] | None = None,
    title_config: TitleRepairConfig | None = None,
    recall_config: CatalogRecallConfig | None = None,
    locate_config: CatalogLocateConfig | None = None,
    show_progress: bool = True,
) -> PipelineBatchResult:
    """运行当前版本的 mock 批量流水线。"""
    stages = build_mock_batch_stages(
        title_config=title_config,
        recall_config=recall_config,
        locate_config=locate_config,
    )
    runner = BatchPipelineRunner(stages.as_tuple(), show_progress=show_progress)
    batch_context = runner.run(markdown_texts, relative_paths=relative_paths)
    return batch_context.to_result()


def write_pipeline_batch_artifacts(result: PipelineBatchResult, output_dir: str | Path) -> None:
    """将批量流水线的中间结果与最终 Markdown 统一落盘。"""
    initialize_logging()
    target_dir = Path(output_dir)
    artifacts_root = target_dir / "artifacts"
    outputs_root = target_dir / "outputs"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    outputs_root.mkdir(parents=True, exist_ok=True)

    logger.debug("开始写出批量流水线产物: {}", target_dir)
    summary_items = []
    for item in result.items:
        relative_path = item.relative_path
        artifact_dir = artifacts_root / relative_path.with_suffix("")
        output_markdown_path = outputs_root / relative_path
        output_markdown_path.parent.mkdir(parents=True, exist_ok=True)
        output_markdown_path.write_text(item.result.final_markdown_text, encoding="utf-8")
        write_pipeline_artifacts(item.result, artifact_dir)
        logger.debug(
            "批量产物写出完成: document_id={}，artifact_dir={}，output_markdown_path={}",
            item.document_id,
            artifact_dir,
            output_markdown_path,
        )
        summary_items.append(
            {
                "document_id": item.document_id,
                "relative_path": relative_path.as_posix(),
                "artifact_dir": artifact_dir.as_posix(),
                "output_markdown_path": output_markdown_path.as_posix(),
            }
        )

    summary_payload = {
        "file_count": result.file_count,
        "total_input_line_count": result.total_input_line_count,
        "total_changed_line_count": result.total_changed_line_count,
        "items": summary_items,
    }
    (target_dir / "summary.json").write_text(dump_json(summary_payload), encoding="utf-8")
    (target_dir / "pipeline_batch_result.json").write_text(result.to_json(), encoding="utf-8")
    logger.debug("批量流水线产物写出完成: {}", target_dir)