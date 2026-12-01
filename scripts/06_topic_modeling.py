from __future__ import annotations

import json
import platform
from datetime import datetime, timezone

import hdbscan
import numpy as np
import pandas as pd
from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import adjusted_rand_score
from umap import UMAP

from config import DIRS, SEED

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
TURKISH_STOPWORDS = [
    "acaba", "ama", "ancak", "artık", "aslında", "az", "bazı", "belki", "ben",
    "bile", "bir", "birçok", "biz", "bu", "böyle", "da", "daha", "de", "diye",
    "dolayı", "en", "gibi", "hem", "hep", "hepsi", "her", "hiç", "için", "ile",
    "ise", "kez", "ki", "kim", "mı", "mi", "mu", "mü", "nasıl", "ne", "neden",
    "nerede", "o", "olarak", "olan", "oldu", "olduğu", "olmak", "sonra", "şey",
    "siz", "şu", "tüm", "ve", "veya", "ya", "yani", "çok", "çünkü", "üzere",
]


def make_model(min_cluster_size: int) -> BERTopic:
    umap_model = UMAP(
        n_neighbors=15,
        n_components=5,
        min_dist=0.0,
        metric="cosine",
        random_state=SEED,
    )
    hdbscan_model = hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=5,
        metric="euclidean",
        cluster_selection_method="eom",
        prediction_data=True,
    )
    vectorizer = CountVectorizer(
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.90,
        stop_words=TURKISH_STOPWORDS,
        token_pattern=r"(?u)\b[^\W\d_][^\W_]+\b",
    )
    return BERTopic(
        umap_model=umap_model,
        hdbscan_model=hdbscan_model,
        vectorizer_model=vectorizer,
        min_topic_size=min_cluster_size,
        calculate_probabilities=False,
        verbose=True,
    )


def topic_summary(model: BERTopic, docs: list[str], topics: list[int]) -> pd.DataFrame:
    info = model.get_topic_info()
    rows = []
    total = len(docs)
    for topic_id in info["Topic"].tolist():
        indices = [index for index, value in enumerate(topics) if value == topic_id]
        keywords = [word for word, _ in (model.get_topic(topic_id) or [])[:10]]
        representatives = model.get_representative_docs(topic_id) or []
        rows.append(
            {
                "topic_id": int(topic_id),
                "topic_label": "Outlier" if topic_id == -1 else f"Topic {topic_id} (review pending)",
                "keywords": "; ".join(keywords),
                "document_count": len(indices),
                "percent": len(indices) / total * 100,
                "representative_titles": " || ".join(representatives[:3]),
                "human_reviewed_name": False,
            }
        )
    return pd.DataFrame(rows).sort_values("topic_id")


def main() -> None:
    corpus = pd.read_csv(DIRS["data_clean"] / "news_corpus_clean.csv", dtype=str).fillna("")
    corpus = corpus[corpus["inclusion_status"].eq("included")].copy().reset_index(drop=True)
    docs = corpus["cleaned_text"].tolist()
    encoder = SentenceTransformer(EMBEDDING_MODEL)
    embeddings = encoder.encode(
        docs,
        batch_size=64,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    np.save(DIRS["models"] / "topic_embeddings.npy", embeddings)
    min_cluster_size = max(18, round(len(docs) * 0.01))
    model = make_model(min_cluster_size)
    topics, _ = model.fit_transform(docs, embeddings)
    model.save(
        DIRS["models"] / "bertopic_model",
        serialization="safetensors",
        save_ctfidf=True,
        save_embedding_model=EMBEDDING_MODEL,
    )

    corpus["topic_id"] = topics
    document_topics = corpus[
        ["record_id", "title", "publication_date", "source_name", "topic_id"]
    ]
    document_topics.to_csv(
        DIRS["results"] / "topic_document_assignments.csv", index=False, encoding="utf-8-sig"
    )
    summary = topic_summary(model, docs, topics)
    summary.to_csv(DIRS["results"] / "topic_model_results.csv", index=False, encoding="utf-8-sig")

    alternate_size = min_cluster_size + 10
    alternate = make_model(alternate_size)
    alternate_topics, _ = alternate.fit_transform(docs, embeddings)
    both_non_outlier = np.array(topics).astype(int) >= 0
    both_non_outlier &= np.array(alternate_topics).astype(int) >= 0
    ari = (
        adjusted_rand_score(
            np.array(topics)[both_non_outlier],
            np.array(alternate_topics)[both_non_outlier],
        )
        if both_non_outlier.sum() >= 2
        else np.nan
    )
    stability = pd.DataFrame(
        [
            {
                "primary_min_cluster_size": min_cluster_size,
                "alternate_min_cluster_size": alternate_size,
                "primary_topic_count_excluding_outliers": len(set(topics) - {-1}),
                "alternate_topic_count_excluding_outliers": len(set(alternate_topics) - {-1}),
                "primary_outlier_rate": float(np.mean(np.array(topics) == -1)),
                "alternate_outlier_rate": float(np.mean(np.array(alternate_topics) == -1)),
                "shared_non_outlier_records": int(both_non_outlier.sum()),
                "adjusted_rand_index_shared_non_outliers": ari,
            }
        ]
    )
    stability.to_csv(DIRS["results"] / "topic_stability.csv", index=False, encoding="utf-8-sig")
    parameters = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dimension": int(embeddings.shape[1]),
        "documents": len(docs),
        "document_unit": "news headline",
        "umap": {
            "n_neighbors": 15,
            "n_components": 5,
            "min_dist": 0.0,
            "metric": "cosine",
            "random_state": SEED,
        },
        "hdbscan": {
            "min_cluster_size": min_cluster_size,
            "min_samples": 5,
            "metric": "euclidean",
            "cluster_selection_method": "eom",
        },
        "vectorizer": {
            "ngram_range": [1, 2],
            "min_df": 3,
            "max_df": 0.90,
            "stopword_count": len(TURKISH_STOPWORDS),
        },
        "python": platform.python_version(),
    }
    (DIRS["models"] / "bertopic_parameters.json").write_text(
        json.dumps(parameters, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(summary.to_string(index=False))
    print(stability.to_string(index=False))


if __name__ == "__main__":
    main()
