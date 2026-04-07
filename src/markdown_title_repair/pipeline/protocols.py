"""流水线阶段组件与批处理适配的轻量协议。"""

from __future__ import annotations

import os
import time
from typing import Any, Protocol, cast

from markdown_title_repair.core.logging import logger
from markdown_title_repair.pipeline.models import BatchWorkItem, PipelineBatchContext
from markdown_title_repair.pipeline.stages.catalog_models import CatalogLocateResult, CatalogRecallResult

_PROGRESS_DELAY_ENV = "MARKDOWN_TITLE_REPAIR_PROGRESS_DELAY_MS"


class RunComponentProtocol(Protocol):
    """最小通用组件协议，只约束存在 `run(...)` 方法。"""

    def run(self, *args: Any, **kwargs: Any) -> Any:
        """执行组件逻辑。"""


class CatalogRecallComponentProtocol(Protocol):
    """目录召回组件协议。"""

    def run(self, markdown_text: str) -> CatalogRecallResult:
        """执行目录候选召回。"""


class CatalogLocateComponentProtocol(Protocol):
    """目录边界定位组件协议。"""

    def run(self, markdown_text: str, recall_result: CatalogRecallResult) -> CatalogLocateResult:
        """执行目录边界定位。"""


class BatchStageProtocol(Protocol):
    """批处理阶段协议。"""

    stage_name: str
    work_unit_scope: str

    def collect_work_items(self, batch_context: PipelineBatchContext) -> list[BatchWorkItem]:
        """从批处理上下文中展开当前阶段的工作单元。"""

    def run_one(self, work_item: BatchWorkItem) -> Any:
        """执行单个工作单元。"""

    def merge_one(self, batch_context: PipelineBatchContext, work_item: BatchWorkItem, result: Any) -> None:
        """将单个工作单元结果回写到批处理上下文。"""


class BatchRunnableStageProtocol(BatchStageProtocol, Protocol):
    """可直接被批处理 runner 调用的阶段协议。"""

    def run_batch(self, batch_context: PipelineBatchContext, progress_tracker: Any | None = None) -> None:
        """运行一个阶段的批处理。"""


class MapBatchMixin:
    """为 map 型阶段提供默认的批处理增强。"""

    def run_batch(self, batch_context: PipelineBatchContext, progress_tracker: Any | None = None) -> None:
        stage = cast(BatchStageProtocol, self)
        work_items = stage.collect_work_items(batch_context)
        progress_delay_seconds = _resolve_progress_delay_seconds()
        logger.debug(
            "批量阶段展开完成: stage={}，work_item_count={}，work_unit_scope={}，progress_delay_seconds={}",
            stage.stage_name,
            len(work_items),
            stage.work_unit_scope,
            progress_delay_seconds,
        )

        if progress_tracker is not None:
            progress_tracker.start_stage(stage.stage_name, len(work_items), stage.work_unit_scope)

        try:
            for index, work_item in enumerate(work_items, start=1):
                logger.debug(
                    "执行阶段工作单元: stage={}，index={}，document_id={}",
                    stage.stage_name,
                    index,
                    work_item.document_id,
                )
                result = stage.run_one(work_item)
                stage.merge_one(batch_context, work_item, result)
                if progress_tracker is not None:
                    progress_tracker.advance()
                if progress_delay_seconds > 0:
                    time.sleep(progress_delay_seconds)
        finally:
            if progress_tracker is not None:
                progress_tracker.finish_stage()


def _resolve_progress_delay_seconds() -> float:
    raw_value = os.environ.get(_PROGRESS_DELAY_ENV, "").strip()
    if not raw_value:
        return 0.0

    try:
        delay_ms = float(raw_value)
    except ValueError:
        logger.warning("无效的进度演示延时配置: {}={}，将忽略。", _PROGRESS_DELAY_ENV, raw_value)
        return 0.0

    if delay_ms <= 0:
        return 0.0
    return delay_ms / 1000.0