from __future__ import annotations

from markdown_title_repair import load_runtime_config, run_pipeline
from markdown_title_repair.config import runtime_config_to_dict


def test_load_runtime_config_reads_mock_file() -> None:
    config = load_runtime_config("configs/mock.toml")

    assert config.write_artifacts is True
    assert config.output_dir == "artifacts/mock"
    assert config.show_progress is True
    assert config.title_repair.promote_numbered_plain_lines is True
    assert config.catalog_recall.max_gap == 1
    assert config.catalog_locate.strategy == "heuristic"
    assert runtime_config_to_dict(config)["catalog_recall"]["max_gap"] == 1
    assert runtime_config_to_dict(config)["show_progress"] is True



def test_load_runtime_config_reads_default_template() -> None:
    config = load_runtime_config("configs/default.toml")

    assert config.write_artifacts is True
    assert config.output_dir == "artifacts/default"
    assert config.show_progress is True
    assert config.catalog_locate.strategy == "heuristic"



def test_runtime_config_can_drive_pipeline() -> None:
    config = load_runtime_config("configs/mock.toml")
    result = run_pipeline("目录\n第一章 总则 ........ 1\n", runtime_config=config)

    assert result.get_stage("catalog_recall").status == "mock"