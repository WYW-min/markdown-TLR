from __future__ import annotations

from markdown_title_repair import TitleRepairConfig
from markdown_title_repair.pipeline.batching import BatchPipelineRunner
from markdown_title_repair.pipeline.components import build_mock_batch_stages


def test_batch_runner_processes_documents_stage_by_stage() -> None:
    markdown_texts = {
        "doc_a.md": "目录\n第一章 总则 ........ 1\n\n# 第一节 适用范围\n",
        "doc_b.md": "# 第一章 总则\n\n# 一、基本定义\n",
    }
    stages = build_mock_batch_stages(TitleRepairConfig()).as_tuple()
    runner = BatchPipelineRunner(stages, show_progress=False)

    batch_context = runner.run(markdown_texts)

    assert batch_context.document_count == 2

    document_a = batch_context.get_document("doc_a.md")
    document_b = batch_context.get_document("doc_b.md")

    assert document_a.recall_result is not None
    assert document_a.locate_result is not None
    assert document_a.block_split_payload is not None
    assert document_a.pattern_table is not None
    assert document_a.candidates is not None
    assert document_a.final_mapping_payload is not None
    assert document_a.repair_result is not None
    assert "## 第一节 适用范围" in document_a.repair_result.markdown_text

    assert document_b.repair_result is not None
    assert "### 一、基本定义" in document_b.repair_result.markdown_text



def test_mock_batch_stages_currently_use_document_level_units() -> None:
    stages = build_mock_batch_stages().as_tuple()

    assert [stage.stage_name for stage in stages] == [
        "catalog_recall",
        "catalog_locate",
        "block_split",
        "pattern_build",
        "body_label",
        "final_mapping",
        "markdown_rewrite",
    ]
    assert stages[0].work_unit_scope == "document"
    assert stages[3].work_unit_scope == "document"
    assert stages[5].work_unit_scope == "document_reduce"