"""目录阶段共用的轻量结果模型。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from typing import Any, Literal

CatalogSource = Literal["heuristic", "llm"]


@dataclass(slots=True, frozen=True)
class CatalogRecallWindow:
    """目录召回窗口。

    `score` 表示当前召回器在同一次运行内给该窗口分配的相对置信分值。
    当前 mock 实现采用启发式加权求和，分值不做 0-1 归一化，也不承诺存在固定上界；
    语义上只保证“分值越大，窗口越值得优先考虑”，适合在同一批候选窗口内排序比较。
    """

    start_line: int
    end_line: int
    score: float
    signal_count: int
    reasons: tuple[str, ...] = ()
    preview: str = ""

    def to_dict(self) -> dict[str, Any]:
        """转成可直接 JSON 序列化的字典。"""
        return asdict(self)


@dataclass(slots=True, frozen=True)
class CatalogRecallResult:
    total_line_count: int
    windows: tuple[CatalogRecallWindow, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """转成可直接 JSON 序列化的字典。"""
        return {
            "total_line_count": self.total_line_count,
            "windows": [window.to_dict() for window in self.windows],
        }

    def to_json(self, *, indent: int = 2) -> str:
        """转成 JSON 字符串，便于中间结果落盘。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


@dataclass(slots=True, frozen=True)
class CatalogBoundary:
    """最终选择的目录边界。

    `score` 沿用对应召回窗口的相对置信分值，仅用于同一次定位过程中的候选比较。
    """

    start_line: int
    end_line: int
    score: float
    source: CatalogSource
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """转成可直接 JSON 序列化的字典。"""
        return asdict(self)


@dataclass(slots=True, frozen=True)
class CatalogLocateResult:
    total_line_count: int
    boundary: CatalogBoundary | None = None
    selected_window: CatalogRecallWindow | None = None
    candidates_considered: int = 0
    notes: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        """转成可直接 JSON 序列化的字典。"""
        return {
            "total_line_count": self.total_line_count,
            "boundary": self.boundary.to_dict() if self.boundary else None,
            "selected_window": self.selected_window.to_dict() if self.selected_window else None,
            "candidates_considered": self.candidates_considered,
            "notes": list(self.notes),
        }

    def to_json(self, *, indent: int = 2) -> str:
        """转成 JSON 字符串，便于中间结果落盘。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)