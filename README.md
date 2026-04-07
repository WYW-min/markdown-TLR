# Markdown 标题层级修复

一个独立的 GitHub 仓库，目标是将 OCR 后 Markdown 文档中的标题层级修复能力工程化，并以可一键安装的 `pip` 包形式交付。（之后补齐专利）

## 当前定位

本仓库是作品母体和代码母体。

首个阶段目标不是做“大而全的 Markdown 整体修复平台”，而是先打穿一个清晰场景：

- Markdown 标题层级修复
- 目录结构先验驱动的层级恢复
- 可安装、可调用、可测试的 Python 包

## 第一阶段目标

第一阶段交付物包括：

- 独立开源 GitHub 仓库
- 本地可一键安装的 `pip` 包
- 稳定的 Python API
- 基础 CLI
- 最小样例与测试

建议的本阶段开发形态是：

```bash
uv sync
uv run md-tr --help
```

对外仍保持标准 `pip` 包交付，后续稳定后再考虑发布到 PyPI。

## 快速开始

推荐使用 `uv` 管理本地开发环境并运行命令。

初始化本地环境：

```bash
uv sync
```

命令行修复单个 Markdown 文件：

```bash
uv run md-tr repair input.md -o output.md
```

命令行批量修复目录中的 `.md` 文件：

```bash
uv run md-tr repair input_dir -o output_dir
```

运行单文件 mock 流水线并落盘中间结果：

```bash
uv run md-tr pipeline input.md --config configs/mock.toml --output-dir artifacts/mock-file
```

运行目录级 mock 流水线并同时输出：
- `outputs/`：修复后的 Markdown
- `artifacts/`：每篇文档的阶段 JSON 与最终 Markdown
- `summary.json` 与 `pipeline_batch_result.json`

```bash
uv run md-tr pipeline input_dir --config configs/mock.toml --output-dir artifacts/mock-batch
```

关闭批量进度条：

```bash
uv run md-tr pipeline input_dir --config configs/mock.toml --output-dir artifacts/mock-batch --no-progress
```

也可以直接使用模块入口：

```bash
uv run python -m markdown_title_repair pipeline input_dir --config configs/mock.toml --output-dir artifacts/mock-batch
```

Python API：

```python
from markdown_title_repair import (
    repair_markdown_titles,
    run_pipeline,
    run_pipeline_directory,
    save_pipeline_artifacts,
)

result = repair_markdown_titles("# 第一节 适用范围")
pipeline_result = run_pipeline("目录\n第一章 总则 ........ 1")
batch_result = run_pipeline_directory(
    "data/in/demo/修复前",
    config_path="configs/mock.toml",
    output_dir="data/artifacts/mock-batch",
)

save_pipeline_artifacts(pipeline_result, "artifacts/mock-file")
print(result.markdown_text)
print(batch_result.file_count)
```

在源码模式下运行测试（当前基于 `pytest`）：

```bash
uv run --with pytest pytest
uv run --with mypy mypy
```

## just 一键运行

仓库已经提供了 `justfile`，可以直接用默认样例一键运行。

查看任务：

```bash
just
```

最常用的几个任务：

```bash
just sync
just test
just typecheck
just run
just repair-file
just repair-dir
just pipeline-file
just pipeline-dir
```

其中：

- `just run`：直接对 `data/in/demo/修复前/` 跑目录级 mock pipeline
- `just pipeline-file`：对默认样例文件跑单文件 pipeline
- `just repair-file`：对默认样例文件直接做最终标题修复

## 支持的使用方式

当前包同时支持三种入口：

- CLI 运行：`uv run md-tr ...`，对应 `pyproject.toml` 中的 `[project.scripts]`
- 模块运行：`uv run python -m markdown_title_repair ...`，默认执行 `src/markdown_title_repair/__main__.py`
- import 调用：`from markdown_title_repair import repair_markdown_titles`，对应 `src/markdown_title_repair/api.py` 和 `src/markdown_title_repair/__init__.py`

这三种入口最终都会汇到同一套核心修复逻辑，避免命令行、模块入口和 Python API 各自分叉。

## mock 配置

当前仓库提供两份配置：

- [configs/mock.toml](./configs/mock.toml)：当前 mock 运行配置
- [configs/default.toml](./configs/default.toml)：面向后续真实实现的默认模板配置

它们的作用是：

- 集中放置标题修复、目录阶段和流水线落盘配置
- 将 mock 配置和默认模板配置显式分开

## 日志目录

默认情况下，日志会按运行上下文自动分流：

- 正式运行：`logs/run/`
- 测试运行：`logs/test/`

如需覆盖，可设置环境变量：

- `MARKDOWN_TITLE_REPAIR_LOG_KIND`
- `MARKDOWN_TITLE_REPAIR_LOG_DIR`
## pip 兼容安装

本项目内部推荐使用 `uv`，但对外仍保持标准 `pip` 包兼容：

```bash
pip install .
```

## 当前能力边界

`v0.1` 只聚焦：

- Markdown 标题层级修复

暂不把以下能力纳入首个版本正式范围：

- 表格恢复
- 公式恢复
- 通用 Markdown 全量修复

这样做是为了先把一个能力链做深、做稳、做成可复用资产。

## 方法主线

仓库当前坚持的技术主线是：

`目录召回 -> 目录边界确定 -> 模式块 -> 模式表 -> 正文标题层级判定 -> 最终层级映射 -> Markdown 写回`

其中：

- 模式表是中间结构层，不是最终目录树
- 模式表优先做轻量原型
- 模式表更适合作为块内局部先验，而不是全局唯一规则表
- 当前整体 pipeline 已先以 mock 方式串通，后续逐段替换为真实实现

## 当前结构

当前代码按“阶段实现”和“总线编排”分层：

- `src/markdown_title_repair/pipeline/stages/`：7 个阶段组件，按阶段拆文件
- `src/markdown_title_repair/pipeline/runner.py`：单文档流水线编排
- `src/markdown_title_repair/pipeline/batching.py`：目录批量流水线编排与批量产物写出
- `src/markdown_title_repair/pipeline/progress.py`：批量阶段进度条
- `src/markdown_title_repair/pipeline/protocols.py`：轻量组件协议，只约束 `run(...)`
- `src/markdown_title_repair/pipeline/components.py`：mock 组件与批量阶段装配
- `src/markdown_title_repair/config.py`：运行时配置加载与组件初始化参数
- `src/markdown_title_repair/api.py`：对外 Python API
- `tests/`：按入口与阶段补最小测试

这样做的目的不是上重框架，而是先确保：

- 每个阶段都可以独立替换
- 每个阶段效果可以单独验证
- 全局参数和组件参数可以分开管理
- 中间结果可以统一序列化为 JSON 落盘

## 后续路线

在标题层级修复的 `pip` 包稳定后，再继续推进：

1. benchmark 与样本扩充
2. 表格恢复与公式恢复等新模块
3. 面向 MinerU 的薄适配层

## 参考文档

- [项目背景说明](./docs/codex.md)
- [整体方案](./docs/整体方案.md)