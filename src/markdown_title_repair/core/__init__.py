"""修复模块共用的核心领域对象。"""

from markdown_title_repair.core.document import MarkdownLine, parse_markdown_lines, render_heading
from markdown_title_repair.core.logging import logger
from markdown_title_repair.core.models import (
    BatchRepairItem,
    BatchRepairResult,
    HeadingCandidate,
    PatternRow,
    PatternTable,
    RepairDecision,
    TitleRepairConfig,
    TitleRepairResult,
)

__all__ = [
    "BatchRepairItem",
    "BatchRepairResult",
    "HeadingCandidate",
    "MarkdownLine",
    "PatternRow",
    "PatternTable",
    "RepairDecision",
    "TitleRepairConfig",
    "TitleRepairResult",
    "logger",
    "parse_markdown_lines",
    "render_heading",
]