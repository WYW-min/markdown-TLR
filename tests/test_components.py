from __future__ import annotations

from markdown_title_repair.core.document import parse_markdown_lines
from markdown_title_repair.core.models import TitleRepairConfig
from markdown_title_repair.pipeline.stages import (
    CatalogLocateConfig,
    CatalogRecallConfig,
    MockBlockSplitComponent,
    MockBodyLabelComponent,
    MockCatalogLocateComponent,
    MockCatalogRecallComponent,
    MockFinalMappingComponent,
    MockMarkdownRewriteComponent,
    MockPatternBuildComponent,
)


def test_mock_stages_can_run_stage_by_stage() -> None:
    source = "\n".join(
        [
            "目录",
            "第一章 总则 ........ 1",
            "第一节 范围 ........ 2",
            "",
            "第一章 总则",
            "",
            "第一节 适用范围",
        ]
    )
    config = TitleRepairConfig()
    lines = parse_markdown_lines(source)

    recall_component = MockCatalogRecallComponent(CatalogRecallConfig(max_gap=1))
    locate_component = MockCatalogLocateComponent(CatalogLocateConfig(strategy="heuristic"))
    block_component = MockBlockSplitComponent()
    pattern_component = MockPatternBuildComponent(config)
    body_label_component = MockBodyLabelComponent()
    final_mapping_component = MockFinalMappingComponent()
    rewrite_component = MockMarkdownRewriteComponent()

    recall_result = recall_component.run(source)
    locate_result = locate_component.run(source, recall_result)
    block_payload = block_component.run(lines, locate_result)
    pattern_table = pattern_component.run(lines)
    candidates = body_label_component.run(lines, config, pattern_table)
    final_mapping_payload = final_mapping_component.run(candidates, pattern_table)
    rewrite_result = rewrite_component.run(source, config)

    assert recall_result.windows
    assert locate_result.boundary is not None
    assert block_payload["block_count"] >= 1
    assert pattern_table.rows
    assert candidates
    assert final_mapping_payload["mapping_count"] > 0
    assert "## 第一节 适用范围" in rewrite_result.markdown_text