from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

from config import DIRS, SEED


def metric_values(y_true, y_pred) -> dict:
    macro = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    weighted = precision_recall_fscore_support(
        y_true, y_pred, average="weighted", zero_division=0
    )
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_precision": macro[0],
        "macro_recall": macro[1],
        "macro_f1": macro[2],
        "weighted_f1": weighted[2],
    }


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, repeats: int = 1000):
    rng = np.random.default_rng(SEED)
    scores = []
    for _ in range(repeats):
        indices = rng.integers(0, len(y_true), len(y_true))
        scores.append(metric_values(y_true[indices], y_pred[indices])["macro_f1"])
    return np.quantile(scores, [0.025, 0.975])


def main() -> None:
    prediction_frames = [
        pd.read_csv(DIRS["results"] / "baseline_predictions.csv", dtype=str),
        pd.read_csv(DIRS["results"] / "berturk_predictions.csv", dtype=str),
    ]
    predictions = pd.concat(prediction_frames, ignore_index=True)
    test = predictions[predictions["split"].eq("test")].copy()
    performance = []
    class_rows = []
    for model_name, group in test.groupby("model", sort=True):
        truth = group["true_label"].to_numpy()
        pred = group["predicted_label"].to_numpy()
        ci_low, ci_high = bootstrap_ci(truth, pred)
        performance.append(
            {
                "model": model_name,
                **metric_values(truth, pred),
                "macro_f1_ci_low_bootstrap": ci_low,
                "macro_f1_ci_high_bootstrap": ci_high,
                "test_records": len(group),
                "reference_labels": "provisional_weak_supervision_not_human_gold",
            }
        )
        labels = sorted(set(truth) | set(pred))
        precision, recall, f1, support = precision_recall_fscore_support(
            truth, pred, labels=labels, zero_division=0
        )
        for label, p, r, f, n in zip(labels, precision, recall, f1, support):
            class_rows.append(
                {
                    "model": model_name,
                    "class": label,
                    "precision": p,
                    "recall": r,
                    "f1": f,
                    "support": int(n),
                }
            )
    performance_df = pd.DataFrame(performance).sort_values("macro_f1", ascending=False)
    performance_df.to_csv(
        DIRS["results"] / "model_performance.csv", index=False, encoding="utf-8-sig"
    )
    class_df = pd.DataFrame(class_rows)
    class_df.to_csv(
        DIRS["results"] / "class_level_metrics_all_models.csv",
        index=False,
        encoding="utf-8-sig",
    )
    best = performance_df.iloc[0]["model"]
    class_df[class_df["model"].eq(best)].to_csv(
        DIRS["results"] / "class_level_metrics.csv", index=False, encoding="utf-8-sig"
    )
    best_group = test[test["model"].eq(best)]
    labels = sorted(set(best_group["true_label"]) | set(best_group["predicted_label"]))
    matrix = confusion_matrix(
        best_group["true_label"], best_group["predicted_label"], labels=labels
    )
    pd.DataFrame(matrix, index=labels, columns=labels).to_csv(
        DIRS["results"] / "confusion_matrix.csv", encoding="utf-8-sig"
    )
    errors = best_group[
        ~best_group["true_label"].eq(best_group["predicted_label"])
    ].merge(
        pd.read_csv(DIRS["data_clean"] / "frame_coded_dataset.csv", dtype=str)[
            ["record_id", "title", "publication_date", "source_name"]
        ],
        on="record_id",
        how="left",
    )
    errors.to_csv(DIRS["results"] / "error_analysis.csv", index=False, encoding="utf-8-sig")
    print(performance_df.to_string(index=False))
    print(f"best_model={best} errors={len(errors)}")


if __name__ == "__main__":
    main()
