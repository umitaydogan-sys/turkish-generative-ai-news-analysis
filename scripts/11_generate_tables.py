from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from config import DIRS


MODEL_NAMES = {
    "majority_class": "Majority class",
    "tfidf_logistic_regression": "TF-IDF + logistic regression",
    "tfidf_linear_svm": "TF-IDF + linear SVM",
    "BERTurk_frozen_encoder_logistic_probe": (
        "Frozen DistilBERTurk + logistic probe"
    ),
}


def truthy(series: pd.Series) -> pd.Series:
    return series.astype(str).str.casefold().eq("true")


def write_table(frame: pd.DataFrame, stem: str) -> None:
    frame.to_csv(DIRS["tables"] / f"{stem}.csv", index=False, encoding="utf-8-sig")
    try:
        markdown = frame.to_markdown(index=False)
    except ImportError:
        markdown = frame.to_csv(index=False)
    (DIRS["tables"] / f"{stem}.md").write_text(
        f"# {stem}\n\n{markdown}\n", encoding="utf-8"
    )


def build_flow(corpus: pd.DataFrame) -> pd.DataFrame:
    date = truthy(corpus["date_pass"])
    language = truthy(corpus["language_pass"])
    relevance = truthy(corpus["relevance_pass"])
    length = truthy(corpus["title_length_pass"])
    stage_values = [
        (
            "Discovery results",
            len(corpus),
            0,
            "Google News RSS discovery; GDELT probe unavailable (HTTP 429)",
        ),
        (
            "Valid date within 2023–2025",
            int(date.sum()),
            int((~date).sum()),
            "Invalid or out-of-range date",
        ),
        (
            "Probable Turkish language",
            int((date & language).sum()),
            int((date & ~language).sum()),
            "Not probably Turkish",
        ),
        (
            "Explicit generative-AI relevance",
            int((date & language & relevance & length).sum()),
            int((date & language & (~relevance | ~length)).sum()),
            "No explicit generative-AI focus or implausible title",
        ),
        (
            "Exact/near-title deduplication",
            int(corpus["inclusion_status"].eq("included").sum()),
            int(
                corpus["exclusion_reason"].eq(
                    "exact_or_near_duplicate_title"
                ).sum()
            ),
            "Exact or near-duplicate title",
        ),
    ]
    rows = []
    previous = len(corpus)
    for stage, remaining, excluded, reason in stage_values:
        rows.append(
            {
                "stage": stage,
                "records_entering_or_discovered": previous,
                "records_excluded_at_stage": excluded,
                "exclusion_reason": reason,
                "records_remaining": remaining,
            }
        )
        previous = remaining
    return pd.DataFrame(rows)


def build_source_year(corpus: pd.DataFrame) -> pd.DataFrame:
    included = corpus[corpus["inclusion_status"].eq("included")].copy()
    included["year"] = pd.to_datetime(included["publication_date"]).dt.year
    totals = included["source_name"].value_counts()
    top = totals.head(12).index
    work = included.copy()
    work["source_group"] = work["source_name"].where(
        work["source_name"].isin(top), "Other sources"
    )
    table = pd.crosstab(work["source_group"], work["year"])
    for year in (2023, 2024, 2025):
        if year not in table.columns:
            table[year] = 0
    table = table[[2023, 2024, 2025]]
    table["total"] = table.sum(axis=1)
    table["percent"] = table["total"] / len(included) * 100
    table = table.sort_values("total", ascending=False).reset_index()
    table.columns = ["source", "2023", "2024", "2025", "total", "percent"]
    return table


