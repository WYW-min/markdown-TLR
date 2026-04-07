"""批量流水线的进度展示。"""

from __future__ import annotations

from dataclasses import dataclass

from tqdm import tqdm


@dataclass(slots=True)
class BatchProgressTracker:
    """统一维护批量流水线的总体进度与当前阶段进度。"""

    total_stages: int
    enabled: bool = True
    overall_progress: tqdm | None = None
    stage_progress: tqdm | None = None
    current_stage_name: str | None = None

    @classmethod
    def create(cls, total_stages: int, *, enabled: bool = True) -> "BatchProgressTracker":
        overall_progress = None
        if enabled:
            overall_progress = tqdm(
                total=total_stages,
                desc="批量流水线",
                unit="stage",
                position=0,
                leave=True,
                dynamic_ncols=True,
            )
        return cls(
            total_stages=total_stages,
            enabled=enabled,
            overall_progress=overall_progress,
        )

    def start_stage(self, stage_name: str, total: int, work_unit_scope: str) -> None:
        """开始一个阶段的进度条。"""
        if not self.enabled:
            return

        self.finish_stage(close_only=True)
        self.current_stage_name = stage_name
        if self.overall_progress is not None:
            self.overall_progress.set_postfix_str(f"当前阶段: {stage_name}")
            self.overall_progress.refresh()

        self.stage_progress = tqdm(
            total=total,
            desc=stage_name,
            unit=_scope_to_unit(work_unit_scope),
            position=1,
            leave=False,
            dynamic_ncols=True,
        )

    def advance(self, count: int = 1) -> None:
        """推进当前阶段进度。"""
        if not self.enabled or self.stage_progress is None:
            return
        self.stage_progress.update(count)

    def finish_stage(self, *, close_only: bool = False) -> None:
        """结束当前阶段，并在需要时推进总体进度。"""
        if not self.enabled:
            return

        if self.stage_progress is not None:
            self.stage_progress.close()
            self.stage_progress = None

        if not close_only and self.overall_progress is not None:
            self.overall_progress.update(1)
            if self.current_stage_name is not None:
                self.overall_progress.set_postfix_str(f"最近完成: {self.current_stage_name}")
                self.overall_progress.refresh()
        if not close_only:
            self.current_stage_name = None

    def close(self) -> None:
        """关闭所有进度条。"""
        self.finish_stage(close_only=True)
        if self.overall_progress is not None:
            self.overall_progress.set_postfix_str("")
            self.overall_progress.refresh()
            self.overall_progress.close()
            self.overall_progress = None


def _scope_to_unit(work_unit_scope: str) -> str:
    mapping = {
        "document": "doc",
        "document_reduce": "doc",
        "pattern_block": "block",
        "title_chunk": "chunk",
    }
    return mapping.get(work_unit_scope, "item")