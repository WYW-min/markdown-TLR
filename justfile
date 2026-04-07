set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]

sample_file := "data/in/demo/修复前/01a64768b09c79a06b4970c4cffecb3f.md"
sample_dir := "data/in/demo/修复前"
repair_file_output := "data/out/sample.fixed.md"
repair_dir_output := "data/out/repair-dir"
pipeline_file_output := "data/artifacts/mock-file"
pipeline_dir_output := "data/artifacts/mock-batch"
progress_delay_ms := "300"

default:
    just --list

sync:
    uv sync

test:
    uv run --with pytest pytest

typecheck:
    uv run --with mypy mypy

cli-help:
    uv run md-tr --help

run:
    uv run md-tr pipeline {{sample_dir}} --config configs/mock.toml --output-dir {{pipeline_dir_output}}

run-slow:
    $env:MARKDOWN_TITLE_REPAIR_PROGRESS_DELAY_MS='{{progress_delay_ms}}'; uv run md-tr pipeline {{sample_dir}} --config configs/mock.toml --output-dir {{pipeline_dir_output}}

repair-file:
    uv run md-tr repair {{sample_file}} -o {{repair_file_output}}

repair-dir:
    uv run md-tr repair {{sample_dir}} -o {{repair_dir_output}}

pipeline-file:
    uv run md-tr pipeline {{sample_file}} --config configs/mock.toml --output-dir {{pipeline_file_output}}

pipeline-dir:
    uv run md-tr pipeline {{sample_dir}} --config configs/mock.toml --output-dir {{pipeline_dir_output}}

pipeline-dir-no-progress:
    uv run md-tr pipeline {{sample_dir}} --config configs/mock.toml --output-dir {{pipeline_dir_output}} --no-progress

clear-all:
    scripts/clear-all.bat