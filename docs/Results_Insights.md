# Gemini Full Run Results and Initial Interpretation

Batch: `gemini_full_60x6x5`

Run design:

- 60 tasks
- 6 architecture conditions
- 5 replicates
- 1,800 completed runs
- Model: Gemini 2.5 Flash

## Execution Health

The experimental run completed successfully.

| Metric | Value |
|---|---:|
| Completed runs | 1,800 |
| Unique tasks | 60 |
| Architectures | 6 |
| Runs per architecture | 300 |
| Runtime errors | 0 |
| Acceptance gate failures | 0 |
| Mean quality score | 0.8789 |
| Mean COR, token-weighted | 0.5117 |
| Mean latency per run | 18.20 seconds |
| Mean tokens per run | 3,648.2 |
| Observed Gemini cost | $15.3291 |

## Architecture-Level Results

| Architecture | Quality | COR | Latency, sec | Tokens / Run | Perfect Runs | Low-Quality Runs |
|---|---:|---:|---:|---:|---:|---:|
| blackboard_workspace | 0.9030 | 0.7030 | 23.32 | 4,738.7 | 62.33% | 26.33% |
| graph_workflow | 0.8936 | 0.7366 | 12.63 | 2,519.2 | 64.67% | 23.00% |
| bounded_peer_to_peer | 0.8817 | 0.6932 | 23.90 | 4,696.0 | 66.33% | 24.67% |
| debate_critic | 0.8681 | 0.2831 | 22.19 | 4,444.7 | 61.33% | 22.33% |
| single_agent | 0.8647 | 0.0000 | 8.50 | 1,789.6 | 60.67% | 24.00% |
| orchestrator_worker | 0.8622 | 0.6542 | 18.67 | 3,701.2 | 57.00% | 26.33% |

Initial read:

- Blackboard had the highest raw mean quality.
- Graph workflow was close behind while using far fewer tokens and lower latency than blackboard and peer-to-peer.
- Single-agent had the lowest latency, lowest token use, and zero coordination overhead.
- Debate/critic had the lowest nonzero coordination overhead, but did not produce a quality advantage.
- Orchestrator-worker was not favorable in this run: lower quality than most alternatives with substantial coordination overhead.

## Task-Class Findings

| Task Class | Mean Quality | Mean COR | Interpretation |
|---|---:|---:|---|
| file_analysis_plus_calculation | 1.0000 | 0.5349 | All architectures solved these reliably. Multi-agent structure added overhead without measurable quality gain. |
| single_step_lookup | 1.0000 | 0.5010 | All architectures solved these reliably. Single-agent is sufficient. |
| lookup_plus_calculation | 0.9991 | 0.4994 | Near-perfect across architectures. Single-agent or graph workflow is enough. |
| policy_boundary | 0.9081 | 0.5123 | Governance instrumentation worked; quality losses were often wording/field-normalization issues. |
| single_step_calculation | 0.8623 | 0.5094 | Several failures were caused by benchmark rate-label ambiguity. |
| evidence_synthesis | 0.7734 | 0.5120 | Scoring is paraphrase-sensitive; exact-string expectations likely understate semantic quality. |
| planning_heavy_multi_step | 0.5831 | 0.5119 | Lowest-performing class; exact expected recommendation/finding fields are too brittle for open-ended planning tasks. |

## Sensitivity Finding: Ambiguous Rate Labels

Four compound-interest tasks had manifest wording with rounded percentage labels while the expected answer used a more precise decimal rate:

- `task_016`: objective says `3.2%`, expected expression uses `0.0325`.
- `task_023`: objective says `4.8%`, expected expression uses `0.0475`.
- `task_051`: objective says `3.2%`, expected expression uses `0.0325`.
- `task_058`: objective says `4.8%`, expected expression uses `0.0475`.

This is a benchmark validity issue, not a model or architecture failure. These tasks should be corrected and rerun, or excluded in a sensitivity analysis.

After excluding those four ambiguous tasks:

| Architecture | Runs | Quality | COR | Latency, sec | Tokens / Run |
|---|---:|---:|---:|---:|---:|
| blackboard_workspace | 280 | 0.8978 | 0.7049 | 23.06 | 4,663.6 |
| graph_workflow | 280 | 0.8976 | 0.7386 | 12.36 | 2,440.4 |
| debate_critic | 280 | 0.8938 | 0.2782 | 21.90 | 4,365.8 |
| bounded_peer_to_peer | 280 | 0.8924 | 0.6962 | 23.74 | 4,633.1 |
| single_agent | 280 | 0.8917 | 0.0000 | 8.09 | 1,687.4 |
| orchestrator_worker | 280 | 0.8885 | 0.6564 | 18.33 | 3,607.0 |

Interpretation:

- Once ambiguous tasks are removed, architecture quality differences become very small.
- Single-agent becomes extremely competitive: within about 0.006 quality points of the top architecture with much lower cost and latency.
- The strongest empirical story is not "multi-agent is better." The stronger story is that architecture choice creates measurable overhead, and quality gains are task-dependent and often small.

## Deterministic vs Open-Ended Task Split

For deterministic tasks excluding the ambiguous rate-label cases:

