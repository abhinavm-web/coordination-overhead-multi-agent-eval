# Coordination Overhead and Governance Readiness in Multi-Agent LLM Systems

This repository is a clean public dataset and code package for an empirical evaluation of distributed LLM multi-agent architectures. It contains runnable evaluation code, benchmark task manifests, expected outputs, a randomized execution plan, the raw Gemini result batch, aggregate result files, and documentation for reproducibility.

The study compares six architecture conditions across 60 tasks and five replicates per task-condition pair, for 1,800 Gemini 2.5 Flash runs:

- `single_agent`
- `orchestrator_worker`
- `graph_workflow`
- `blackboard_workspace`
- `debate_critic`
- `bounded_peer_to_peer`

## Core Finding

Architecture condition strongly affected coordination overhead, token use, and latency, but explained only a small share of quality variance. The single-agent baseline remained highly competitive after excluding four benchmark tasks with rate-label ambiguity, while maintaining zero measured Coordination Overhead Ratio (COR), the lowest latency, and the lowest token use.

## Key Results

| Metric | Value |
|---|---:|
| Completed Gemini runs | 1,800 |
| Tasks | 60 |
| Architectures | 6 |
| Replicates per task-condition | 5 |
| Runtime errors | 0 |
| Acceptance gate failures | 0 |
| Mean quality | 0.8789 |
| Mean token-weighted COR | 0.5117 |
| Mean latency/run | 18.20 seconds |
| Mean tokens/run | 3,648.2 |
| Observed Gemini cost | $15.3291 |

## Repository Layout

```text
.
|-- data/
|   |-- annotations/             # Span-label sample for annotation workflow
|   |-- expected_outputs/         # Ground-truth expected values and evidence requirements
|   |-- results/
|   |   |-- gemini_full_60x6x5/   # Raw per-run outputs, traces, and scores
|   |   |-- *_run_report.json     # Aggregate run report
|   |   |-- *_analysis_report.json
|   |   |-- *_insights.json
|   |   |-- *_architecture_summary.csv
|   |   `-- *_taskclass_quality.csv
|   |-- run_plans/                # Randomized 60 x 6 x 5 execution plan
|   |-- sample_runs/              # Offline sample used to validate the metric layer
|   `-- tasks/                    # Benchmark task manifests
|-- docs/
|   `-- Results_Insights.md       # Human-readable interpretation of the completed run
|-- src/                          # Evaluation, runner, trace, scoring, and analysis code
|-- .env.example                  # Empty environment template; no secrets included
|-- requirements.txt
|-- DATASET_SUBMISSION_DESCRIPTION.md
|-- DATA_DICTIONARY.md
|-- REPRODUCIBILITY.md
|-- RELEASE_NOTES.md
`-- CITATION.cff
```

## Quick Verification

From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.cli evaluate-sample
python -m src.cli summarize-runs --batch-name gemini_full_60x6x5
python -m src.cli analyze-runs --batch-name gemini_full_60x6x5
```

The last two commands regenerate the aggregate run report and analysis report from the raw `data/results/gemini_full_60x6x5/` batch.

## Important Limitations

This is a controlled synthetic benchmark, not a production workload benchmark. Four compound-interest tasks contain rate-label ambiguity and should be corrected or excluded in sensitivity analysis. Open-ended planning and synthesis tasks are sensitive to exact-string scoring. Governance Readiness Score (GRS) should be interpreted as instrumentation readiness in this run, not as proof that one architecture is inherently more governable.

## License

This repository is released under the MIT License. See `LICENSE`.
