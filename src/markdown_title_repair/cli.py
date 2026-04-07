"""标题修复 MVP 的命令行入口。"""

from __future__ import annotations

from argparse import Namespace
from pathlib import Path
from typing import Sequence

from markdown_title_repair.api import (
    repair_markdown_directory,
    repair_markdown_file,
    run_pipeline_directory,
    run_pipeline_file,
)
from markdown_title_repair.cli_args import build_parser
from markdown_title_repair.core.logging import get_log_file_path, initialize_logging, logger
from markdown_title_repair.core.models import BatchRepairResult, TitleRepairConfig, TitleRepairResult
from markdown_title_repair.pipeline.models import PipelineBatchResult, PipelineRunResult


def main(argv: Sequence[str] | None = None) -> int:
    initialize_logging()
    parser = build_parser()

    try:
        args = parser.parse_args(argv)

        if args.command == "repair":
            return _handle_repair(args)

        if args.command == "pipeline":
            return _handle_pipeline(args)

        parser.error(f"不支持的命令: {args.command}")
        return 2
    except SystemExit:
        raise
    except Exception:
        logger.exception("命令执行失败")
        logger.bind(console=True).error("执行失败，请查看日志文件: {}", get_log_file_path())
        return 1


def _handle_repair(args: Namespace) -> int:
    input_path = Path(args.input)
    config = TitleRepairConfig(
        promote_numbered_plain_lines=not args.no_promote_plain_lines,
    )
    logger.debug(
        "接收到 repair 命令，input={}，output={}，no_progress={}",
        input_path,
        args.output,
        args.no_progress,
    )

    if input_path.is_dir():
        output_dir = Path(args.output) if args.output else input_path.parent / f"{input_path.name}.fixed"
        batch_result: BatchRepairResult = repair_markdown_directory(
            input_path,
            output_dir,
            config=config,
            show_progress=not args.no_progress,
        )
        logger.bind(console=True).info(
            "已批量修复 {} 个 Markdown 文件，总计修改 {} 行 -> {}",
            batch_result.file_count,
            batch_result.total_changed_line_count,
            output_dir,
        )
        return 0

    output_path = Path(args.output) if args.output else input_path.with_suffix(".fixed.md")
    single_result: TitleRepairResult = repair_markdown_file(
        input_path,
        output_path=output_path,
        config=config,
    )
    logger.bind(console=True).info(
        "已修复 {} 行 -> {}",
        single_result.changed_line_count,
        output_path,
    )
    return 0


def _handle_pipeline(args: Namespace) -> int:
    input_path = Path(args.input)
    logger.debug(
        "接收到 pipeline 命令，input={}，config={}，output_dir={}，no_progress={}",
        args.input,
        args.config,
        args.output_dir,
        args.no_progress,
    )

    if input_path.is_dir():
        output_dir = None
        if args.output_dir:
            output_dir = Path(args.output_dir)
        elif args.config is None:
            output_dir = input_path.parent / f"{input_path.name}.pipeline"

        batch_result: PipelineBatchResult = run_pipeline_directory(
            input_path,
            config_path=args.config,
            output_dir=output_dir,
            show_progress=not args.no_progress,
        )
        if output_dir is not None:
            logger.bind(console=True).info(
                "批量流水线已完成，共 {} 个 Markdown 文件 -> {}",
                batch_result.file_count,
                output_dir,
            )
        else:
            logger.bind(console=True).info(
                "批量流水线已完成，共 {} 个 Markdown 文件。",
                batch_result.file_count,
            )
        return 0

    single_result: PipelineRunResult = run_pipeline_file(
        args.input,
        config_path=args.config,
        output_dir=args.output_dir,
    )
    logger.bind(console=True).info("流水线已完成，共 {} 个阶段。", len(single_result.stages))
    return 0