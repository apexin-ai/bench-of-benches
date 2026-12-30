**Time to Rebuild Broken Benchmark Regime**

A model’s score can change when someone fixes the grader, even if the model’s answers stay exactly the same.

That’s why we started **Benchmark of Benchmarks** at **Apex Intelligence**. We invite the AI community to help make checking, repairing, and maintaining public benchmarks a routine part of measuring progress.

# 1. The Big Bench Boom and the Global Quality Landscape

Between 2018 and 2026, the annual number of benchmark-related papers grew nearly **60-fold**, from 111 to 6,611. Among the releases we audited, the share from academic institutions alone fell from 50% to 34%, while the share from startups and commercial data vendors rose from 4% to 30%.

We audited **1,454 benchmarks** drawn from frontier model cards, major open-source evaluation frameworks, and widely starred GitHub repositories.

| Rating | Share | What we found |
| --- | ---: | --- |
| **Broken** | **64.2%** | At least 20% of tasks were defective, or the verifier failed across the benchmark. |
| **Flawed** | **17.3%** | Parts remained usable despite substantial task-level errors. |
| **Reliable** | **18.4%** | The benchmark met our reliability standard. |

The United States and China accounted for 71.8% of the sample. The share rated Reliable was 20.9% in the United States, 8.6% in China, and 31.9% in Europe.

The highest rates of Broken benchmarks appeared in **Agents & Computer Use (87%)**, **Coding & Software Engineering (83%)**, and **Multimodal & Vision (77%)**. These domains often depend on live execution environments, custom test harnesses, or external media pipelines.

## A broken benchmark can still be worth keeping

Of the 1,454 benchmarks we audited, **1,015 (69.8%)** could still provide meaningful evaluations after repair. Only **0.3%** were beyond repair. In our work on 151 frontier benchmarks, we resolved **59.6% to 72.8% of hard defects** without rewriting the core tasks.

**Benchmarks need ongoing maintenance, just like software.** Authors should welcome corrections from outside researchers and the public. If known defects go unaddressed and no one takes responsibility for fixing them, evaluation platforms should retire the benchmark from their leaderboards.

## A six-stage integrity loop

We propose six checks for the community to apply throughout a benchmark’s lifetime.

**Before release · Benchmark authors**

1. Pin dependencies for offline use and remove irrelevant metadata that could reveal answers.
2. Test in an isolated, offline environment. Gold answers should score 100%. Empty outputs and simple shortcuts should score 0%.
3. Run several models to identify and fix or remove broken tasks before publication.

**During use · Model and reinforcement learning teams**

4. Audit grading scripts before using them to generate training rewards.
5. Report the exact dataset and grader versions. When leaderboard scores exceed 90%, check whether test defects could explain small gaps between models.

**After release · Platforms and independent auditors**

6. Track public feedback, publish a changelog for each fix, and periodically re-audit benchmarks. Retire those that remain broken or are no longer maintained.

## Report a benchmark defect

Every six months, Apex Intelligence will publish an updated *AI Benchmark Ecosystem Health Report*. We’ll re-audit core frontier benchmarks and screen popular new releases.

Researchers, engineers, and enterprises can report benchmark defects or verifier loopholes to **[tips@apex-intelligence.ai](mailto:tips@apex-intelligence.ai)**. This is a one-way submission channel. We’ll independently review submissions during our next audit cycle.
