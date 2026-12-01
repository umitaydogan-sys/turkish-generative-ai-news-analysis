# Script-by-script reference

All paths below are relative to a replay workspace. The research scripts are copied byte-for-byte from the recorded project; the two tools are release utilities. A file name in this inventory may be an input or output; consult the dependency table in USAGE.md for stage direction. Configuration constants are in scripts/config.py.

## 01_download_data.py

Monthly Google News RSS retrieval, optional GDELT probe and request logging. Continues after per-request errors; inspect query logs.

```bash
python scripts/01_download_data.py --help
```

Supported arguments:

- `parser.add_argument('--pause', type=float, default=0.35)`
- `parser.add_argument('--limit-windows', type=int)`
- `parser.add_argument('--skip-gdelt-probe', action='store_true')`

Referenced filenames:

- `news_records_discovered.csv`
- `search_queries.csv`
- `collection_manifest.json`

## 02_clean_data.py

Normalise titles and URLs; date/language/relevance/length screening.

```bash
python scripts/02_clean_data.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `news_records_discovered.csv`
- `news_corpus_clean_pre_dedup.csv`
- `cleaning_stage_counts.csv`

## 03_deduplicate.py

Canonical-title and near-title deduplication, union-find components and exclusion audit.

```bash
python scripts/03_deduplicate.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `news_corpus_clean_pre_dedup.csv`
- `news_corpus_clean.csv`
- `exclusion_log.csv`
- `corpus_flow_counts.csv`

## 04_sample_and_code.py

Year-quarter sampling, deterministic weak labels and fixed train/validation/test partitions; empty human coding form.

```bash
python scripts/04_sample_and_code.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `news_corpus_clean.csv`
- `frame_coded_dataset.csv`
- `provisional_frame_sample.csv`
- `human_coding_form.csv`
- `provisional_frame_distribution.csv`

## 04b_resolve_articles.py

Optional accessibility sampling and local-only article-body extraction; modifies clean metadata CSVs.

```bash
python scripts/04b_resolve_articles.py --help
```

Supported arguments:

- `parser.add_argument('--target', type=int, default=360)`
- `parser.add_argument('--workers', type=int, default=6)`
- `parser.add_argument('--pause', type=float, default=0.1)`

Referenced filenames:

- `provisional_frame_sample.csv`
- `fulltext_local_research_only.jsonl`
- `news_corpus_clean.csv`
- `frame_coded_dataset.csv`
- `article_resolution_metadata.csv`

## 05_descriptive_analysis.py

Year/month/source counts, weak-label distributions and non-inferential diagnostic tests.

```bash
python scripts/05_descriptive_analysis.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `descriptive_by_year.csv`
- `descriptive_by_source.csv`
- `descriptive_by_month.csv`
- `frame_distributions.csv`
- `statistical_tests.csv`
- `descriptive_statistics.csv`
- `news_corpus_clean.csv`
- `frame_coded_dataset.csv`

## 06_topic_modeling.py

Multilingual embeddings, principal/alternative BERTopic clustering and shared-non-outlier ARI.

```bash
python scripts/06_topic_modeling.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `topic_embeddings.npy`
- `topic_document_assignments.csv`
- `topic_model_results.csv`
- `topic_stability.csv`
- `bertopic_parameters.json`
- `news_corpus_clean.csv`

## 06b_review_topic_labels.py

Original-solution-specific bilingual label dictionary and display keywords; inspect topic IDs before use.

```bash
python scripts/06b_review_topic_labels.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `topic_model_results.csv`
- `topic_document_assignments.csv`

## 07_train_baselines.py

Majority, TF-IDF logistic and SVM baselines fitted on training data.

```bash
python scripts/07_train_baselines.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `baseline_performance.csv`
- `baseline_predictions.csv`
- `baseline_parameters.json`
- `frame_coded_dataset.csv`
- `.joblib`

## 08_train_berturk.py

Frozen DistilBERTurk embeddings and logistic probe; no transformer fine-tuning.

```bash
python scripts/08_train_berturk.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `berturk_frozen_embeddings.npz`
- `berturk_frozen_logistic_probe.joblib`
- `berturk_label_encoder.joblib`
- `berturk_performance.csv`
- `berturk_predictions.csv`
- `berturk_parameters.json`
- `frame_coded_dataset.csv`

## 09_evaluate_models.py

Test metrics, ordinary bootstrap intervals, best-model confusion and error rows.

```bash
python scripts/09_evaluate_models.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `model_performance.csv`
- `class_level_metrics_all_models.csv`
- `class_level_metrics.csv`
- `confusion_matrix.csv`
- `error_analysis.csv`
- `baseline_predictions.csv`
- `berturk_predictions.csv`
- `frame_coded_dataset.csv`

## 10_explainability.py

Linear coefficient or dense-dimension weights; no SHAP/LIME execution in this script.

```bash
python scripts/10_explainability.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `model_performance.csv`
- `explainability_features.csv`
- `berturk_frozen_logistic_probe.joblib`
- `.joblib`
- `berturk_label_encoder.joblib`

