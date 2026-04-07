"""标题修复流水线共用的数据模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

SourceType = Literal["catalog", "body", "hybrid"]
RepairReason = Literal[
    "promote_plain_numbered_line",
    "normalize_heading_level_by_pattern",
]

REASON_PROMOTE_PLAIN_NUMBERED_LINE: RepairReason = "promote_plain_numbered_line"
REASON_NORMALIZE_HEADING_LEVEL_BY_PATTERN: RepairReason = "normalize_heading_level_by_pattern"


@dataclass(slots=True, frozen=True)
class PatternRow:
    pattern: str
    level: int
    source: SourceType = "body"
    title_hint: str | None = None


@dataclass(slots=True, frozen=True)
class PatternTable:
    block_id: str
    rows: tuple[PatternRow, ...] = ()


@dataclass(slots=True, frozen=True)
class HeadingCandidate:
    line_index: int
    text: str
    original_line: str
    original_level: int | None
    numbering_pattern: str | None
    inferred_level: int | None
    is_existing_heading: bool


@dataclass(slots=True, frozen=True)
class RepairDecision:
    line_index: int
    original_level: int | None
    repaired_level: int | None
    reason: RepairReason


@dataclass(slots=True, frozen=True)
class TitleRepairConfig:
    promote_numbered_plain_lines: bool = True
    max_promoted_title_length: int = 80


@dataclass(slots=True)
class TitleRepairResult:
    markdown_text: str
    pattern_tables: list[PatternTable] = field(default_factory=list)
    decisions: list[RepairDecision] = field(default_factory=list)

    @property
    def changed_line_count(self) -> int:
        return len(self.decisions)

    def to_dict(self) -> dict[str, Any]:
        return {
            "markdown_text": self.markdown_text,
            "changed_line_count": self.changed_line_count,
            "pattern_tables": [
                {
                    "block_id": table.block_id,
                    "rows": [
                        {
                            "pattern": row.pattern,
                            "level": row.level,
                            "source": row.source,
                            "title_hint": row.title_hint,
                        }
                        for row in table.rows
                    ],
                }
                for table in self.pattern_tables
            ],
            "decisions": [
                {
                    "line_index": decision.line_index,
                    "original_level": decision.original_level,
                    "repaired_level": decision.repaired_level,
                    "reason": decision.reason,
                }
                for decision in self.decisions
            ],
        }


@dataclass(slots=True, frozen=True)
class BatchRepairItem:
    input_path: Path
    output_path: Path
    changed_line_count: int


@dataclass(slots=True)
class BatchRepairResult:
    items: list[BatchRepairItem] = field(default_factory=list)

    @property
    def file_count(self) -> int:
        return len(self.items)

    @property
    def total_changed_line_count(self) -> int:
        return sum(item.changed_line_count for item in self.items)