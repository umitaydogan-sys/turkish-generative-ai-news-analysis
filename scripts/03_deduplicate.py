from __future__ import annotations

import hashlib
import re
import unicodedata

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

from config import DIRS


def canonical_title(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value)).casefold()
    value = value.replace("â", "a")
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    value = re.sub(r"\s+", " ", value).strip()
    return value


class UnionFind:
    def __init__(self, size: int):
        self.parent = list(range(size))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def main() -> None:
    source = DIRS["data_clean"] / "news_corpus_clean_pre_dedup.csv"
    df = pd.read_csv(source, dtype=str).fillna("")
    eligible = df["inclusion_status"].eq("included_pending_deduplication")
    work = df.loc[eligible].copy().reset_index()
    work["canonical_title"] = work["title"].map(canonical_title)
    work["year_month"] = pd.to_datetime(work["publication_date"]).dt.to_period("M").astype(str)
    uf = UnionFind(len(work))

    exact_groups = work.groupby("canonical_title", sort=False).indices
    for indices in exact_groups.values():
        first = int(indices[0])
        for other in indices[1:]:
            uf.union(first, int(other))

    if len(work) > 1:
        vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)
        matrix = vectorizer.fit_transform(work["canonical_title"])
        model = NearestNeighbors(n_neighbors=min(6, len(work)), metric="cosine", algorithm="brute")
        model.fit(matrix)
        distances, neighbors = model.kneighbors(matrix)
        for i, (row_distances, row_neighbors) in enumerate(zip(distances, neighbors)):
            for distance, j in zip(row_distances[1:], row_neighbors[1:]):
                if distance <= 0.055:
                    date_i = pd.Timestamp(work.loc[i, "publication_date"])
                    date_j = pd.Timestamp(work.loc[int(j), "publication_date"])
                    if abs((date_i - date_j).days) <= 14:
                        uf.union(i, int(j))

    roots = [uf.find(i) for i in range(len(work))]
    group_ids = {
        root: f"dup_{hashlib.sha1(str(root).encode()).hexdigest()[:10]}"
        for root in sorted(set(roots))
    }
    work["duplicate_group"] = [group_ids[root] for root in roots]
    work["group_size"] = work.groupby("duplicate_group")["duplicate_group"].transform("size")
    work["keep_rank"] = (
        work.sort_values(["publication_date", "source_domain", "record_id"])
        .groupby("duplicate_group")
        .cumcount()
        .reindex(work.index)
    )

    original_indices = work["index"].astype(int)
    df.loc[original_indices, "duplicate_group"] = work["duplicate_group"].values
    duplicate_mask = work["keep_rank"].gt(0)
    duplicate_original = work.loc[duplicate_mask, "index"].astype(int)
    df.loc[duplicate_original, "inclusion_status"] = "excluded"
    df.loc[duplicate_original, "exclusion_reason"] = "exact_or_near_duplicate_title"
    kept_original = work.loc[~duplicate_mask, "index"].astype(int)
    df.loc[kept_original, "inclusion_status"] = "included"

    out = DIRS["data_clean"] / "news_corpus_clean.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    exclusion_log = df.loc[
        df["inclusion_status"].eq("excluded"),
        ["record_id", "title", "publication_date", "source_name", "url",
         "exclusion_reason", "duplicate_group"],
    ]
    exclusion_log.to_csv(
        DIRS["supplementary"] / "exclusion_log.csv", index=False, encoding="utf-8-sig"
    )
    summary = pd.DataFrame(
        [
            {"stage": "discovered", "records": len(df)},
            {"stage": "date_pass", "records": int(df["date_pass"].astype(str).str.lower().eq("true").sum())},
            {"stage": "language_pass", "records": int(df["language_pass"].astype(str).str.lower().eq("true").sum())},
            {"stage": "relevance_pass", "records": int(df["relevance_pass"].astype(str).str.lower().eq("true").sum())},
            {"stage": "final_after_deduplication", "records": int(df["inclusion_status"].eq("included").sum())},
        ]
    )
    summary.to_csv(DIRS["results"] / "corpus_flow_counts.csv", index=False, encoding="utf-8-sig")
    print(summary.to_string(index=False))
    print(f"duplicate_exclusions={len(duplicate_original)} output={out}")


if __name__ == "__main__":
    main()
