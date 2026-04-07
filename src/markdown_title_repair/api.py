"""标题修复包的对外 Python API。"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from markdown_title_repair.config import (
    PipelineRuntimeConfig,
    load_runtime_config,
    resolve_output_dir,
)
from markdown_title_repair.core.logging import initialize_logging, logger
from markdown_title_repair.core.models import (
    BatchRepairItem,
    BatchRepairResult,
    TitleRepairConfig,
    TitleRepairResult,
)
from markdown_title_repair.pipeline.batching import (
    collect_markdown_files,
    run_mock_pipeline_batch,
    write_pipeline_batch_artifacts,
)
from markdown_title_repair.pipeline.models import PipelineBatchResult, PipelineRunResult
from markdown_title_repair.pipeline.runner import run_mock_pipeline, write_pipeline_artifacts
from markdown_title_repair.pipeline.stages.catalog_locate import (
    CatalogLocateConfig,
    locate_catalog,
)
from markdown_title_repair.pipeline.stages.catalog_models import (
    CatalogLocateResult,
    CatalogRecallResult,
)
from markdown_title_repair.pipeline.stages.catalog_recall import (
    CatalogRecallConfig,
    recall_catalog,
)

PathLike = str | Path


def recall_catalog_windows(markdown_text: str) -> CatalogRecallResult:
    """召回 Markdown 文本中的目录候选窗口。"""
    initialize_logging()
    logger.debug("开始目录召回，文本长度={} 字符", len(markdown_text))
    return recall_catalog(markdown_text)



def locate_catalog_boundary(
    markdown_text: str,
    recall_result: CatalogRecallResult | None = None,
) -> CatalogLocateResult:
    """在目录候选窗口中确定最终目录边界。"""
    initialize_logging()
    logger.debug("开始目录边界定位，是否已有召回结果={}", recall_result is not None)
    return locate_catalog(markdown_text, recall_result=recall_result)



def run_pipeline(
    markdown_text: str,
    config: TitleRepairConfig | None = None,
    runtime_config: PipelineRuntimeConfig | None = None,
) -> PipelineRunResult:
    """运行当前版本的整体 mock 流水线。"""
    initialize_logging()
    logger.debug("开始运行整体流水线，文本长度={} 字符", len(markdown_text))
    return run_mock_pipeline(markdown_text, config=config, runtime_config=runtime_config)



def save_pipeline_artifacts(result: PipelineRunResult, output_dir: PathLike) -> None:
    """将整体流水线的中间结果和最终 Markdown 落盘。"""
    initialize_logging()
    logger.debug("开始写出流水线产物，阶段数={}，输出目录={}", len(result.stages), output_dir)
    write_pipeline_artifacts(result, output_dir)



def save_pipeline_batch_artifacts(result: PipelineBatchResult, output_dir: PathLike) -> None:
    """将批量流水线的中间结果和最终 Markdown 落盘。"""
    initialize_logging()
    logger.debug("开始写出批量流水线产物，文件数={}，输出目录={}", result.file_count, output_dir)
    write_pipeline_batch_artifacts(result, output_dir)



def run_pipeline_file(
    input_path: PathLike,
    *,
    config_path: PathLike | None = None,
    output_dir: PathLike | None = None,
    title_config: TitleRepairConfig | None = None,
) -> PipelineRunResult:
    """从文件运行整体流水线，并按配置决定是否落盘中间结果。"""
    initialize_logging()
    source_path = Path(input_path)
    logger.debug(
        "开始文件级流水线，input_path={}，config_path={}，output_dir={}",
        source_path,
        config_path,
        output_dir,
    )
    markdown_text = source_path.read_text(encoding="utf-8")

    if config_path is None:
        result = run_pipeline(markdown_text, config=title_config)
        if output_dir is not None:
            save_pipeline_artifacts(result, output_dir)
        return result

    runtime_config = load_runtime_config(config_path)
    if title_config is not None:
        runtime_config = replace(runtime_config, title_repair=title_config)

    result = run_pipeline(markdown_text, runtime_config=runtime_config)

    if runtime_config.write_artifacts or output_dir is not None:
        save_pipeline_artifacts(result, resolve_output_dir(runtime_config, output_dir))

    return result



def run_pipeline_directory(
    input_dir: PathLike,
    *,
    config_path: PathLike | None = None,
    output_dir: PathLike | None = None,
    title_config: TitleRepairConfig | None = None,
    show_progress: bool | None = None,
) -> PipelineBatchResult:
    """对目录中的 Markdown 文件批量运行整体流水线。"""
    initialize_logging()
    source_root = Path(input_dir)
    if not source_root.is_dir():
        raise NotADirectoryError(f"输入目录不存在或不是目录: {source_root}")

    runtime_config: PipelineRuntimeConfig | None = None
    if config_path is not None:
        runtime_config = load_runtime_config(config_path)
        if title_config is not None:
            runtime_config = replace(runtime_config, title_repair=title_config)

    resolved_title_config = (
        runtime_config.title_repair
        if runtime_config is not None
        else (title_config or TitleRepairConfig())
    )
    recall_config = runtime_config.catalog_recall if runtime_config is not None else CatalogRecallConfig()
    locate_config = runtime_config.catalog_locate if runtime_config is not None else CatalogLocateConfig()

    if show_progress is None:
        resolved_show_progress = runtime_config.show_progress if runtime_config is not None else True
    else:
        resolved_show_progress = show_progress

    should_write_artifacts = bool(
        output_dir is not None or (runtime_config.write_artifacts if runtime_config is not None else False)
    )
    resolved_output_dir: Path | None = None
    if should_write_artifacts:
        if runtime_config is not None:
            resolved_output_dir = resolve_output_dir(runtime_config, output_dir)
        else:
            resolved_output_dir = (
                Path(output_dir)
                if output_dir is not None
                else source_root.parent / f"{source_root.name}.pipeline"
            )

    source_files = collect_markdown_files(source_root, exclude_dir=resolved_output_dir)
    logger.debug(
        "开始目录级流水线，input_dir={}，file_count={}，output_dir={}，show_progress={}",
        source_root,
        len(source_files),
        resolved_output_dir,
        resolved_show_progress,
    )

    markdown_texts, relative_paths = _load_markdown_directory_inputs(source_root, source_files)
    result = run_mock_pipeline_batch(
        markdown_texts,
        relative_paths=relative_paths,
        title_config=resolved_title_config,
        recall_config=recall_config,
        locate_config=locate_config,
        show_progress=resolved_show_progress,
    )

    if resolved_output_dir is not None:
        save_pipeline_batch_artifacts(result, resolved_output_dir)

    return result



def repair_markdown_titles(
    markdown_text: str,
    config: TitleRepairConfig | None = None,
) -> TitleRepairResult:
    """修复 Markdown 字符串中的标题层级。"""
    initialize_logging()
    logger.debug("开始字符串级标题修复")
    pipeline_result = run_pipeline(markdown_text, config=config)
    return _require_final_title_repair_result(pipeline_result)



def repair_markdown_file(
    input_path: PathLike,
    output_path: PathLike | None = None,
    config: TitleRepairConfig | None = None,
) -> TitleRepairResult:
    """修复单个 Markdown 文件，并在需要时写回输出文件。"""
    initialize_logging()
    logger.debug("开始单文件修复，input_path={}，output_path={}", input_path, output_path)
    pipeline_result = run_pipeline_file(input_path, title_config=config)
    result = _require_final_title_repair_result(pipeline_result)

    if output_path is not None:
        target_path = Path(output_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(result.markdown_text, encoding="utf-8")
        logger.debug("单文件修复结果已写出: {}", target_path)

    return result



def repair_markdown_directory(
    input_dir: PathLike,
    output_dir: PathLike,
    config: TitleRepairConfig | None = None,
    *,
    show_progress: bool = True,
) -> BatchRepairResult:
    """递归修复目录中的 `.md` 文件，并保留相对目录结构。"""
    initialize_logging()
    source_root = Path(input_dir)
    if not source_root.is_dir():
        raise NotADirectoryError(f"输入目录不存在或不是目录: {source_root}")

    target_root = Path(output_dir)
    source_files = collect_markdown_files(source_root, exclude_dir=target_root)
    logger.debug(
        "开始目录批量修复，input_dir={}，output_dir={}，md_file_count={}，show_progress={}",
        source_root,
        target_root,
        len(source_files),
        show_progress,
    )

    markdown_texts, relative_paths = _load_markdown_directory_inputs(source_root, source_files)
    batch_result = run_mock_pipeline_batch(
        markdown_texts,
        relative_paths=relative_paths,
        title_config=config or TitleRepairConfig(),
        show_progress=show_progress,
    )

    target_root.mkdir(parents=True, exist_ok=True)
    items: list[BatchRepairItem] = []
    for item in batch_result.items:
        repair_result = _require_final_title_repair_result(item.result)
        output_path = target_root / item.relative_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(repair_result.markdown_text, encoding="utf-8")
        items.append(
            BatchRepairItem(
                input_path=source_root / item.relative_path,
                output_path=output_path,
                changed_line_count=repair_result.changed_line_count,
            )
        )
        logger.debug("目录修复结果已写出: {} -> {}", source_root / item.relative_path, output_path)

    logger.debug("目录批量修复完成，成功文件数={}", len(items))
    return BatchRepairResult(items=items)



def _load_markdown_directory_inputs(
    source_root: Path,
    source_files: list[Path],
) -> tuple[dict[str, str], dict[str, Path]]:
    markdown_texts: dict[str, str] = {}
    relative_paths: dict[str, Path] = {}
    for source_path in source_files:
        relative_path = source_path.relative_to(source_root)
        document_id = relative_path.as_posix()
        markdown_texts[document_id] = source_path.read_text(encoding="utf-8")
        relative_paths[document_id] = relative_path
    return markdown_texts, relative_paths



def _require_final_title_repair_result(result: PipelineRunResult) -> TitleRepairResult:
    if result.final_title_repair_result is None:
        raise RuntimeError("当前流水线未返回最终标题修复结果。")
    return result.final_title_repair_result