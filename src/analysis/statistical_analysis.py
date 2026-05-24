from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf


def load_report(path: Path) -> pd.DataFrame:
    return pd.DataFrame(json.loads(path.read_text(encoding="utf-8")))


def descriptive_by_architecture(df: pd.DataFrame) -> dict:
    metric_cols = [
        "quality_score",
        "cor_token_weighted",
        "cor_latency_weighted",
        "grs",
        "governance_behavior_score",
    ]
    available = [col for col in metric_cols if col in df.columns]
    grouped = df.groupby("architecture_condition")[available].agg(["count", "mean", "std", "min", "max"])
    return json.loads(grouped.round(4).to_json())


def pareto_candidates(df: pd.DataFrame) -> list[dict]:
    metrics = df.groupby("architecture_condition").agg(
        quality_score=("quality_score", "mean"),
        cor_token_weighted=("cor_token_weighted", "mean"),
        grs=("grs", "mean"),
    ).reset_index()
    candidates: list[dict] = []
    for _, row in metrics.iterrows():
        dominated = False
        for _, other in metrics.iterrows():
            if row["architecture_condition"] == other["architecture_condition"]:
                continue
            better_or_equal = (
                other["quality_score"] >= row["quality_score"]
                and other["grs"] >= row["grs"]
                and other["cor_token_weighted"] <= row["cor_token_weighted"]
            )
            strictly_better = (
                other["quality_score"] > row["quality_score"]
                or other["grs"] > row["grs"]
                or other["cor_token_weighted"] < row["cor_token_weighted"]
            )
            if better_or_equal and strictly_better:
                dominated = True
                break
        if not dominated:
            candidates.append(row.round(4).to_dict())
    return candidates


def fit_ols_when_possible(df: pd.DataFrame, outcome: str) -> dict:
    if outcome not in df.columns or df["architecture_condition"].nunique() < 2 or len(df) < 12:
        return {"outcome": outcome, "status": "skipped", "reason": "insufficient data"}
    if df[outcome].nunique(dropna=True) < 2:
        return {"outcome": outcome, "status": "skipped", "reason": "outcome has no variance"}
    model = smf.ols(f"{outcome} ~ C(architecture_condition)", data=df).fit(cov_type="HC3")
    return {
        "outcome": outcome,
        "status": "fit",
        "n": int(model.nobs),
        "r_squared": round(float(model.rsquared), 4),
        "parameters": {key: round(float(value), 6) for key, value in model.params.items()},
        "p_values": {key: round(float(value), 6) for key, value in model.pvalues.items()},
    }


def write_analysis(report_path: Path, output_path: Path) -> dict:
    df = load_report(report_path)
    analysis = {
        "n_runs": int(len(df)),
        "n_architectures": int(df["architecture_condition"].nunique()) if "architecture_condition" in df else 0,
        "descriptive_by_architecture": descriptive_by_architecture(df) if not df.empty else {},
        "pareto_candidates": pareto_candidates(df) if not df.empty else [],
        "models": [
            fit_ols_when_possible(df, "quality_score"),
            fit_ols_when_possible(df, "cor_token_weighted"),
            fit_ols_when_possible(df, "grs"),
        ],
        "note": "OLS is a convenience first pass. For final manuscript analysis use mixed-effects models with task-level random effects once full repeated-task data are available.",
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    return analysis
