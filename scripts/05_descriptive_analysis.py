from __future__ import annotations

import pandas as pd
from scipy.stats import chi2_contingency

from config import DIRS


def cramers_v(table: pd.DataFrame) -> tuple[float, float, int, float]:
    chi2, p, dof, expected = chi2_contingency(table)
    n = table.to_numpy().sum()
    phi2 = chi2 / n
    rows, cols = table.shape
    correction = ((cols - 1) * (rows - 1)) / max(n - 1, 1)
    phi2_corr = max(0, phi2 - correction)
    rows_corr = rows - ((rows - 1) ** 2) / max(n - 1, 1)
    cols_corr = cols - ((cols - 1) ** 2) / max(n - 1, 1)
    denominator = min(cols_corr - 1, rows_corr - 1)
    value = (phi2_corr / denominator) ** 0.5 if denominator > 0 else 0.0
    return value, p, dof, float(expected.min())


def main() -> None:
    corpus = pd.read_csv(DIRS["data_clean"] / "news_corpus_clean.csv", dtype=str).fillna("")
    included = corpus[corpus["inclusion_status"].eq("included")].copy()
    included["publication_date"] = pd.to_datetime(included["publication_date"])
    included["year"] = included["publication_date"].dt.year
    included["month"] = included["publication_date"].dt.to_period("M").astype(str)
    by_year = included.groupby("year").size().rename("records").reset_index()
    by_source = (
        included.groupby(["year", "source_name", "source_domain"]).size()
        .rename("records").reset_index()
    )
    by_month = included.groupby("month").size().rename("records").reset_index()
    by_year.to_csv(DIRS["results"] / "descriptive_by_year.csv", index=False, encoding="utf-8-sig")
    by_source.to_csv(DIRS["results"] / "descriptive_by_source.csv", index=False, encoding="utf-8-sig")
    by_month.to_csv(DIRS["results"] / "descriptive_by_month.csv", index=False, encoding="utf-8-sig")

    coded = pd.read_csv(DIRS["data_clean"] / "frame_coded_dataset.csv", dtype=str).fillna("")
    coded["year"] = pd.to_datetime(coded["publication_date"]).dt.year
    frame_dist = (
        coded.groupby(["frame_label", "frame_label_tr"]).size()
        .rename("records").reset_index()
    )
    frame_dist["percent"] = frame_dist["records"] / len(coded) * 100
    frame_dist.to_csv(DIRS["results"] / "frame_distributions.csv", index=False, encoding="utf-8-sig")

    table = pd.crosstab(coded["year"], coded["frame_label"])
    value, p, dof, min_expected = cramers_v(table)
    tests = pd.DataFrame(
        [
            {
                "comparison": "provisional_frame_by_year",
                "chi_square_p": p,
                "degrees_of_freedom": dof,
                "cramers_v_bias_corrected": value,
                "minimum_expected_cell": min_expected,
                "chi_square_assumptions_met": min_expected >= 5,
                "inferential_interpretation_permitted": False,
                "interpretation_limit": (
                    "Weak-supervision labels are not human-validated frames; "
                    "minimum expected cell frequency is below 5, so the "
                    "chi-square result is retained only as a diagnostic and "
                    "must not be interpreted inferentially."
                ),
            }
        ]
    )
    tests.to_csv(DIRS["results"] / "statistical_tests.csv", index=False, encoding="utf-8-sig")

    summary = pd.DataFrame(
        [
            {"metric": "raw_discovered", "value": len(corpus)},
            {"metric": "final_included_after_title_deduplication", "value": len(included)},
            {"metric": "provisional_weak_label_sample", "value": len(coded)},
            {"metric": "human_coded_records", "value": 0},
            {"metric": "human_coding_form_pending", "value": min(180, len(coded))},
        ]
    )
    summary.to_csv(DIRS["results"] / "descriptive_statistics.csv", index=False, encoding="utf-8-sig")
    print(summary.to_string(index=False))
    print(tests.to_string(index=False))


if __name__ == "__main__":
    main()
