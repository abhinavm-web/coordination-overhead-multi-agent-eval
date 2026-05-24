# Release Notes

Release date: 2026-05-24

## Included

- Runnable Python source code for task execution, trace emission, quality scoring, COR calculation, governance scoring, acceptance gates, run-plan execution, and result analysis.
- 60 benchmark task manifests.
- 60 expected-output files.
- Randomized 5-replicate run plan.
- Raw Gemini result batch for `gemini_full_60x6x5`.
- Aggregate JSON and CSV reports.
- Documentation for audience review and reproducibility.
- MIT license.

## Excluded

- `.env` and all API keys.
- Local tool binaries and compiler caches.
- Python bytecode caches.
- Smoke-test and preflight result batches that were not part of the reported empirical run.
- Intermediate paper build folders.
- Publication manuscript files and generated figure assets.
- Separate license notice file; this package now uses the top-level MIT `LICENSE` file.

## Known Study Limitations

- The task suite is synthetic and controlled.
- Four compound-interest tasks contain rate-label ambiguity:
  - `task_016`
  - `task_023`
  - `task_051`
  - `task_058`
- Planning-heavy and evidence-synthesis tasks are sensitive to exact-string scoring.
- GRS was 1.0 across all architectures because the shared instrumentation contract worked consistently; it should be interpreted as harness readiness, not architecture-specific superiority.
- Model drift may affect any future Gemini rerun.

## Recommended Public Framing

Use this package to support the claim that coordination overhead in LLM multi-agent systems is measurable, architecture-dependent, and often large relative to small quality differences on controlled tasks. Do not claim that the study proves one architecture is universally superior.