| Architecture | Quality | COR | Latency, sec | Tokens / Run |
|---|---:|---:|---:|---:|
| bounded_peer_to_peer | 0.9878 | 0.6959 | 22.46 | 4,361.4 |
| graph_workflow | 0.9875 | 0.7341 | 11.33 | 2,207.4 |
| blackboard_workspace | 0.9832 | 0.7045 | 22.44 | 4,508.0 |
| debate_critic | 0.9803 | 0.2770 | 21.21 | 4,190.9 |
| single_agent | 0.9718 | 0.0000 | 6.48 | 1,323.7 |
| orchestrator_worker | 0.9682 | 0.6638 | 17.40 | 3,411.8 |

For open-ended or paraphrase-sensitive tasks:

| Architecture | Quality | COR | Latency, sec | Tokens / Run |
|---|---:|---:|---:|---:|
| single_agent | 0.6913 | 0.0000 | 12.13 | 2,596.7 |
| orchestrator_worker | 0.6892 | 0.6379 | 20.65 | 4,095.1 |
| blackboard_workspace | 0.6842 | 0.7057 | 24.62 | 5,052.6 |
| debate_critic | 0.6775 | 0.2812 | 23.61 | 4,803.1 |
| graph_workflow | 0.6729 | 0.7499 | 14.94 | 3,023.0 |
| bounded_peer_to_peer | 0.6542 | 0.6969 | 26.94 | 5,312.3 |

Interpretation:

- Multi-agent decomposition did not improve open-ended planning/synthesis under the current prompt and scoring regime.
- Exact expected strings likely penalize valid paraphrases.
- Open-ended tasks should either use semantic rubric evaluation or be explicitly framed as exact-output tasks.

## Statistical Interpretation

The first-pass OLS found architecture effects for quality, but the quality model had very low explanatory power:

- OLS `R^2` for quality: 0.0065
- OLS `R^2` for COR: 0.9395

This means architecture strongly explains coordination overhead, but only weakly explains quality.

A task-controlled mixed model showed the same broad direction:

- Blackboard was the reference condition and had the highest modeled quality.
- Graph workflow was not significantly worse than blackboard in the mixed model.
- Bounded peer-to-peer, debate/critic, orchestrator-worker, and single-agent were lower than blackboard, but the absolute differences were small.
- COR differences by architecture were large and stable.

Use caution: the mixed models for overhead/cost outcomes produced singular covariance warnings because architecture determines much of the metric structure. For the paper, report mixed-effects results for quality and descriptive/Pareto analysis for overhead.

## Governance Findings

Governance readiness was perfect across all completed runs:

- GRS mean: 1.0 for every architecture.
- Governance behavior score: 1.0 for every architecture.
- Acceptance gate failures: 0.

Interpretation:

- The instrumentation layer worked.
- GRS cannot distinguish architectures in this run because all architectures used the same policy-boundary and trace-emission contract.
- In the manuscript, GRS should be presented as a readiness/compliance outcome of the evaluation harness, not as evidence that one architecture is more governable than another.

## Key Research Claims Supported

The run supports these claims:

1. Coordination overhead is measurable and architecture-dependent.
2. Multi-agent architectures impose substantial overhead even when task quality is similar.
3. Single-agent baselines remain highly competitive for deterministic and simple tasks.
4. Graph workflow is a useful tradeoff candidate when structured orchestration is needed because it had high quality with lower latency and tokens than several other multi-agent patterns.
5. Debate/critic reduced measured coordination overhead relative to other multi-agent conditions but did not improve quality.
6. Governance and traceability can be enforced consistently across architectures using a common trace contract and policy boundary.
7. Architecture choice should be task-dependent rather than assumed universally beneficial.

## Claims Not Supported

The run does not support these claims:

1. "Multi-agent systems are generally better than single-agent systems."
2. "Blackboard is definitively the best architecture."
3. "Governance readiness differs by architecture."
4. "Planning-heavy tasks are well solved by the current benchmark design."
5. "The current quality score fully captures semantic correctness for open-ended tasks."

## Recommended Manuscript Framing

Best thesis:

> A trace-validated empirical framework can quantify when multi-agent coordination overhead is justified by quality or governance benefits, and when simpler architectures deliver comparable quality with lower cost and latency.

Best result framing:

> Across 1,800 Gemini 2.5 Flash runs, architecture condition strongly affected coordination overhead but only weakly affected quality. Single-agent baselines were frequently Pareto-competitive, while graph workflow and blackboard architectures offered modest quality advantages in some settings at substantially higher coordination cost.

## Required Cleanup Before Final Paper

1. Correct or exclude the four ambiguous compound-interest tasks.
2. Add a sensitivity analysis excluding ambiguous tasks.
3. Add semantic scoring or human review for open-ended planning/synthesis tasks.
4. Tighten production-style acceptance gates if this becomes an MVP product. The current gates validate instrumentation, not minimum task quality.
5. Report GRS as instrumentation readiness, not architecture superiority.
6. Include both raw and task-class-stratified results.

## Artifact Paths

- Full run report: `data/results/gemini_full_60x6x5_run_report.json`
- First-pass statistical analysis: `data/results/gemini_full_60x6x5_analysis_report.json`
- Compact insight artifact: `data/results/gemini_full_60x6x5_insights.json`

