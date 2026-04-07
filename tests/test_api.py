from __future__ import annotations

from pathlib import Path

from markdown_title_repair import (
    repair_markdown_directory,
    repair_markdown_titles,
    run_pipeline,
    run_pipeline_directory,
)


def test_repairs_numbered_heading_levels() -> None:
    source = "\n".join(
        [
            "# 第一章 总则",
            "",
            "# 第一节 适用范围",
            "",
            "# 一、基本定义",
        ]
    )

    result = repair_markdown_titles(source)

    assert result.markdown_text == "\n".join(
        [
            "# 第一章 总则",
            "",
            "## 第一节 适用范围",
            "",
            "### 一、基本定义",
        ]
    )
    assert result.changed_line_count == 2
    assert len(result.pattern_tables[0].rows) == 3



def test_promotes_plain_numbered_lines_when_enabled() -> None:
    source = "\n".join(
        [
            "导言",
            "",
            "第一节 适用范围",
            "",
            "本节介绍范围。",
        ]
    )

    result = repair_markdown_titles(source)

    assert "## 第一节 适用范围" in result.markdown_text
    assert result.changed_line_count == 1



def test_repair_result_is_pipeline_final_result() -> None:
    source = "# 第一章 总则\n\n# 第一节 适用范围\n"

    pipeline_result = run_pipeline(source)
    repair_result = repair_markdown_titles(source)

    assert pipeline_result.final_title_repair_result is not None
    assert repair_result.markdown_text == pipeline_result.final_title_repair_result.markdown_text



def test_repair_markdown_directory_repairs_md_files_recursively(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    nested_dir = input_dir / "nested"
    output_dir = tmp_path / "output"
    nested_dir.mkdir(parents=True)

    (input_dir / "a.md").write_text("# 第一节 适用范围\n", encoding="utf-8")
    (nested_dir / "b.md").write_text("# 一、基本定义\n", encoding="utf-8")
    (nested_dir / "ignore.txt").write_text("noop\n", encoding="utf-8")

    result = repair_markdown_directory(input_dir, output_dir, show_progress=False)

    assert result.file_count == 2
    assert result.total_changed_line_count == 2
    assert (output_dir / "a.md").exists()
    assert (output_dir / "nested" / "b.md").exists()
    assert not (output_dir / "nested" / "ignore.txt").exists()
    assert "## 第一节 适用范围" in (output_dir / "a.md").read_text(encoding="utf-8")
    assert "### 一、基本定义" in (output_dir / "nested" / "b.md").read_text(encoding="utf-8")



def test_repair_markdown_directory_excludes_output_dir_when_nested(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    output_dir = input_dir / "fixed"
    nested_dir = input_dir / "nested"
    nested_dir.mkdir(parents=True)

    (input_dir / "a.md").write_text("# 第一节 适用范围\n", encoding="utf-8")
    output_dir.mkdir(parents=True)
    (output_dir / "stale.md").write_text("stale\n", encoding="utf-8")

    result = repair_markdown_directory(input_dir, output_dir, show_progress=False)

    assert result.file_count == 1
    assert (output_dir / "a.md").exists()
    assert not (output_dir / "fixed" / "stale.md").exists()



def test_run_pipeline_directory_writes_batch_outputs(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    nested_dir = input_dir / "nested"
    output_dir = tmp_path / "pipeline_output"
    nested_dir.mkdir(parents=True)

    (input_dir / "a.md").write_text("目录\n第一章 总则 ........ 1\n\n第一节 适用范围\n", encoding="utf-8")
    (nested_dir / "b.md").write_text("# 第一章 总则\n\n# 一、基本定义\n", encoding="utf-8")

    result = run_pipeline_directory(input_dir, output_dir=output_dir, show_progress=False)

    assert result.file_count == 2
    assert (output_dir / "outputs" / "a.md").exists()
    assert (output_dir / "outputs" / "nested" / "b.md").exists()
    assert (output_dir / "artifacts" / "a" / "01_catalog_recall.json").exists()
    assert (output_dir / "pipeline_batch_result.json").exists()