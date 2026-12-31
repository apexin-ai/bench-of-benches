# Time to Rebuild Broken Benchmark Regime

> **Read the full interactive report:** [https://www.apexin.com/bob/](https://www.apexin.com/bob/)

A model's score can change when someone fixes the grader, even if the model's answers stay exactly the same.

That is why we started **Benchmark of Benchmarks** at **Apex Intelligence**. This repository publishes verified before/after patches and diffs for major frontier benchmarks, and invites the AI community to make auditing, repairing, and maintaining public benchmarks a routine part of measuring progress.

## What's in This Repository

Each benchmark directory contains `before/`, `after/`, and `diff/` folders showing exact verifier, reference-answer, and environment fixes:

| Directory | Benchmark | Domain |
| --- | --- | --- |
| [`aa-lcr/`](aa-lcr/) | *AA-LCR* | Long-Context Document Reasoning |
| [`hle-diamond/`](hle-diamond/) | *HLE-Diamond (Text+Vision)* | Multimodal & Scientific Reasoning |
| [`ifbench/`](ifbench/) | *IFBench* | Instruction Following |
| [`osworld-v2.1/`](osworld-v2.1/) | *OSWorld 2.1* | Desktop Computer Use |
| [`tau2-bench/`](tau2-bench/) | *τ²-Bench* | Multi-Turn Tool-Use Agents |
| [`terminal-bench-science/`](terminal-bench-science/) | *Terminal-Bench Science v2* | Scientific Computing & Terminal Agents |

---

## 1. The Big Bench Boom and the Global Quality Landscape

Between 2018 and 2026, the annual number of benchmark-related papers grew roughly **60-fold**, from 111 to 6,611 (about 18 new benchmarks every day). Among the releases we audited, university-only releases fell from 50% to 34%, while startups and **commercial data labs** grew nearly 8-fold, from 4% to 30%.

We audited **1,454 mainstream AI benchmarks** drawn from frontier model cards, major open-source evaluation frameworks, and high-star GitHub and Hugging Face releases:

| Verdict | Share | What We Found |
| --- | ---: | --- |
| **Broken** | **64.2%** | At least 20% of tasks have confirmed defects, or a benchmark-wide verifier or environment failure is present. |
| **Flawed** | **17.3%** | Between 5% and 20% defective tasks, with no benchmark-wide failure. |
| **Reliable** | **18.4%** | Fewer than 5% defective tasks and no benchmark-wide failure. |

The United States (41.6%) and China (30.2%) together account for over 70% of global output, with reliability rates of 20.9% and 8.6%, respectively, both trailing Europe (12.2% of output, 31.9% reliable).

Across domains, failure rates track engineering complexity. The highest Broken rates appear in **Agents & Computer Use (87%)**, **Coding & Software Engineering (83%)**, and **Multimodal & Vision (77%)**, where tasks depend on live sandboxes, custom test environments, or external media.

## 2. Deep-Diving 151 Frontier Benchmarks

To measure exact task-level error rates, we audited **151 active frontier benchmarks (46,036 tasks)**:

- **Median defect rate: 65.0%.** Only 18 of the 151 benchmarks meet our Reliable standard (<5% defective).
- **21 benchmarks are 100% broken**, with confirmed defects affecting every audited task.
- **Four main defect categories:** Valid Solutions Rejected (**34%**), Reward Hacking (**29%**), Task & Reference Answer Defects (**28%**), and Environment & Execution Failures (**9%**).
- **Fixing verifiers changes leaderboard rankings:** Re-evaluating nine frontier models on both the original and repaired versions of five core benchmarks (*AA-LCR*, *IFBench*, *τ²-Bench*, *HLE-Diamond (Text+Vision)*, and *Terminal-Bench Science v2*) moved scores substantially and changed rankings across every benchmark.

## 3. Maintaining Benchmarks Like Software

Finding widespread flaws does not mean starting over. Out of 1,454 benchmarks, **69.8% (1,015)** retain real evaluation value once patched, and only **0.3%** are truly unrecoverable. In our deep audit of 151 frontier benchmarks, **59.6% to 72.8%** of hard defects were fixed without rewriting the core tasks.

Our audit points to four core engineering standards for treating benchmarks like maintained software:

- **Red-team verifiers like security code:** Checking that gold answers pass and blank answers fail is not enough. Nearly **29%** of defects are reward-hacking loopholes that slip past basic checks. Authors must lock offline assets, isolate grading paths, and test graders against shortcut attacks.
- **Verify equivalent solutions, not just one gold answer:** Another **34%** of defects reject valid work due to rigid checks like exact database hashes or strict formatting. A single gold run passes 100% on all of them. Before launch, run multiple model families and audit strong models' unexpected failures.
- **Enforce a noise floor for leaderboards and RL:** When top models sit closer than a benchmark's own defect rate, narrow score gaps are noise. Pin exact dataset and grader versions in every report, and never feed unaudited graders into RL reward loops.
- **Run benchmarks like maintained software:** Links break, packages drift, and new exploits appear over time. Platforms should run periodic offline checks, publish patch changelogs, and retire benchmarks whose confirmed bugs go unfixed.

## 4. Updates and Feedback

We plan to update this whitepaper every 6 to 12 months, re-auditing core frontier benchmarks and screening newly released popular ones.

To read the full interactive report, visit [apexin.com/bob](https://www.apexin.com/bob/). To stay updated, get in touch, or share any feedback and suggestions, visit our [website](https://www.apexin.com/) or open an issue or pull request in this [GitHub repository](https://github.com/apexin-ai/benchmark-of-benchmarks).
