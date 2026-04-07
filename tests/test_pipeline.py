from __future__ import annotations

import json
from pathlib import Path

from markdown_title_repair import run_pipeline, save_pipeline_artifacts


def test_run_pipeline_returns_stage_results() -> None:
    source = "\n".join(
        [
            "目录",
            "第一章 总则 ........ 1",
            "第一节 范围 ........ 2",
            "",
            "第一章 总则",
            "",
            "第一节 适用范围",
        ]
    )

    result = run_pipeline(source)

    assert result.input_line_count == 7
    assert [stage.name for stage in result.stages] == [
        "catalog_recall",
        "catalog_locate",
        "block_split",
        "pattern_build",
        "body_label",
        "final_mapping",
        "markdown_rewrite",
    ]
    assert all(stage.status == "mock" for stage in result.stages)
    assert "## 第一节 适用范围" in result.final_markdown_text
    assert json.loads(result.to_json())["input_line_count"] == 7
    assert result.final_title_repair_result is not None



def test_save_pipeline_artifacts_writes_json_files(tmp_path: Path) -> None:
    source = "目录\n第一章 总则 ........ 1\n第一节 范围 ........ 2\n"
    result = run_pipeline(source)

    save_pipeline_artifacts(result, tmp_path)

    assert (tmp_path / "01_catalog_recall.json").exists()
    assert (tmp_path / "07_markdown_rewrite.json").exists()
    assert (tmp_path / "final_markdown.md").exists()
    assert (tmp_path / "pipeline_result.json").exists()