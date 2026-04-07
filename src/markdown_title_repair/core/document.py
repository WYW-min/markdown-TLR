"""Markdown 行解析与标题渲染工具。"""

from __future__ import annotations

from dataclasses import dataclass
import re

HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*\S)?\s*$")


@dataclass(slots=True, frozen=True)
class MarkdownLine:
    index: int
    raw: str
    text: str
    heading_level: int | None

    @property
    def is_blank(self) -> bool:
        return not self.text.strip()


def parse_markdown_lines(markdown_text: str) -> list[MarkdownLine]:
    lines = markdown_text.splitlines()
    parsed_lines: list[MarkdownLine] = []

    for index, raw_line in enumerate(lines):
        heading_level = None
        text = raw_line
        match = HEADING_RE.match(raw_line)
        if match:
            heading_level = len(match.group(1))
            text = (match.group(2) or "").strip()
        else:
            text = raw_line.strip()

        parsed_lines.append(
            MarkdownLine(
                index=index,
                raw=raw_line,
                text=text,
                heading_level=heading_level,
            )
        )

    return parsed_lines


def render_heading(level: int, text: str) -> str:
    normalized_level = min(max(level, 1), 6)
    return f"{'#' * normalized_level} {text.strip()}"
