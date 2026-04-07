"""日志初始化与单例 logger。"""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import sys
from typing import Any

from loguru import logger as _base_logger

logger = _base_logger

_STATE: dict[str, Any] = {
    "initialized": False,
    "run_id": None,
    "log_file_path": None,
    "log_dir": None,
    "log_kind": None,
}


def initialize_logging(log_dir: str | Path | None = None, *, force: bool = False) -> Path:
    """初始化日志系统，并返回本次运行的日志文件路径。"""
    if _STATE["initialized"] and not force:
        return _STATE["log_file_path"]

    if force:
        shutdown_logging()

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    resolved_log_dir = Path(log_dir) if log_dir is not None else resolve_default_log_dir()
    target_dir = resolved_log_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    log_file_path = target_dir / f"{run_id}.log"

    logger.remove()
    logger.add(
        sys.stderr,
        level="INFO",
        filter=_console_filter,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{message}</level>",
        colorize=True,
    )
    logger.add(
        log_file_path,
        level="DEBUG",
        encoding="utf-8",
        backtrace=True,
        diagnose=True,
        format=(
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<8} | "
            "{name}:{function}:{line} | {message}"
        ),
    )

    _STATE["initialized"] = True
    _STATE["run_id"] = run_id
    _STATE["log_file_path"] = log_file_path
    _STATE["log_dir"] = target_dir
    _STATE["log_kind"] = detect_log_kind() if log_dir is None else "custom"

    logger.info(
        "日志系统已初始化，run_id={}, log_file={}",
        run_id,
        log_file_path,
    )
    return log_file_path


def shutdown_logging() -> None:
    """关闭当前日志 sink，并重置日志状态。"""
    logger.remove()
    _STATE["initialized"] = False
    _STATE["run_id"] = None
    _STATE["log_file_path"] = None
    _STATE["log_dir"] = None
    _STATE["log_kind"] = None


def get_log_file_path() -> Path | None:
    """返回当前运行对应的日志文件路径。"""
    return _STATE["log_file_path"]


def get_run_id() -> str | None:
    """返回当前运行 ID。"""
    return _STATE["run_id"]


def get_log_dir() -> Path | None:
    """返回当前日志目录。"""
    return _STATE["log_dir"]


def get_log_kind() -> str | None:
    """返回当前日志类型。"""
    return _STATE["log_kind"]


def resolve_default_log_dir() -> Path:
    """根据当前运行上下文决定默认日志目录。"""
    explicit_dir = os.environ.get("MARKDOWN_TITLE_REPAIR_LOG_DIR")
    if explicit_dir:
        return Path(explicit_dir)
    return Path("logs") / detect_log_kind()


def detect_log_kind() -> str:
    """识别当前运行属于正式运行还是测试运行。"""
    explicit_kind = os.environ.get("MARKDOWN_TITLE_REPAIR_LOG_KIND")
    if explicit_kind:
        return explicit_kind.strip() or "run"

    if os.environ.get("PYTEST_CURRENT_TEST"):
        return "test"

    argv_text = " ".join(sys.argv).lower()
    if "unittest" in argv_text or "pytest" in argv_text:
        return "test"

    if any(module_name.startswith("unittest") for module_name in sys.modules):
        return "test"

    return "run"


def _console_filter(record: Any) -> bool:
    return bool(record["extra"].get("console", False))