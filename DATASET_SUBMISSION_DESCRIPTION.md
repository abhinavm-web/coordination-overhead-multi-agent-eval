# Dataset Submission Description

## Short Title

Coordination Overhead and Governance Readiness in Distributed LLM Multi-Agent Architectures

## Short Description

This dataset and code package supports a controlled empirical evaluation of distributed large language model (LLM) multi-agent architectures. It includes benchmark task manifests, expected outputs, a randomized execution plan, raw per-run Gemini 2.5 Flash traces and outputs, aggregate result reports, and Python code for reproducing quality, coordination overhead, governance readiness, latency, token, and statistical summaries.

## Abstract for Dataset Repository

This release provides the reproducibility dataset and evaluation code for an empirical study of coordination overhead and governance readiness in distributed LLM multi-agent systems. The study evaluates six architecture conditions: single-agent baseline, orchestrator-worker, graph workflow, blackboard/shared workspace, debate/critic, and bounded peer-to-peer. Each condition is executed across 60 controlled benchmark tasks with five replicates per task-condition pair, producing 1,800 Gemini 2.5 Flash runs.

The package includes task manifests, expected outputs, a randomized execution plan, raw run-level outputs and traces, aggregate JSON and CSV reports, and code for regenerating the reported metrics. The main measured outcomes are task quality, token-weighted Coordination Overhead Ratio (COR), latency-weighted COR, Governance Readiness Score (GRS), token use, latency, model/tool call counts, and acceptance-gate outcomes.

The empirical results show that architecture condition strongly affects coordination overhead, token use, and latency, while architecture explains only a small share of quality variance on the controlled task suite. The single-agent baseline remains highly competitive after excluding four benchmark tasks with rate-label ambiguity, while maintaining zero measured coordination overhead and the lowest latency and token use. These findings support a task-dependent architecture-selection thesis: multi-agent collaboration should be adopted when measurable quality, validation, reliability, or governance benefits justify the added coordination cost.

## Included Materials

- Python source code for architecture execution, trace emission, metric computation, quality scoring, governance scoring, acceptance gates, and analysis.
- 60 controlled task manifests.
- 60 expected-output files.
- Randomized 5-replicate execution plan.
- Raw Gemini 2.5 Flash result batch for 1,800 runs.
- Aggregate JSON and CSV result reports.
- Human-readable results interpretation.
- Data dictionary, reproducibility instructions, citation metadata, and release notes.

## Removed From This Dataset Package

The current dataset package intentionally excludes publication manuscript files and generated figure assets. Specifically, the manuscript PDF, manuscript LaTeX source, figure-generation/PDF-build script, and separate license notice are not present in the current folder. The dataset remains sufficient to reproduce the aggregate empirical results from the included raw run batch.

## Methods Summary

The experiment uses a repeated-measures design. Each benchmark task is executed under each architecture condition with five replicates. All live model runs use Gemini 2.5 Flash with temperature set to 0.0. Each run emits structured traces containing model spans, tool spans, policy/governance spans, timing metadata, token counts, architecture condition, task identity, and output summaries.

Quality is scored from the final structured output using schema validity, answer correctness, completeness, tool-use validity, and evidence support. COR measures the share of trace activity attributable to coordination. GRS measures identity attribution, authorization clarity, traceability, data-boundary control, human oversight, policy enforcement, failure attribution, and audit usability.

## Reproducibility

The included raw result batch can regenerate the 1,800-row aggregate run report:

```powershell
python -m src.cli summarize-runs --batch-name gemini_full_60x6x5
python -m src.cli analyze-runs --batch-name gemini_full_60x6x5
```

An offline sample can validate the metric layer without API keys:

```powershell
python -m src.cli evaluate-sample
```

## Key Variables

- `task_id`: benchmark task identifier.
- `task_class`: task family.
- `architecture_condition`: evaluated architecture pattern.
- `quality_score`: weighted task-quality score.
- `cor_token_weighted`: token-weighted Coordination Overhead Ratio.
- `cor_latency_weighted`: latency-weighted Coordination Overhead Ratio.
- `grs`: Governance Readiness Score.
- `total_tokens`: total model tokens used by a run.
- `total_latency_seconds`: measured run latency.
- `llm_call_count`: number of model calls.
- `tool_call_count`: number of tool calls.
- `handoff_count`: number of architecture handoff events.

## Known Limitations

- The benchmark is synthetic and controlled, not a production workload dataset.
- Four compound-interest tasks contain rate-label ambiguity: `task_016`, `task_023`, `task_051`, and `task_058`.
- Open-ended planning and evidence-synthesis tasks are sensitive to exact-string scoring.
- GRS is best interpreted as validation of the shared instrumentation contract in this release, not as proof of architecture-specific governance superiority.
- Future reruns may differ because commercial LLM behavior can drift over time.

## Suggested Keywords

LLM agents; multi-agent systems; coordination overhead; Governance Readiness Score; AI observability; empirical evaluation; agent architecture; Gemini; trace instrumentation; reproducibility.

## License

MIT License.

## Suggested Use

This dataset is suitable for validating the reported empirical results, inspecting raw traces, extending the benchmark, comparing alternate metrics, or rerunning the architecture evaluation with other LLM providers or task suites.