## 11_generate_tables.py

CSV/Markdown tables, observed data dictionary and flattened model settings.

```bash
python scripts/11_generate_tables.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `bertopic_parameters.json`
- `baseline_parameters.json`
- `berturk_parameters.json`
- `news_corpus_clean.csv`
- `frame_coded_dataset.csv`
- `frame_schema.csv`
- `topic_model_results.csv`
- `model_performance.csv`
- `class_level_metrics.csv`
- `topic_document_assignments.csv`
- `data_dictionary.csv`
- `model_parameters.csv`
- `.csv`

## 12_generate_figures.py

Bilingual workflow, monthly counts, topic bars, provisional frames, confusion and feature plots.

```bash
python scripts/12_generate_figures.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `descriptive_by_month.csv`
- `topic_model_results.csv`
- `frame_distributions.csv`
- `confusion_matrix.csv`
- `explainability_features.csv`
- `.png`

## 13_consistency_checks.py

Historical analytical facts/QC reports and drafting disclosures; not current author-review metadata.

```bash
python scripts/13_consistency_checks.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `article_resolution_metadata.csv`
- `topic_model_results.csv`
- `model_performance.csv`
- `08_kaynak_dogrulama.csv`
- `10_alinti_dogrulama.csv`
- `12_tr_en_sayisal_tutarlilik.csv`
- `analysis_facts.json`
- `news_corpus_clean.csv`
- `frame_coded_dataset.csv`
- `search_queries.csv`
- `topic_stability.csv`
- `statistical_tests.csv`

## 14_build_documents.py

Historical DOCX/Markdown drafts; separately supplied journal template and verified reference metadata required.

```bash
python scripts/14_build_documents.py --help
```

Supported arguments:

- `parser.add_argument('--staging', action='store_true', help='Write documents below tmp/staging instead of final article folders.')`

Referenced filenames:

- `JAIDA_official_template.docx`
- `JAIDA_submission_anonymized.docx`
- `JAIDA_submission_with_authors.docx`
- `makale_turkce.docx`
- `figure_1_workflow_en.png`
- `figure_2_monthly_distribution_en.png`
- `figure_3_topic_distribution_en.png`
- `figure_5_confusion_matrix_en.png`
- `figure_1_workflow_tr.png`
- `figure_2_monthly_distribution_tr.png`
- `figure_3_topic_distribution_tr.png`
- `figure_5_confusion_matrix_tr.png`
- `analysis_facts.json`
- `08_kaynak_dogrulama.csv`
- `table_1_corpus_construction.csv`
- `model_performance.csv`
- `topic_model_results.csv`

## build_coding_manuals.py

Bilingual PDF coding manuals from sources/frame_schema.csv; inspect configured fonts.

```bash
python scripts/build_coding_manuals.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `.pdf`
- `frame_schema.csv`

## config.py

Root-relative directory creation, period, seed, queries and frame definitions. Importing it creates output directories.

```bash
python scripts/config.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

## finalize_quality_control.py

Historical draft copying and page/reference checks; not a general release validator.

```bash
python scripts/finalize_quality_control.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `JAIDA_submission_anonymized.docx`
- `JAIDA_submission_with_authors.docx`
- `makale_turkce.docx`
- `12_tr_en_sayisal_tutarlilik.csv`
- `JAIDA_submission_anonymized.pdf`
- `JAIDA_submission_with_authors.pdf`
- `makale_turkce.pdf`
- `visual_page_inspection.csv`
- `JAIDA_official_template.docx`
- `page-*.png`

## render_docx_word.py

Optional Windows/Microsoft Word COM exporter requiring pywin32.

```bash
python scripts/render_docx_word.py --help
```

Supported arguments:

- `parser.add_argument('input_docx')`
- `parser.add_argument('output_pdf')`

## render_pdf_pages.py

PDF pages to PNG via PyMuPDF and Pillow.

```bash
python scripts/render_pdf_pages.py --help
```

Supported arguments:

- `parser.add_argument('input_pdf')`
- `parser.add_argument('output_dir')`
- `parser.add_argument('--scale', type=float, default=2.0)`

Referenced filenames:

- `.png`

## verify_literature.py

DOI/Crossref/DataCite metadata checking; network access required.

```bash
python scripts/verify_literature.py
```

No command-line options are defined. Modify the documented configuration/source constants in a new run if needed.

Referenced filenames:

- `08_kaynak_dogrulama.csv`
- `09_doi_dogrulama.csv`
- `literature_verification_manifest.json`
- `literature_doi_candidates.csv`
