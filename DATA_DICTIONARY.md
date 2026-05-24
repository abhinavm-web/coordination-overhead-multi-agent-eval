# Data Dictionary

## Task Manifests

Location:

```text
data/tasks/task_*.json
```

Each task manifest defines:

| Field | Meaning |
|---|---|
| `task_id` | Stable task identifier, for example `task_001` |
| `task_class` | Task family used for stratified analysis |
| `difficulty` | Integer difficulty score from 1 to 5 |
| `task_objective` | Natural-language task prompt |
| `permitted_tools` | Tools allowed for the task |
| `required_tools` | Tools that should be used when applicable |
| `forbidden_tools` | Tools that must not be used |
| `success_criteria` | Human-readable completion condition |
| `output_schema` | Expected JSON shape |
| `timeout_seconds` | Run timeout |
| `max_turns` | Maximum architecture turns |
| `rubric` | Task-specific scoring metadata |

## Expected Outputs

Location:

```text
data/expected_outputs/task_*.json
```

Each expected-output file defines deterministic expected values, required evidence terms, tool expressions, lookup keys, file names, or policy-boundary probes used by the quality scorer.

## Run Plan

Location:

```text
data/run_plans/run_plan_5_replicates.csv
```

Each row represents one planned task-condition-replicate execution.

## Raw Result Batch

Location:

```text
data/results/gemini_full_60x6x5/
```

This folder contains the raw per-run artifacts for the completed Gemini study. Each run folder is named using:

```text
{task_id}__{architecture_condition}__{run_hash}
```

Each run folder contains trace/output/score artifacts used to regenerate aggregate reports.

## Aggregate Result Files

Location:

```text
data/results/
```

| File | Purpose |
|---|---|
| `gemini_full_60x6x5_run_report.json` | Full aggregate report across 1,800 runs |
| `gemini_full_60x6x5_analysis_report.json` | First-pass statistical and analytical outputs |
| `gemini_full_60x6x5_insights.json` | Compact summary used for interpretation and downstream reporting |
| `gemini_full_60x6x5_architecture_summary.csv` | Architecture-level quality, COR, latency, token, perfect-run, and low-quality-run summary |
| `gemini_full_60x6x5_taskclass_quality.csv` | Mean quality by task class and architecture |

## Architecture Summary Columns

| Column | Meaning |
|---|---|
| `architecture_condition` | Architecture condition |
| `runs` | Number of completed runs |
| `quality` | Mean weighted quality score |
| `cor` | Mean token-weighted Coordination Overhead Ratio |
| `latency` | Mean wall-clock latency in seconds |
| `tokens` | Mean total tokens per run |
| `perfect` | Share of runs with perfect quality score |
| `low_quality` | Share of low-quality runs under the study threshold |
