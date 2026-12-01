# Data inventory and interpretation

## What is distributed

The snapshot contains news headlines, publication dates, named sources/domains, URLs, query membership, retrieval timestamps, screening decisions, duplicate links, derived clean headline text, weak labels and fixed split assignments. Article-body text is not distributed. `raw_text` is retained as a schema column and is empty in the supplied CSVs. A `raw_text_available` flag or a body hash records historical local availability; it does not mean that a body is included here.

No complete raw RSS XML, local article-body JSONL, private Word/PDF manuscript, account token, model cache, virtual environment or fitted model serialization is bundled. The numerical `reference/results/` CSVs include predictions, error-headline rows and topic memberships to support checking reported results. News metadata remains attributed to the named publishers; it is not relicensed as author-written prose.

## Snapshot files

| Path below `snapshot/` | Meaning |
| --- | --- |
| `data_raw/news_records_discovered.csv` | Original 3,539 retrieved metadata rows, including repeated returns across queries |
| `data_clean/news_corpus_clean_pre_dedup.csv` | All rows with cleaning/screening annotations before duplicate exclusion |
| `data_clean/news_corpus_clean.csv` | All rows with inclusion and duplicate decisions; filter `inclusion_status == included` to obtain 1,913 |
| `data_clean/frame_coded_dataset.csv` | 900 sampled records with rule labels and fixed partitions |
| `data_clean/article_resolution_metadata.csv` | 360 URL-accessibility attempts; body hashes/counts and status, no body text |
| `data_clean/data_dictionary.csv` | Detailed observed field/type/description/shareability inventory |
| `data_sample/provisional_frame_sample.csv` | Weak-label sample before partitioned export |
| `data_sample/human_coding_form.csv` | 180-row form with unfilled human annotation fields |
| `supplementary/search_queries.csv` | Query expressions, periods, request URLs, HTTP status and timestamps |
| `supplementary/exclusion_log.csv` | Screening/duplicate exclusion audit trail |
| `supplementary/model_parameters.csv` | Flattened recorded model settings |

## Principal fields

| Field | Interpretation |
| --- | --- |
| `record_id` | Stable truncated hash derived from title/date/source; repeated raw returns can share an ID |
| `title`, `title_raw` | Collected headline and retained original text where present |
| `cleaned_text` | Normalised headline used by the models; not an article body |
| `publication_date` | Headline publication date, used for range and grouping |
| `source_name`, `source_domain` | Source metadata from the feed; not an independently measured editorial stance |
| `url`, `google_news_url`, `original_url`, `final_url` | Feed redirects and resolved URLs where recorded |
| `query_term` | Query-family membership such as `chatgpt`, `generative_ai`, `brands` or `llm` |
| `retrieval_timestamp_utc` | Time at which the feed record was retrieved |
| `date_pass`, `language_pass`, `relevance_pass` | Individual screening decisions; parse booleans explicitly |
| `inclusion_status`, `exclusion_reason` | Whether a row is included and why a row was excluded |
| `frame_label`, `frame_label_tr` | Rule-generated frame target and translated description |
| `human_validated` | Historical per-record human-frame-label flag, distinct from author review of the study |
| `split` | Train/validation/test assignment; use these fixed partitions for recorded comparisons |
| `topic_id` | BERTopic assignment in the associated result; -1 is an outlier |
| `fulltext_sha256`, `fulltext_word_count` | Historical extraction metadata; the hashed article body is not bundled |

Read CSVs as UTF-8 with BOM support (`utf-8-sig`). Identifier and URL columns should be treated as strings. Empty cells and boolean strings must not be confused: `bool('False')` in Python is true, so use an explicit case-insensitive comparison when interpreting serialized booleans.

## Dataset boundaries

Google News indexing, chosen terms, publisher availability and title-level deduplication determine the observed dataset. The snapshot is not a probability sample or a census of Turkish journalism. Later retrievals can change even if date filters remain identical. Do not interpret increased retrieval counts in 2025 as a directly measured national production trend. Source-domain metadata and local availability of an article body do not change the headline as the common analysis unit.

Files and field names containing `corpus`, `discovered` or `discovery_source` are historical technical identifiers, retained for executable compatibility and auditability. They do not change the stated sampling boundary.
