# Reproducibility Instructions

These instructions verify the metric layer and regenerate the aggregate reports from the included raw result batch.

## Environment

Recommended:

- Python 3.11 or newer
- Windows PowerShell, macOS shell, or Linux shell

Install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Smoke Test Without API Keys

```powershell
python -m src.cli evaluate-sample
```

This uses `data/sample_runs/` and validates quality scoring, COR calculation, governance scoring, and acceptance-gate logic without calling any LLM API.

## Regenerate Aggregate Reports From Included Raw Results

```powershell
python -m src.cli summarize-runs --batch-name gemini_full_60x6x5
python -m src.cli analyze-runs --batch-name gemini_full_60x6x5
```

Expected regenerated outputs:

```text
data/results/gemini_full_60x6x5_run_report.json
data/results/gemini_full_60x6x5_analysis_report.json
```

The raw batch contains 1,800 task-condition executions. The report should show:

- `completed_runs`: 1,800
- `runtime_errors`: 0
- `gate_failures`: 0
- mean quality near `0.8789`
- mean token-weighted COR near `0.5117`

Small formatting differences may occur if dependency versions change, but the summary statistics should remain stable.

## Rerun the Benchmark With Gemini

Live reruns require a Gemini API key and will incur provider cost.

1. Copy `.env.example` to `.env`.
2. Set `GEMINI_API_KEY`.
3. Confirm `MODEL_NAME=gemini-2.5-flash`.
4. Run a small limit first:

```powershell
python -m src.cli run-plan --model-provider gemini --limit 6 --batch-name validation_gemini
python -m src.cli summarize-runs --batch-name validation_gemini
python -m src.cli analyze-runs --batch-name validation_gemini
```

Full run:

```powershell
python -m src.cli run-plan --model-provider gemini --batch-name gemini_rerun_60x6x5
python -m src.cli summarize-runs --batch-name gemini_rerun_60x6x5
python -m src.cli analyze-runs --batch-name gemini_rerun_60x6x5
```

## Regenerate the Run Plan

```powershell
python -m src.cli make-run-plan --replicates 5
```

The included run plan is already the one used for the reported study.

## Publication Artifacts

This dataset-focused package does not include manuscript PDFs, LaTeX source, or generated figure assets. It is intended to preserve the code, benchmark inputs, raw run traces, aggregate reports, and reproducibility instructions needed to verify the empirical results.
