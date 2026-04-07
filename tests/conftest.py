from __future__ import annotations

import sys
from pathlib import Path

import pytest

from markdown_title_repair.core.logging import shutdown_logging

SRC_PATH = Path(__file__).resolve().parents[1] / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


@pytest.fixture(autouse=True)
def _reset_logging_state() -> None:
    shutdown_logging()
    yield
    shutdown_logging()