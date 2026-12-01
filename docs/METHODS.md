# Methods, model settings and expected recorded results

## Retrieval, cleaning and sampling

The four query families are ChatGPT; Turkish/English generative-AI expressions; Gemini/Copilot with AI context; and Turkish/English large-language-model/LLM expressions. `scripts/config.py` is the executable source of these query expressions. The date range spans 36 months. The recorded Google News request count is 144, plus a separate GDELT feasibility probe.

Cleaning HTML-decodes titles, normalises Unicode NFC and whitespace, removes invisible direction characters, strips source suffixes and tracking query parameters, and applies date/language/relevance/length criteria. Language screening combines Turkish orthographic/function-word signals and a seeded language detector. Brand and organisation names are retained.

Deduplication first uses canonical titles, then character 3–5-gram TF-IDF nearest neighbours. Titles within a cosine distance of 0.055 and a fourteen-day publication interval are joined using union-find; one record per component is retained. Read the implementation for exact ordering. The exclusion CSV retains reasons and removed-to-retained links.

The recorded counts are 3,539 initial rows, 3,491 after language screening, 2,066 relevant rows before deduplication and 1,913 included headlines after excluding 153 duplicates. Repeated raw `record_id` values are possible before deduplication because a headline can be returned by multiple query families; `record_id` is not a unique raw-row key. The original log records 3,325 unique IDs among 3,539 raw rows.

The 900-headline weak-label sample is stratified by year-quarter with seed 20260726 and split into 630 training, 135 validation and 135 test rows. The human-coding form contains 180 rows; the recorded human-label count is zero. Review of code and study outputs by the author does not turn these weak labels into human annotations.

## BERTopic

| Setting | Original value |
| --- | --- |
| Sentence encoder | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| Embedding size | 384 |
| Normalised embeddings / encode batch size | yes / 64 |
| UMAP neighbours / output components | 15 / 5 |
| UMAP min_dist / metric / seed | 0.0 / cosine / 20260726 |
| HDBSCAN minimum cluster size | `max(18, round(N * 0.01))`; 19 for N=1,913 |
| Alternative minimum cluster size | principal value + 10; 29 in the study |
| HDBSCAN min_samples / metric / selection | 5 / euclidean / eom |
| CountVectorizer ngrams / min_df / max_df | (1,2) / 3 / 0.90 |
| Probability calculation | disabled |

The original principal solution has 19 clusters and 226 outliers (11.8139%). The alternative has 16 clusters and an outlier fraction of 0.1296393. The ARI is 0.9628177042 for the 1,664 headlines assigned to clusters in both solutions. Headlines that are outliers in either run are excluded from that calculation; ARI is not a score over all 1,913 headlines and does not validate the social meaning of labels.

The largest topics contain 343, 216 and 198 headlines (17.9%, 11.3% and 10.4% after rounding). Percentages in the topic table use all 1,913 included headlines as denominator, including outliers. Topic -1 is the outlier group; it is not a twentieth substantive topic. IDs and keywords must be reviewed when refitting on new inputs. The fixed label dictionary in `06b` was written for the original solution.

## Baselines and frozen BERTurk probe

`07_train_baselines.py` fits a majority predictor, TF-IDF logistic regression and TF-IDF linear SVM. The two learned lexical models use word unigrams/bigrams, min_df=2, max_df=0.95, sublinear term frequency and at most 30,000 features; their classifiers use balanced class weights. Learned TF-IDF transformations and classifier fitting use the training partition.

`08_train_berturk.py` loads `dbmdz/distilbert-base-turkish-cased`, uses max_length=128, attention-mask-aware mean pooling and L2 normalisation, with embedding batch_size=32. The transformer encoder is frozen and run without gradients; only a balanced logistic regression probe is fitted on training rows. This is not end-to-end transformer fine-tuning. The tokenizer/model revision is not pinned in the original source.

`09_evaluate_models.py` evaluates the test predictions, uses macro-F1 to select the diagnostic best model, and computes percentile intervals from 1,000 seeded ordinary bootstrap resamples. These are not stratified bootstrap samples. It writes per-class metrics, a confusion matrix and joined error rows.

| Diagnostic model | Accuracy | Macro-F1 |
| --- | ---: | ---: |
| TF-IDF + linear SVM | 0.519 | 0.390 |
| TF-IDF + logistic regression | 0.430 | 0.293 |
| Frozen DistilBERTurk + logistic probe | 0.244 | 0.196 |
| Majority class | 0.526 | 0.069 |

The SVM macro-F1 bootstrap interval is approximately 0.254–0.482, with 65 test errors. These values measure prediction of rule-generated targets. They do not establish frame-recognition validity against human coding, and they are not estimates for the complete Turkish media population.

## Descriptive tests and explanations

The year/frame chi-square output is retained for diagnosis only: minimum expected cell=1.6178, p≈0.0288 and corrected Cramer's V≈0.085. `inferential_interpretation_permitted` is false. Both weak labels and inadequate expected-cell support constrain interpretation.

`10_explainability.py` uses linear coefficient weights for lexical models. If the best model is the dense probe, it reports embedding-dimension weights, not word attribution. The installed `shap` dependency does not mean that the study ran SHAP. Coefficients are model diagnostics; they do not establish causal importance or human-like reasoning.

## Reproduction rather than new claims

The source script hashes and fixed input/output hashes are in `release_manifest.json`. Author review is recorded in `author_validation.json`. Stored model output flags such as `human_reviewed_name=False` and `human confirmation pending` preserve the original intermediate execution record; the subsequent author-validation statement documents review of the research and its outputs. No human gold-label dataset is asserted or added by that statement.
