from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from src.analysis.cost_estimator import estimate_cost_from_spans, load_spans_from_runs
from src.analysis.cor import alpha_sensitivity
from src.analysis.gate import run_acceptance_gate
from src.analysis.run_report import write_report
from src.analysis.statistical_analysis import write_analysis
from src.classification.annotation_exporter import export_annotation_sample
from src.config import load_env_file
from src.evaluation.quality_evaluator import evaluate_quality
from src.experiment.randomization import generate_run_plan, write_run_plan
from src.experiment.benchmark_generator import generate_benchmark
from src.experiment.run_plan_executor import execute_run_plan
from src.experiment.reproducibility_bundle import create_bundle_manifest
from src.governance.scorer import score_governance
from src.manifest import load_expected_output, load_manifest
from src.runner import RUNNERS, run_condition, run_task_all_conditions
from src.traces.io import load_jsonl, load_spans


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def evaluate_sample() -> None:
    manifest = load_manifest(DATA / "tasks" / "task_001.json")
    expected = load_expected_output(DATA / "expected_outputs" / "task_001.json")
    spans = load_spans(DATA / "sample_runs" / "task_001_single_agent_traces.jsonl")
    summary = load_jsonl(DATA / "sample_runs" / "task_001_single_agent_output.jsonl")[0]
    quality = evaluate_quality(
        run_id=summary["run_id"],
        architecture_condition=summary["architecture_condition"],
        manifest=manifest,
        expected=expected,
        output=summary["output"],
        spans=spans,
    )
    cors = alpha_sensitivity(spans, weight_type="tokens")
    governance = score_governance(spans)
    gate = run_acceptance_gate(spans, [quality], expected_completed_runs=1)
    result = {
        "quality": quality.model_dump(),
        "cor_alpha_sensitivity": [asdict(item) for item in cors],
        "governance": asdict(governance),
        "acceptance_gate": [asdict(item) for item in gate],
    }
    print(json.dumps(result, indent=2))


def make_run_plan(replicates: int) -> None:
    task_ids = sorted(path.stem for path in (DATA / "tasks").glob("*.json"))
    rows = generate_run_plan(task_ids, replicates=replicates)
    path = DATA / "run_plans" / f"run_plan_{replicates}_replicates.csv"
    write_run_plan(path, rows)
    print(f"Run plan written to {path}")


def export_annotations() -> None:
    spans = load_spans(DATA / "sample_runs" / "task_001_single_agent_traces.jsonl")
    path = DATA / "annotations" / "span_label_sample.csv"
    export_annotation_sample(spans, path)
    print(f"Annotation sample written to {path}")


def bundle() -> None:
    path = DATA / "results" / "reproducibility_manifest.json"
    create_bundle_manifest(ROOT, path)
    print(f"Reproducibility manifest written to {path}")


def run_task(task_id: str, condition: str | None, model_provider: str, batch_name: str = "runs") -> None:
    output_dir = DATA / "results" / batch_name
    if condition:
        results = [
            run_condition(
                task_id=task_id,
                condition=condition,
                tasks_dir=DATA / "tasks",
                expected_dir=DATA / "expected_outputs",
                output_dir=output_dir,
                model_provider=model_provider,
            )
        ]
    else:
        results = run_task_all_conditions(
            task_id=task_id,
            tasks_dir=DATA / "tasks",
            expected_dir=DATA / "expected_outputs",
            output_dir=output_dir,
            model_provider=model_provider,
        )
    print(json.dumps(results, indent=2))


def summarize_runs(batch_name: str = "runs") -> None:
    runs_dir = DATA / "results" / batch_name
    report_path = DATA / "results" / f"{batch_name}_run_report.json"
    rows = write_report(runs_dir, report_path)
    print(json.dumps({"report_path": str(report_path), "runs": rows}, indent=2))


