# Troubleshooting

| Symptom | Check | Action |
| --- | --- | --- |
| `py` is not recognised | Windows Python launcher availability | Use the explicit Python 3.11 executable; on Linux/macOS use the installed Python 3.11 command |
| PowerShell refuses `Activate.ps1` | Environment activation policy | Run `.\.venv\Scripts\python.exe` directly; activation is not required |
| `ModuleNotFoundError` | Interpreter used for pip versus scripts | Use the same `.venv` executable for install and execution; run `python -m pip check` |
| A pinned package has no matching distribution | Python version, architecture, package-index availability | Start from Python 3.11 and the recorded requirements; record any changed dependency before comparing results |
| Binary wheel/build errors for NumPy/HDBSCAN | Supported wheel, compiler and environment | Inspect the first installation error; do not assume deleting the version pin preserves the study environment |
| Hugging Face download failure | Internet, proxy/SSL, cache and model identifier | Restore normal access or a compatible prepopulated cache; record the revision actually used |
| `FileNotFoundError` reading a CSV | Stage dependency and working directory | Create a replay workspace or run the required preceding stage; do not create an empty file merely to suppress the error |
| Empty or incomplete online collection | Query-log HTTP status and error columns | Inspect each request; increase `--pause` if appropriate and report missing windows; zero process exit code is not proof of full coverage |
| HTTP 429 on GDELT | Probe log | The recorded study used Google News; `--skip-gdelt-probe` skips only that optional feasibility check |
| Much smaller sample after `--limit-windows` | Collector arguments | This is a connectivity trial; use the full period for a new full collection |
| Sampling/stratification failure | Retained records per year-quarter/class | A new or reduced dataset may be too small for the historical 900-record protocol; report a changed sampling design explicitly |
| BERTopic produces different IDs/counts | Input hashes/order, package/model versions and seed | Compare the fixed snapshot and metadata; inspect groups before assigning descriptive names |
| `KeyError` in `06b` | Hard-coded topic dictionary versus current IDs | Review or replace the dictionary for the current solution; do not attach old names blindly |
| `09` cannot find predictions | Both baseline and BERTurk prediction CSVs | Run `07` and `08` or use the restored recorded results; do not mix predictions from different samples |
| `10` cannot find `.joblib` | Fitted best-model serialization | Fit the corresponding model; recorded prediction CSVs do not replace fitted model files |
| `11` lacks bilingual topic columns | `06b` or restored reviewed original results | Confirm topic identities, then produce suitable descriptors |
| Word/PDF helper fails | Windows, installed Word, pywin32, open-file locks | Statistical analysis does not require Word; use helpers only for the optional historical drafting route |
| Missing journal template | `templates/JAIDA_official_template.docx` | Obtain an authorised template separately; it is not bundled |
| `13` lacks verified reference metadata | Literature verification stage | Run that optional stage first; it requires network access and is outside core headline analysis |
| Old pending-author text reappears | Historical manuscript/QC generators | These scripts reproduce earlier drafting material; current author review is in `author_validation.json` |
| `create_workdir.py` rejects the destination | Existing/nonempty destination or repository child | Choose a new sibling directory; the tool intentionally does not overwrite existing work |
| `check_release.py` reports a hash mismatch | Local changes to archived material | Compare with a clean Git checkout; local edits should be kept as a separately described run |

## Reporting a problem

Include the repository commit, operating system, Python version, failing command, selected workflow, input snapshot or retrieval date, and the relevant error traceback. Redact credentials and personal paths if necessary. Do not attach full article-body JSONL files. Report whether a check inspected stored results or actually refitted models; these are different validations.

## Runtime and memory

No hardware-independent runtime or minimum-RAM benchmark has been established for this release. Embedding and transformer loading dominate resources. Test first on the fixed dataset, monitor your process, and do not treat a small connectivity sample as a scientific reproduction. Batch sizes are source constants in `06` and `08`; changing them should be recorded. A GPU can change the execution environment and does not itself establish numerical equivalence.
