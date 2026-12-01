from __future__ import annotations

import joblib
import numpy as np
import pandas as pd

from config import DIRS


def main() -> None:
    performance = pd.read_csv(DIRS["results"] / "model_performance.csv")
    best_model = performance.iloc[0]["model"]
    if best_model.startswith("tfidf_"):
        model = joblib.load(DIRS["models"] / f"{best_model}.joblib")
        vectorizer = model.named_steps["tfidf"]
        classifier = model.named_steps["model"]
        features = np.asarray(vectorizer.get_feature_names_out())
        rows = []
        for class_index, label in enumerate(classifier.classes_):
            coefficients = classifier.coef_[class_index]
            top_positive = np.argsort(coefficients)[-15:][::-1]
            top_negative = np.argsort(coefficients)[:10]
            for rank, feature_index in enumerate(top_positive, start=1):
                rows.append(
                    {
                        "model": best_model,
                        "class": label,
                        "direction": "positive",
                        "rank": rank,
                        "feature": features[feature_index],
                        "weight": coefficients[feature_index],
                    }
                )
            for rank, feature_index in enumerate(top_negative, start=1):
                rows.append(
                    {
                        "model": best_model,
                        "class": label,
                        "direction": "negative",
                        "rank": rank,
                        "feature": features[feature_index],
                        "weight": coefficients[feature_index],
                    }
                )
        output = pd.DataFrame(rows)
        method = "linear_coefficient_feature_importance"
    else:
        # Frozen transformer probe operates in a dense embedding space. Its
        # coefficients are not valid token attributions, so we do not present
        # them as words. Report the largest embedding dimensions only.
        probe = joblib.load(DIRS["models"] / "berturk_frozen_logistic_probe.joblib")
        labels = joblib.load(DIRS["models"] / "berturk_label_encoder.joblib").classes_
        rows = []
        for index, label in enumerate(labels):
            weights = probe.coef_[index]
            for rank, dimension in enumerate(np.argsort(np.abs(weights))[-20:][::-1], start=1):
                rows.append(
                    {
                        "model": best_model,
                        "class": label,
                        "direction": "absolute_dense_dimension",
                        "rank": rank,
                        "feature": f"embedding_dimension_{dimension}",
                        "weight": weights[dimension],
                    }
                )
        output = pd.DataFrame(rows)
        method = "dense_probe_dimension_weights_not_token_attribution"
    output["method"] = method
    output["interpretation_limit"] = (
        "Labels are weakly supervised; feature importance does not establish causal influence."
    )
    output.to_csv(
        DIRS["results"] / "explainability_features.csv", index=False, encoding="utf-8-sig"
    )
    print(f"best_model={best_model} method={method} rows={len(output)}")


if __name__ == "__main__":
    main()
