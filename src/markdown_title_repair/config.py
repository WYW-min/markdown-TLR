"""配置加载与配置对象转换。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any, Literal, cast

from markdown_title_repair.core.models import TitleRepairConfig
from markdown_title_repair.pipeline.stages.catalog_locate import CatalogLocateConfig
from markdown_title_repair.pipeline.stages.catalog_recall import CatalogRecallConfig

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

CatalogLocateStrategy = Literal["heuristic", "llm"]


@dataclass(slots=True, frozen=True)
class PipelineRuntimeConfig:
    write_artifacts: bool = True
    output_dir: str = "artifacts/mock"
    show_progress: bool = True
    title_repair: TitleRepairConfig = TitleRepairConfig()
    catalog_recall: CatalogRecallConfig = CatalogRecallConfig()
    catalog_locate: CatalogLocateConfig = CatalogLocateConfig()


def load_runtime_config(config_path: str | Path) -> PipelineRuntimeConfig:
    """从 TOML 文件加载运行时配置。"""
    path = Path(config_path)
    raw = tomllib.loads(path.read_text(encoding="utf-8"))

    title_section = raw.get("title", {})
    pipeline_section = raw.get("pipeline", {})
    catalog_recall_section = raw.get("catalog_recall", {})
    catalog_locate_section = raw.get("catalog_locate", {})
    return PipelineRuntimeConfig(
        write_artifacts=bool(pipeline_section.get("write_artifacts", True)),
        output_dir=str(pipeline_section.get("output_dir", "artifacts/mock")),
        show_progress=bool(pipeline_section.get("show_progress", True)),
        title_repair=TitleRepairConfig(
            promote_numbered_plain_lines=bool(title_section.get("promote_numbered_plain_lines", True)),
            max_promoted_title_length=int(title_section.get("max_promoted_title_length", 80)),
        ),
        catalog_recall=CatalogRecallConfig(max_gap=int(catalog_recall_section.get("max_gap", 1))),
        catalog_locate=CatalogLocateConfig(strategy=_resolve_catalog_locate_strategy(catalog_locate_section.get("strategy", "heuristic"))),
    )


def resolve_output_dir(runtime_config: PipelineRuntimeConfig, output_dir: str | Path | None) -> Path:
    """解析流水线产物输出目录。"""
    if output_dir is not None:
        return Path(output_dir)
    return Path(runtime_config.output_dir)


def runtime_config_to_dict(config: PipelineRuntimeConfig) -> dict[str, Any]:
    """将运行时配置转成普通字典，便于调试或落盘。"""
    return {
        "write_artifacts": config.write_artifacts,
        "output_dir": config.output_dir,
        "show_progress": config.show_progress,
        "title": {
            "promote_numbered_plain_lines": config.title_repair.promote_numbered_plain_lines,
            "max_promoted_title_length": config.title_repair.max_promoted_title_length,
        },
        "catalog_recall": {
            "max_gap": config.catalog_recall.max_gap,
        },
        "catalog_locate": {
            "strategy": config.catalog_locate.strategy,
        },
    }


def _resolve_catalog_locate_strategy(raw_value: Any) -> CatalogLocateStrategy:
    value = str(raw_value).strip()
    if value not in {"heuristic", "llm"}:
        raise ValueError(f"不支持的 catalog_locate.strategy: {raw_value}")
    return cast(CatalogLocateStrategy, value)