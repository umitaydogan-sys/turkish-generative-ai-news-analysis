from __future__ import annotations

import json
import platform
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
)
from sklearn.preprocessing import LabelEncoder
from transformers import AutoModel, AutoTokenizer

from config import DIRS, SEED

MODEL_NAME = "dbmdz/distilbert-base-turkish-cased"


def mean_pool(model_output, attention_mask):
    token_embeddings = model_output.last_hidden_state
    mask = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
    return torch.sum(token_embeddings * mask, 1) / torch.clamp(mask.sum(1), min=1e-9)


def encode(texts: list[str], tokenizer, encoder, device, batch_size: int = 32) -> np.ndarray:
    outputs = []
    encoder.eval()
    with torch.no_grad():
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            tokens = tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=128,
                return_tensors="pt",
            )
            tokens = {key: value.to(device) for key, value in tokens.items()}
            pooled = mean_pool(encoder(**tokens), tokens["attention_mask"])
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            outputs.append(pooled.cpu().numpy())
            print(f"encoded={min(start + batch_size, len(texts))}/{len(texts)}", flush=True)
    return np.vstack(outputs)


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


def main() -> None:
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    data = pd.read_csv(DIRS["data_clean"] / "frame_coded_dataset.csv", dtype=str).fillna("")
    usable = data[data["split"].isin(["train", "validation", "test"])].copy()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    encoder = AutoModel.from_pretrained(MODEL_NAME)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    encoder.to(device)

    embeddings = encode(usable["cleaned_text"].tolist(), tokenizer, encoder, device)
    np.savez_compressed(
        DIRS["models"] / "berturk_frozen_embeddings.npz",
        record_ids=usable["record_id"].to_numpy(),
        embeddings=embeddings,
    )
    label_encoder = LabelEncoder()
    label_encoder.fit(usable["frame_label"])
    y = label_encoder.transform(usable["frame_label"])
    train_mask = usable["split"].eq("train").to_numpy()
    probe = LogisticRegression(
        max_iter=3000,
        class_weight="balanced",
        random_state=SEED,
    )
    probe.fit(embeddings[train_mask], y[train_mask])
    joblib.dump(probe, DIRS["models"] / "berturk_frozen_logistic_probe.joblib")
    joblib.dump(label_encoder, DIRS["models"] / "berturk_label_encoder.joblib")

    perf = []
    preds = []
    for split_name in ("validation", "test"):
        mask = usable["split"].eq(split_name).to_numpy()
        pred_encoded = probe.predict(embeddings[mask])
        pred = label_encoder.inverse_transform(pred_encoded)
        truth = usable.loc[mask, "frame_label"].to_numpy()
        perf.append(
            {
                "model": "BERTurk_frozen_encoder_logistic_probe",
                "split": split_name,
                **metric_values(truth, pred),
                "reference_labels": "provisional_weak_supervision_not_human_gold",
            }
        )
        for record_id, true_label, predicted in zip(
            usable.loc[mask, "record_id"], truth, pred
        ):
            preds.append(
                {
                    "record_id": record_id,
                    "model": "BERTurk_frozen_encoder_logistic_probe",
                    "split": split_name,
                    "true_label": true_label,
                    "predicted_label": predicted,
                }
            )
    pd.DataFrame(perf).to_csv(
        DIRS["results"] / "berturk_performance.csv", index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(preds).to_csv(
        DIRS["results"] / "berturk_predictions.csv", index=False, encoding="utf-8-sig"
    )
    metadata = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": MODEL_NAME,
        "architecture": "frozen DistilBERTurk mean-pooled encoder + logistic regression probe",
        "fine_tuned": False,
        "max_length": 128,
        "pooling": "attention-mask-aware mean pooling, L2 normalized",
        "seed": SEED,
        "device": str(device),
        "torch": torch.__version__,
        "python": platform.python_version(),
        "label_status": "provisional weak supervision; no human gold standard",
    }
    (DIRS["models"] / "berturk_parameters.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(pd.DataFrame(perf).to_string(index=False))


if __name__ == "__main__":
    main()
