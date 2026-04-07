"""命令行参数定义。"""

from __future__ import annotations

import argparse



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="markdown-title-repair",
        description="修复 OCR 后 Markdown 文件中的标题层级。",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    _add_repair_parser(subparsers)
    _add_pipeline_parser(subparsers)
    return parser



def _add_repair_parser(subparsers: argparse._SubParsersAction) -> None:
    repair_parser = subparsers.add_parser("repair", help="修复单个 Markdown 文件或目录。")
    repair_parser.add_argument("input", help="输入 Markdown 文件或目录。")
    repair_parser.add_argument(
        "-o",
        "--output",
        help="单文件模式下为输出文件；目录模式下为输出目录。",
    )
    repair_parser.add_argument(
        "--no-promote-plain-lines",
        action="store_true",
        help="只调整已有 Markdown 标题，不将普通编号行提升为标题。",
    )
    repair_parser.add_argument(
        "--no-progress",
        action="store_true",
        help="目录批处理时关闭 tqdm 进度展示。",
    )



def _add_pipeline_parser(subparsers: argparse._SubParsersAction) -> None:
    pipeline_parser = subparsers.add_parser("pipeline", help="运行整体流水线。")
    pipeline_parser.add_argument("input", help="输入 Markdown 文件或目录。")
    pipeline_parser.add_argument(
        "-c",
        "--config",
        help="运行配置文件，例如 configs/mock.toml。",
    )
    pipeline_parser.add_argument(
        "-o",
        "--output-dir",
        help="单文件模式下为产物目录；目录模式下为批量输出目录。",
    )
    pipeline_parser.add_argument(
        "--no-progress",
        action="store_true",
        help="目录批处理时关闭 tqdm 进度展示。",
    )