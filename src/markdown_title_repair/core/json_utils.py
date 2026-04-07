"""JSON 序列化小工具。"""

from __future__ import annotations

import json
from typing import Any


def dump_json(payload: Any, *, indent: int = 2) -> str:
    """输出统一格式的 JSON 字符串。"""
    return json.dumps(payload, ensure_ascii=False, indent=indent)