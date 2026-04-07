"""流水线与批处理共用的轻量模型。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any, Literal

from markdown_title_repair.core.document import MarkdownLine, parse_markdown_lines
from markdown_title_repair.core.models import HeadingCandidate, PatternTable, TitleRepairResult
from markdown_title_repair.pipeline.stages.catalog_models import CatalogLocateResult, CatalogRecallResult

StageStatus = Literal["implemented", "mock"]

STAGE_CATALOG_RECALL = "catalog_recall"
STAGE_CATALOG_LOCATE = "catalog_locate"
STAGE_BLOCK_SPLIT = "block_split"
STAGE_PATTERN_BUILD = "pattern_build"
STAGE_BODY_LABEL = "body_label"
STAGE_FINAL_MAPPING = "final_mapping"
STAGE_MARKDOWN_REWRITE = "markdown_rewrite"

PIPELINE_STAGE_ORDER = (
    STAGE_CATALOG_RECALL,
    STAGE_CATALOG_LOCATE,
    STAGE_BLOCK_SPLIT,
    STAGE_PATTERN_BUILD,
    STAGE_BODY_LABEL,
    STAGE_FINAL_MAPPING,
    STAGE_MARKDOWN_REWRITE,
)


@dataclass(slots=True, frozen=True)
class PipelineStageResult:
    name: str
    status: StageStatus
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True, frozen=True)
class PipelineRunResult:
    input_line_count: int
    stages: tuple[PipelineStageResult, ...]
    final_markdown_text: str
    final_title_repair_result: TitleRepairResult | None = None

    def get_stage(self, name: str) -> PipelineStageResult | None:
        for stage in self.stages:
            if stage.name == name:
                return stage
        return None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "input_line_count": self.input_line_count,
            "stages": [stage.to_dict() for stage in self.stages],
            "final_markdown_text": self.final_markdown_text,
        }
        if self.final_title_repair_result is not None:
            payload["final_title_repair_result"] = self.final_title_repair_result.to_dict()
        return payload

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


@dataclass(slots=True, frozen=True)
class BatchWorkItem:
    document_id: str
    payload: Any


@dataclass(slots=True)
class BatchDocumentState:
    document_id: str
    markdown_text: str
    relative_path: Path
    lines: list[MarkdownLine] = field(default_factory=list)
    recall_result: CatalogRecallResult | None = None
    locate_result: CatalogLocateResult | None = None
    block_split_payload: dict[str, Any] | None = None
    pattern_table: PatternTable | None = None
    candidates: list[HeadingCandidate] | None = None
    final_mapping_payload: dict[str, Any] | None = None
    repair_result: TitleRepairResult | None = None
    stage_results: dict[str, PipelineStageResult] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.lines:
            self.lines = parse_markdown_lines(self.markdown_text)

    def record_stage_result(self, stage_name: str, payload: dict[str, Any], *, status: StageStatus = "mock") -> None:
        self.stage_results[stage_name] = PipelineStageResult(stage_name, status, payload)

    def to_pipeline_run_result(self) -> PipelineRunResult:
        final_markdown_text = self.repair_result.markdown_text if self.repair_result else self.markdown_text
        ordered_stage_names = [name for name in PIPELINE_STAGE_ORDER if name in self.stage_results]
        ordered_stage_names.extend(name for name in self.stage_results if name not in PIPELINE_STAGE_ORDER)
        return PipelineRunResult(
            input_line_count=len(self.lines),
            stages=tuple(self.stage_results[name] for name in ordered_stage_names),
            final_markdown_text=final_markdown_text,
            final_title_repair_result=self.repair_result,
        )


@dataclass(slots=True)
class PipelineBatchContext:
    documents: dict[str, BatchDocumentState]

    @classmethod
    def from_markdown_texts(cls, markdown_texts: dict[str, str], relative_paths: dict[str, Path] | None = None) -> "PipelineBatchContext":
        return cls(
            documents={
                document_id: BatchDocumentState(
                    document_id=document_id,
                    markdown_text=markdown_text,
                    relative_path=(relative_paths[document_id] if relative_paths and document_id in relative_paths else Path(document_id)),
                )
                for document_id, markdown_text in markdown_texts.items()
            }
        )

    @property
    def document_count(self) -> int:
        return len(self.documents)

    def ordered_documents(self) -> list[BatchDocumentState]:
        return sorted(self.documents.values(), key=lambda item: item.relative_path.as_posix())

    def get_document(self, document_id: str) -> BatchDocumentState:
        return self.documents[document_id]

    def to_result(self) -> "PipelineBatchResult":
        return PipelineBatchResult(
            items=[
                PipelineBatchItemResult(
                    document_id=document.document_id,
                    relative_path=document.relative_path,
                    result=document.to_pipeline_run_result(),
                )
                for document in self.ordered_documents()
            ]
        )


@dataclass(slots=True, frozen=True)
class PipelineBatchItemResult:
    document_id: str
    relative_path: Path
    result: PipelineRunResult

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "relative_path": self.relative_path.as_posix(),
            "result": self.result.to_dict(),
        }


@dataclass(slots=True)
class PipelineBatchResult:
    items: list[PipelineBatchItemResult] = field(default_factory=list)

    @property
    def file_count(self) -> int:
        return len(self.items)

    @property
    def total_input_line_count(self) -> int:
        return sum(item.result.input_line_count for item in self.items)

    @property
    def total_changed_line_count(self) -> int:
        return sum(
            item.result.final_title_repair_result.changed_line_count if item.result.final_title_repair_result is not None else 0
            for item in self.items
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_count": self.file_count,
            "total_input_line_count": self.total_input_line_count,
            "total_changed_line_count": self.total_changed_line_count,
            "items": [item.to_dict() for item in self.items],
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)