def analyze_runs(batch_name: str = "runs") -> None:
    report_path = DATA / "results" / f"{batch_name}_run_report.json"
    output_path = DATA / "results" / f"{batch_name}_analysis_report.json"
    if not report_path.exists():
        write_report(DATA / "results" / batch_name, report_path)
    analysis = write_analysis(report_path, output_path)
    print(json.dumps({"analysis_path": str(output_path), "analysis": analysis}, indent=2))


def run_plan_command(model_provider: str, limit: int | None, batch_name: str = "runs") -> None:
    results = execute_run_plan(
        run_plan_path=DATA / "run_plans" / "run_plan_5_replicates.csv",
        tasks_dir=DATA / "tasks",
        expected_dir=DATA / "expected_outputs",
        output_dir=DATA / "results" / batch_name,
        model_provider=model_provider,
        limit=limit,
    )
    print(json.dumps(results, indent=2))


def estimate_cost(projected_runs: int, model_provider: str | None) -> None:
    spans = load_spans_from_runs(DATA / "results" / "runs", model_provider=model_provider)
    estimate = estimate_cost_from_spans(spans, projected_runs=projected_runs)
    print(json.dumps(asdict(estimate), indent=2))


def generate_benchmark_command(count: int) -> None:
    task_ids = generate_benchmark(DATA / "tasks", DATA / "expected_outputs", count=count)
    print(json.dumps({"generated_tasks": len(task_ids), "first_task": task_ids[0], "last_task": task_ids[-1]}, indent=2))


def main() -> None:
    load_env_file(ROOT / ".env")
    parser = argparse.ArgumentParser(description="Research-grade agent evaluation utilities")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("evaluate-sample")
    plan = sub.add_parser("make-run-plan")
    plan.add_argument("--replicates", type=int, default=5)
    sub.add_parser("export-annotations")
    sub.add_parser("bundle")
    run = sub.add_parser("run-task")
    run.add_argument("--task", required=True, help="Task id, for example task_001")
    run.add_argument("--condition", choices=sorted(RUNNERS), help="Architecture condition; omit to run all")
    run.add_argument(
        "--model-provider",
        choices=["offline", "gemini"],
        default="offline",
        help="Model provider for reasoning spans. Offline is deterministic and does not need API keys.",
    )
    run.add_argument("--batch-name", default="runs", help="Result batch directory under data/results")
    plan_run = sub.add_parser("run-plan")
    plan_run.add_argument("--model-provider", choices=["offline", "gemini"], default="offline")
    plan_run.add_argument("--limit", type=int, help="Run only the first N rows of the randomized plan")
    plan_run.add_argument("--batch-name", default="runs", help="Result batch directory under data/results")
    summarize = sub.add_parser("summarize-runs")
    summarize.add_argument("--batch-name", default="runs", help="Result batch directory under data/results")
    analyze = sub.add_parser("analyze-runs")
    analyze.add_argument("--batch-name", default="runs", help="Result batch directory under data/results")
    cost = sub.add_parser("estimate-cost")
    cost.add_argument("--projected-runs", type=int, default=960)
    cost.add_argument("--model-provider", choices=["offline", "google"], default="google")
    benchmark = sub.add_parser("generate-benchmark")
    benchmark.add_argument("--count", type=int, default=60)
    args = parser.parse_args()

    if args.command == "evaluate-sample":
        evaluate_sample()
    elif args.command == "make-run-plan":
        make_run_plan(args.replicates)
    elif args.command == "export-annotations":
        export_annotations()
    elif args.command == "bundle":
        bundle()
    elif args.command == "run-task":
        run_task(args.task, args.condition, args.model_provider, args.batch_name)
    elif args.command == "summarize-runs":
        summarize_runs(args.batch_name)
    elif args.command == "analyze-runs":
        analyze_runs(args.batch_name)
    elif args.command == "run-plan":
        run_plan_command(args.model_provider, args.limit, args.batch_name)
    elif args.command == "estimate-cost":
        estimate_cost(args.projected_runs, args.model_provider)
    elif args.command == "generate-benchmark":
        generate_benchmark_command(args.count)


if __name__ == "__main__":
    main()
