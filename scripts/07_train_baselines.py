from __future__ import annotations

import json

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
)
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from config import DIRS, SEED


def metrics(y_true, y_pred) -> dict:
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


def main() -> None:
    data = pd.read_csv(DIRS["data_clean"] / "frame_coded_dataset.csv", dtype=str).fillna("")
    train = data[data["split"].eq("train")]
    validation = data[data["split"].eq("validation")]
    test = data[data["split"].eq("test")]
    x_train = train["cleaned_text"]
    y_train = train["frame_label"]

    models = {
        "majority_class": Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2)),
                ("model", DummyClassifier(strategy="most_frequent")),
            ]
        ),
        "tfidf_logistic_regression": Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        analyzer="word",
                        ngram_range=(1, 2),
                        min_df=2,
                        max_df=0.95,
                        sublinear_tf=True,
                        max_features=30000,
                    ),
                ),
                (
                    "model",
                    LogisticRegression(
                        max_iter=3000,
                        class_weight="balanced",
                        random_state=SEED,
                    ),
                ),
            ]
        ),
        "tfidf_linear_svm": Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        analyzer="word",
                        ngram_range=(1, 2),
                        min_df=2,
                        max_df=0.95,
                        sublinear_tf=True,
                        max_features=30000,
                    ),
                ),
                (
                    "model",
                    LinearSVC(class_weight="balanced", random_state=SEED),
                ),
            ]
        ),
    }
    performance_rows = []
    prediction_rows = []
    for name, model in models.items():
        model.fit(x_train, y_train)
        joblib.dump(model, DIRS["models"] / f"{name}.joblib")
        for split_name, frame in (("validation", validation), ("test", test)):
            predictions = model.predict(frame["cleaned_text"])
            values = metrics(frame["frame_label"], predictions)
            performance_rows.append(
                {
                    "model": name,
                    "split": split_name,
                    **values,
                    "reference_labels": "provisional_weak_supervision_not_human_gold",
                }
            )
            for record_id, truth, pred in zip(
                frame["record_id"], frame["frame_label"], predictions
            ):
                prediction_rows.append(
                    {
                        "record_id": record_id,
                        "model": name,
                        "split": split_name,
                        "true_label": truth,
                        "predicted_label": pred,
                    }
                )
    pd.DataFrame(performance_rows).to_csv(
        DIRS["results"] / "baseline_performance.csv", index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(prediction_rows).to_csv(
        DIRS["results"] / "baseline_predictions.csv", index=False, encoding="utf-8-sig"
    )
    parameters = {
        "seed": SEED,
        "training_records": len(train),
        "validation_records": len(validation),
        "test_records": len(test),
        "label_status": "provisional weak supervision; no human gold standard",
        "models": list(models),
    }
    (DIRS["models"] / "baseline_parameters.json").write_text(
        json.dumps(parameters, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(pd.DataFrame(performance_rows).to_string(index=False))


if __name__ == "__main__":
    main()
