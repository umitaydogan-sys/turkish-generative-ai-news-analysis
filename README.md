# Turkish Generative AI News Analysis

Reproducibility materials for **Framing Generative Artificial Intelligence in Turkish Digital News: A Natural Language Processing Study Based on BERTopic and BERTurk**.

**[Ayrıntılı Türkçe kılavuz](README.tr.md)** · [Installation and execution](docs/USAGE.md) · [Script-by-script reference](docs/SCRIPT_REFERENCE.md) · [Data dictionary](docs/DATA.md) · [Methods and expected results](docs/METHODS.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Codex use and author validation](docs/PROVENANCE.md)

Repository: https://github.com/umitaydogan-sys/turkish-generative-ai-news-analysis

## What this repository provides

The executed Python research code, a frozen snapshot of news-headline metadata, recorded results and model parameters, and detailed instructions for collecting and analysing Turkish generative-AI news published from **1 January 2023 through 31 December 2025**. The recorded collection date is **26 July 2026**. The original execution environment used **Python 3.11.9**.

OpenAI Codex developed and executed the data-collection and analysis scripts and assisted with tables, figures and manuscript preparation. **The author reviewed and validated the code, collection and analysis processes, outputs and manuscript results.** The author retains scientific responsibility. See [the full provenance statement](docs/PROVENANCE.md).

Author validation of the research workflow is distinct from assigning human frame labels. The recorded classification dataset contains **900 rule-generated weak labels and zero human-coded frame labels**. SVM, logistic regression and frozen DistilBERTurk scores evaluate agreement with those weak labels. They are not scores against a human gold standard.

## Recorded study results

| Item | Recorded value |
| --- | ---: |
| Google News RSS month-by-query requests | 144 |
| Retrieved records before filtering | 3,539 |
| Records passing language screening | 3,491 |
| Records passing relevance screening before deduplication | 2,066 |
| Duplicate exclusions | 153 |
| Included unique headlines | 1,913 |
| BERTopic topics / outlier headlines | 19 / 226 |
| Alternative clustering topics | 16 |
| Headlines clustered in both solutions | 1,664 |
| Adjusted Rand index on that shared subset | 0.9628177042 |
| Weak-label train / validation / test | 630 / 135 / 135 |

These are the recorded study outputs, not promised counts for a future online collection. Google News results and publisher access change over time. The GDELT probe returned HTTP 429 in the original run and contributed no records to the analytical dataset.

## Start here: inspect the release without installing machine-learning packages

From the repository root:

```powershell
py -3.11 tools/check_release.py
```

On Linux/macOS use `python3 tools/check_release.py`. This reads the bundled material, verifies file checksums and essential study counts, parses all Python source files, and makes no network requests. It does not rerun the models.

## Choose a workflow

| Goal | Entry point | Internet needed? |
| --- | --- | --- |
| Inspect original counts, tables and predictions | `reference/results/` | No |
| Reanalyse the fixed headline dataset | Restore `snapshot/` into a separate working copy | Model downloads may be needed on first run |
| Collect an updated dataset | Run script `01`, then the downstream pipeline | Yes |
| Investigate original metadata and exclusions | `snapshot/` | No |
| Extract article bodies for a separate accessibility check | Optional script `04b` | Yes; bodies stay local |
| Generate the original manuscript drafts | Optional scripts `13` and `14`; see limitations below | Depends on prerequisites |

## Installation and first analysis

Keep the archived reference material intact and work in a new directory:

```powershell
git clone https://github.com/umitaydogan-sys/turkish-generative-ai-news-analysis.git
cd turkish-generative-ai-news-analysis
py -3.11 tools/check_release.py
py -3.11 tools/create_workdir.py --destination ../turkish-generative-ai-news-replay
cd ../turkish-generative-ai-news-replay
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

The workspace contains the recorded headline inputs, original result CSVs and parameter JSONs. You can inspect them immediately, or regenerate descriptive results:

```powershell
.\.venv\Scripts\python.exe scripts/05_descriptive_analysis.py
```

Then follow the full [execution guide](docs/USAGE.md). It includes separate commands for snapshot replay, fresh collection, model fitting, figures and optional manuscript helpers, with prerequisites and expected files for every stage. No OpenAI API key, Codex subscription or paid LLM call is required to execute the supplied analysis scripts.

## Repository layout

```text
scripts/                 Original research scripts (see provenance)
tools/                   Release verification and separate-workspace creation
sources/                 Frame schema and literature metadata inputs
snapshot/                Fixed headline metadata, filtering/sampling outputs and query logs
reference/results/       Recorded numerical results and predictions
reference/models/        Recorded model parameter JSONs; no pretrained weights
docs/                    Detailed methods, execution, schema, limitations and provenance
requirements.txt         Direct dependency versions recorded by the project
release_manifest.json    SHA-256 and sizes for the distributed files
author_validation.json   Current author validation statement
```

Full article bodies, raw RSS XML, account credentials, the author's virtual environment, local machine-learning caches, serialized fitted models and private manuscripts are not distributed. Headline metadata and model outputs are included for traceability. See [DATA.md](docs/DATA.md) for exact scope.

## Reproducibility boundaries

Use the fixed snapshot to compare with the paper. A fresh retrieval is a new dataset. Keep package versions, seeds, input order and model choices fixed when comparing model runs. The Hugging Face model identifiers in the original scripts were not pinned to a repository revision; identical future model downloads or cross-platform floating-point results are therefore not guaranteed. Topic numbers may change between fitted solutions. Script `06b` contains topic names keyed to the original solution and must not be blindly applied to a new topic map.

Scripts `13_consistency_checks.py`, `14_build_documents.py` and `finalize_quality_control.py` preserve the historical drafting workflow. Their prose, author-status placeholders and template are not the current publication-ready manuscript. Running them does not reproduce the later editorial layout or current author-validation statement. See [PROVENANCE.md](docs/PROVENANCE.md).

## Citation and version

When using this material, cite the associated manuscript and the repository URL, and record the exact Git commit or release tag used. Publication metadata and a DOI will be added when available. Do not substitute an invented article DOI or publication year. The author has not yet assigned an open-source redistribution licence to the code; third-party news content and software retain their respective rights and licences. See [LICENSING.md](docs/LICENSING.md).
