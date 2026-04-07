from __future__ import annotations

import json

from markdown_title_repair import locate_catalog_boundary, recall_catalog_windows


def test_recall_catalog_windows_returns_json_serializable_result() -> None:
    source = "\n".join(
        [
            "# 封面",
            "",
            "# 目录",
            "第一章 总则 ........ 1",
            "第一节 范围 ........ 2",
            "",
            "# 正文开始",
        ]
    )

    result = recall_catalog_windows(source)
    payload = result.to_dict()

    assert result.total_line_count == 7
    assert result.windows
    assert "目录" in result.windows[0].preview
    assert json.loads(result.to_json())["windows"][0]["start_line"] == payload["windows"][0]["start_line"]



def test_locate_catalog_boundary_selects_best_window() -> None:
    source = "\n".join(
        [
            "说明",
            "",
            "目录",
            "第一章 总则 ........ 1",
            "第一节 范围 ........ 2",
            "",
            "第一章 总则",
            "正文内容",
        ]
    )

    recall_result = recall_catalog_windows(source)
    locate_result = locate_catalog_boundary(source, recall_result=recall_result)

    assert locate_result.boundary is not None
    assert locate_result.boundary.start_line == 2
    assert locate_result.boundary.end_line == 4
    assert locate_result.candidates_considered == len(recall_result.windows)