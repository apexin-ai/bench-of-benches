# Benchmark Fixes (`bench-fixes`)

Before/after task definitions, evaluator patches, and unified diffs for 6 flagship AI evaluation benchmarks audited and repaired in our whitepaper evaluation suite.

本仓库收录白皮书涉及的 6 个核心 AI 评测基准的**修复前（`before/`）**、**修复后（`after/`）**文件与**标准统一差异（`diff/`）**，不包含原始大型二进制镜像、VM 资产或文档压缩包。

## Overview / 总览

| Benchmark | Upstream Source & Pinned Commit | Patched / Cohort | Repair Scope / 修改摘要 |
| --- | --- | :---: | --- |
| [`terminal-bench-science/`](./terminal-bench-science/) | `harbor-framework/terminal-bench-science` @ `f81afac4` (`v0.1.0`) | **17 / 70** | 15 verifier-side deterministic test/scoring repairs (23 files, SHA-256 verified) + 3 pre-agent environment de-leakage transforms (`variable-star-vetting`, `ambient-rna-correction`, `clinical-metadata-recovery`; 1 task overlaps both layers). |
| [`hle-diamond/`](./hle-diamond/) | `cais/hle-diamond` @ `04eeb7ef` (`text_only` + `vision_only`) | **29 / 1,000** | Full before/after task JSONs extracted from verified upstream `dataset.parquet` (`sha256: 2b342190...`): **16 / 728 Text** (11 question-only, 4 answer-only, 1 question+answer) + **13 / 272 Vision** (4 question-only, 5 answer-only, 1 question+answer, and 3 image-only repairs with paired `before/` & `after/` PNG/JPEG assets; 100% pre/post SHA-256 verified). |
| [`tau2-bench/`](./tau2-bench/) | `sierra-research/tau2-bench` @ `fc0055dc` (`v1.0.1`) | **127 / 278** | Filtered modified task definitions across `airline` (2), `retail` (1), and `telecom` (84), plus evaluator & environment fixes (`retail/tools.py` multi-item exchange, `evaluator_nl_assertions.py` completeness/order checks, `evaluator_env.py` canonical order-invariant hashing for 6 airline tasks, `telecom/user_tools.py` VPN deepcopy, and `tech_support_workflow.md`). |
| [`ifbench/`](./ifbench/) | `allenai/IFBench` @ `36e538d6` | **217 / 300** | Zero prompt edits; deterministic evaluator code repairs only (`ifbench/instructions.py`, `ifbench/instructions_util.py`) covering 40 confirmed-fixable constraint checker defects affecting 217 tasks. |
| [`aa-lcr/`](./aa-lcr/) | `ArtificialAnalysis/AA-LCR` @ `9a77ef56` (`v1.1`) | **27 / 100** | Filtered 27 modified rows (`tasks_27.json` & `tasks_27.csv`), percentage-point vs. relative-percentage distinction in `judge_system_prompt.txt`, 4 modified source document `.txt` files (without the 4 MB zip), and 4 UTF-8/NFC archive filename encoding repairs. |
| [`osworld-v2.1/`](./osworld-v2.1/) | `xlang-ai/OSWorld` (`osworld-v2.1`) @ `d1f4b375` / `0a1aadad` | **61 / 81** | 61 repaired task evaluators (`evaluation_examples/task_class/task_*.py`, including dataset-staged `task_048.py` and `task_065.py`) and 2 shared metric modules (`desktop_env/evaluators/metrics/{docs,general}.py`), with zero VM/media asset blobs. |

## Repository Structure / 目录结构

Every benchmark directory contains **only** three subdirectories:

```text
<benchmark>/
├── before/   # Exact upstream files prior to repair
├── after/    # Exact repaired files
└── diff/     # Unified diffs generated directly via `diff -ruN before after`
```

You can independently reproduce and verify the diffs inside any benchmark directory with:

```bash
cd <benchmark> && diff -ruN before after
```