def flatten(prefix: str, value, rows: list[dict]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            flatten(f"{prefix}.{key}" if prefix else key, child, rows)
    elif isinstance(value, list):
        rows.append({"parameter": prefix, "value": json.dumps(value)})
    else:
        rows.append({"parameter": prefix, "value": value})


def data_dictionary() -> pd.DataFrame:
    corpus = pd.read_csv(DIRS["data_clean"] / "news_corpus_clean.csv", nrows=10)
    coded = pd.read_csv(DIRS["data_clean"] / "frame_coded_dataset.csv", nrows=10)
    descriptions = {
        "record_id": "Deterministic short SHA-256 identifier for a discovery record.",
        "title": "Normalized news headline; copyrighted full text is not distributed.",
        "publication_date": "Publication date in ISO 8601 format.",
        "source_name": "Publisher name supplied by Google News RSS.",
        "source_domain": "Normalized publisher domain.",
        "url": "Discovery URL (usually a Google News redirect).",
        "original_url": "Decoded publisher URL where resolution was attempted.",
        "language": "Discovery-feed language label.",
        "query_term": "Search-query family that discovered the record.",
        "retrieval_date": "UTC retrieval date.",
        "article_type": "Conservative content-type descriptor.",
        "raw_text_available": "Whether locally extracted full text was available.",
        "cleaned_text": "NFC-normalized analysis unit; headline in the shared corpus.",
        "word_count": "Headline token count.",
        "duplicate_group": "Exact/near-title duplicate component identifier.",
        "inclusion_status": "Included, pending, or excluded status.",
        "exclusion_reason": "Primary documented exclusion reason.",
        "frame_label": "Deterministic provisional weak label; not human coding.",
        "frame_label_tr": "Turkish display name for the provisional weak label.",
        "label_confidence": "Rule-based heuristic score; not calibrated probability.",
        "coding_status": "Explicit provenance of the label.",
        "coder_id": "Identifier of the deterministic labelling routine.",
        "human_validated": "Whether a human has validated the assigned frame.",
        "split": "Train/validation/test assignment using seed 20260726.",
        "fulltext_sha256": "Hash of local-only extracted text, when available.",
        "fulltext_word_count": "Token count of local-only extracted text.",
    }
    fields = []
    for dataset, frame in (
        ("news_corpus_clean.csv", corpus),
        ("frame_coded_dataset.csv", coded),
    ):
        for column in frame.columns:
            fields.append(
                {
                    "dataset": dataset,
                    "field": column,
                    "pandas_dtype_observed": str(frame[column].dtype),
                    "description": descriptions.get(
                        column, "Pipeline field documented by the generating script."
                    ),
                    "shareability": (
                        "local-only derived metadata"
                        if column in {"raw_text"}
                        else "shareable metadata/derived value"
                    ),
                }
            )
    return pd.DataFrame(fields).drop_duplicates(["dataset", "field"])


def main() -> None:
    corpus = pd.read_csv(
        DIRS["data_clean"] / "news_corpus_clean.csv", dtype=str
    ).fillna("")
    flow = build_flow(corpus)
    write_table(flow, "table_1_corpus_construction")

    source_year = build_source_year(corpus)
    write_table(source_year, "table_2_corpus_by_year_source")

    schema = pd.read_csv(DIRS["sources"] / "frame_schema.csv")
    table3 = schema[
        [
            "frame_label_en", "frame_label_tr", "concept_en",
            "include_en", "exclude_en",
        ]
    ].rename(
        columns={
            "frame_label_en": "frame",
            "frame_label_tr": "frame_tr",
            "concept_en": "definition",
            "include_en": "include_when",
            "exclude_en": "exclude_when",
        }
    )
    write_table(table3, "table_3_provisional_frame_schema")

    topics = pd.read_csv(DIRS["results"] / "topic_model_results.csv")
    table4 = topics[
        [
            "topic_id", "topic_label_en", "topic_label_tr", "display_keywords",
            "document_count", "percent", "label_review_status",
        ]
    ].copy()
    write_table(table4, "table_4_bertopic_topics")

    performance = pd.read_csv(DIRS["results"] / "model_performance.csv")
    table5 = performance.copy()
    table5["model"] = table5["model"].map(MODEL_NAMES).fillna(table5["model"])
    numeric = [
        "accuracy", "macro_precision", "macro_recall", "macro_f1",
        "weighted_f1", "macro_f1_ci_low_bootstrap",
        "macro_f1_ci_high_bootstrap",
    ]
    table5[numeric] = table5[numeric].round(3)
    write_table(table5, "table_5_model_performance_weak_labels")

    class_metrics = pd.read_csv(DIRS["results"] / "class_level_metrics.csv")
    class_metrics["model"] = class_metrics["model"].map(MODEL_NAMES).fillna(
        class_metrics["model"]
    )
    class_metrics[["precision", "recall", "f1"]] = class_metrics[
        ["precision", "recall", "f1"]
    ].round(3)
    write_table(class_metrics, "table_6_best_model_class_performance")

    assignments = pd.read_csv(
        DIRS["results"] / "topic_document_assignments.csv", dtype=str
    )
    assignments["year"] = pd.to_datetime(
        assignments["publication_date"]
    ).dt.year
    assignments["topic_id"] = assignments["topic_id"].astype(int)
    topic_year = pd.crosstab(assignments["topic_id"], assignments["year"])
    for year in (2023, 2024, 2025):
        if year not in topic_year.columns:
            topic_year[year] = 0
    topic_year = topic_year[[2023, 2024, 2025]].reset_index()
    topic_year = topic_year.merge(
        topics[["topic_id", "topic_label_en"]], on="topic_id", how="left"
    )
    write_table(topic_year, "supplementary_topic_by_year")

    dictionary = data_dictionary()
    dictionary.to_csv(
        DIRS["data_clean"] / "data_dictionary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    parameter_rows = []
    for filename in (
        "bertopic_parameters.json",
        "baseline_parameters.json",
        "berturk_parameters.json",
    ):
        path = DIRS["models"] / filename
        if path.exists():
            rows = []
            flatten("", json.loads(path.read_text(encoding="utf-8")), rows)
            for row in rows:
                row["source_file"] = filename
                parameter_rows.append(row)
    pd.DataFrame(parameter_rows)[
        ["source_file", "parameter", "value"]
    ].to_csv(
        DIRS["supplementary"] / "model_parameters.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(
        json.dumps(
            {
                "tables": 7,
                "included_corpus": int(
                    corpus["inclusion_status"].eq("included").sum()
                ),
                "topic_rows": len(table4),
                "models": len(table5),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
