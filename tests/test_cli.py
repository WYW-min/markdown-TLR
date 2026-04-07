from __future__ import annotations

from pathlib import Path

from markdown_title_repair.cli import main
from markdown_title_repair.core.logging import shutdown_logging


def test_cli_repairs_file_to_default_output_path(tmp_path: Path) -> None:
    input_path = tmp_path / "sample.md"
    input_path.write_text("# 第一节 适用范围\n", encoding="utf-8")

    exit_code = main(["repair", str(input_path)])

    output_path = input_path.with_suffix(".fixed.md")
    assert exit_code == 0
    assert output_path.exists()
    assert output_path.read_text(encoding="utf-8").strip() == "## 第一节 适用范围"



def test_cli_repairs_directory_to_output_dir(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    output_dir = tmp_path / "output"
    nested_dir = input_dir / "nested"
    nested_dir.mkdir(parents=True)
    (input_dir / "a.md").write_text("# 第一节 适用范围\n", encoding="utf-8")
    (nested_dir / "b.md").write_text("# 一、基本定义\n", encoding="utf-8")

    exit_code = main(["repair", str(input_dir), "--output", str(output_dir), "--no-progress"])

    assert exit_code == 0
    assert (output_dir / "a.md").exists()
    assert (output_dir / "nested" / "b.md").exists()



def test_cli_pipeline_runs_with_mock_config(tmp_path: Path) -> None:
    input_path = tmp_path / "sample.md"
    output_dir = tmp_path / "artifacts"
    input_path.write_text("目录\n第一章 总则 ........ 1\n第一节 范围 ........ 2\n", encoding="utf-8")

    exit_code = main(
        [
            "pipeline",
            str(input_path),
            "--config",
            "configs/mock.toml",
            "--output-dir",
            str(output_dir),
        ]
    )

    assert exit_code == 0
    assert (output_dir / "01_catalog_recall.json").exists()
    assert (output_dir / "pipeline_result.json").exists()



def test_cli_pipeline_runs_directory_in_batch_mode(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    output_dir = tmp_path / "pipeline_output"
    nested_dir = input_dir / "nested"
    nested_dir.mkdir(parents=True)
    (input_dir / "a.md").write_text("目录\n第一章 总则 ........ 1\n\n第一节 适用范围\n", encoding="utf-8")
    (nested_dir / "b.md").write_text("# 第一章 总则\n\n# 一、基本定义\n", encoding="utf-8")

    exit_code = main(
        [
            "pipeline",
            str(input_dir),
            "--output-dir",
            str(output_dir),
            "--no-progress",
        ]
    )

    assert exit_code == 0
    assert (output_dir / "outputs" / "a.md").exists()
    assert (output_dir / "outputs" / "nested" / "b.md").exists()
    assert (output_dir / "artifacts" / "a" / "pipeline_result.json").exists()



def test_cli_repair_directory_supports_no_progress(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    output_dir = tmp_path / "output"
    input_dir.mkdir(parents=True)
    (input_dir / "a.md").write_text("# 第一节 适用范围\n", encoding="utf-8")

    exit_code = main(["repair", str(input_dir), "--output", str(output_dir), "--no-progress"])

    assert exit_code == 0
    assert (output_dir / "a.md").exists()



def test_cli_error_only_shows_generic_console_message(capsys) -> None:
    shutdown_logging()
    exit_code = main(["repair", "missing.md"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "执行失败，请查看日志文件" in captured.err
    assert "Traceback" not in captured.err
    shutdown_logging()