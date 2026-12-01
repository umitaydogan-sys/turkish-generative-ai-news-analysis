# Release validation

This document records checks for the repository release separately from the author's validation of the research. `author_validation.json` records the latter.

## Scope of this release check

- Research Python sources match the original local project byte-for-byte.
- Curated snapshot and result CSVs match their original files byte-for-byte.
- Every published Python source is parsed without running network retrieval or model fitting.
- Distributed file SHA-256 values and sizes are recorded in `release_manifest.json`.
- `tools/check_release.py` checks snapshot counts, fixed split sizes, topic/outlier counts, ARI subset and absence of article-body text.
- The replay-workspace utility is exercised in a separate temporary directory.
- Offline preprocessing/descriptive/baseline/evaluation and output checks, if executed, are recorded below with their actual outcome.

These checks do not assert a fresh full package installation, a new Google News collection, cross-platform equivalence, or a new full BERTopic/transformer fit. The original run's results remain the archived reference.

## Executed checks

Detailed results are recorded in `release_validation.json` at the repository root after the checks complete.
