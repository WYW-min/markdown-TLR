from __future__ import annotations

from pathlib import Path

from markdown_title_repair.core.logging import (
    detect_log_kind,
    get_log_dir,
    get_log_file_path,
    get_log_kind,
    initialize_logging,
    resolve_default_log_dir,
)


def test_initialize_logging_creates_timestamp_log_file(tmp_path: Path) -> None:
    log_path = initialize_logging(tmp_path / "logs", force=True)

    assert log_path.exists()
    assert log_path.parent.name == "logs"
    assert get_log_file_path() == log_path
    assert get_log_dir() == log_path.parent
    assert get_log_kind() == "custom"
    assert log_path.suffix == ".log"



def test_default_log_dir_is_logs_test_under_pytest() -> None:
    resolved = resolve_default_log_dir()

    assert detect_log_kind() == "test"
    assert resolved == Path("logs") / "test"



def test_explicit_log_kind_override_is_supported(monkeypatch) -> None:
    monkeypatch.setenv("MARKDOWN_TITLE_REPAIR_LOG_KIND", "run")

    assert detect_log_kind() == "run"
    assert resolve_default_log_dir() == Path("logs") / "run"



def test_explicit_log_dir_override_is_supported(tmp_path: Path, monkeypatch) -> None:
    override_dir = tmp_path / "custom-logs"
    monkeypatch.setenv("MARKDOWN_TITLE_REPAIR_LOG_DIR", str(override_dir))

    assert resolve_default_log_dir() == override_dir