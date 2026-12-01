from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from config import DIRS, FRAME_DEFINITIONS, SEED


LEXICONS = {
    "technological_innovation": [
        r"yeni model", r"tanıttı", r"duyurdu", r"geliştir", r"özellik",
        r"güncelle", r"rakip", r"teknoloji", r"robot", r"asistan",
    ],
    "economic_opportunity": [
        r"yatırım", r"milyar", r"şirket", r"verim", r"işletme", r"pazar",
        r"gelir", r"ücret", r"abonelik", r"ekonomi", r"reklam", r"marka",
    ],
    "work_employment": [
        r"iş(?!te)", r"meslek", r"çalışan", r"istihdam", r"maaş", r"insan kaynak",
        r"işsiz", r"kariyer", r"avukat", r"gazeteci", r"yazılımc",
    ],
    "education_learning": [
        r"öğrenci", r"öğretmen", r"eğitim", r"okul", r"üniversite", r"ödev",
        r"sınav", r"ders", r"akadem", r"öğren",
    ],
    "ethics_rights": [
        r"etik", r"telif", r"hak", r"mahrem", r"gizlilik", r"ayrımcı",
        r"önyarg", r"insanlık", r"sorumluluk", r"sanatçı", r"yazarlar",
    ],
    "security_misinformation": [
        r"güvenlik", r"siber", r"dolandır", r"sahte", r"deepfake", r"yanlış bilgi",
        r"dezenform", r"tehdit", r"hack", r"kötüye", r"suç", r"yasakladı",
    ],
    "regulation_governance": [
        r"yasa", r"düzenle", r"regül", r"meclis", r"bakan", r"avrupa birliği",
        r"mahkeme", r"dava", r"kurul", r"politika", r"devlet", r"yönetmelik",
    ],
    "culture_creativity": [
        r"sanat", r"müzik", r"film", r"sinema", r"dizi", r"kitap", r"şiir",
        r"yaratıc", r"tasarım", r"fotoğraf", r"oyun", r"medya",
    ],
    "science_health": [
        r"sağlık", r"tıp", r"doktor", r"hasta", r"kanser", r"ilaç", r"bilim",
        r"araştırma", r"teşhis", r"tedavi", r"hastane",
    ],
}


def weak_label(text: str) -> tuple[str, float, str]:
    lowered = text.casefold()
    scores: dict[str, int] = {}
    hits: dict[str, list[str]] = {}
    for frame, patterns in LEXICONS.items():
        matched = [pattern for pattern in patterns if re.search(pattern, lowered)]
        scores[frame] = len(matched)
        hits[frame] = matched
    ordered = sorted(scores, key=lambda key: (-scores[key], key))
    best = ordered[0]
    if scores[best] == 0:
        return "other_mixed", 0.35, ""
    second = scores[ordered[1]]
    confidence = min(0.95, 0.55 + 0.15 * scores[best] - 0.10 * second)
    return best, confidence, "|".join(hits[best])


def stratified_sample(df: pd.DataFrame, target: int = 900) -> pd.DataFrame:
    if len(df) <= target:
        return df.copy()
    work = df.copy()
    work["year"] = pd.to_datetime(work["publication_date"]).dt.year.astype(str)
    work["quarter"] = pd.to_datetime(work["publication_date"]).dt.quarter.astype(str)
    work["stratum"] = work["year"] + "Q" + work["quarter"]
    fractions = work["stratum"].value_counts(normalize=True)
    sampled = []
    rng = np.random.default_rng(SEED)
    remaining = target
    groups = list(work.groupby("stratum", sort=True))
    for index, (stratum, group) in enumerate(groups):
        if index == len(groups) - 1:
            n = min(len(group), remaining)
        else:
            n = max(1, min(len(group), round(target * fractions[stratum])))
            n = min(n, remaining - (len(groups) - index - 1))
        sampled.append(group.sample(n=n, random_state=int(rng.integers(0, 2**31 - 1))))
        remaining -= n
    return pd.concat(sampled, ignore_index=True)


def split_data(df: pd.DataFrame) -> pd.DataFrame:
    counts = df["frame_label"].value_counts()
    valid_classes = counts[counts >= 7].index
    eligible = df[df["frame_label"].isin(valid_classes)].copy()
    excluded = df[~df.index.isin(eligible.index)].copy()
    train, temp = train_test_split(
        eligible,
        test_size=0.30,
        random_state=SEED,
        stratify=eligible["frame_label"],
    )
    validation, test = train_test_split(
        temp,
        test_size=0.50,
        random_state=SEED,
        stratify=temp["frame_label"],
    )
    train["split"] = "train"
    validation["split"] = "validation"
    test["split"] = "test"
    excluded["split"] = "insufficient_class_support"
    return pd.concat([train, validation, test, excluded]).sort_index()


def main() -> None:
    source = DIRS["data_clean"] / "news_corpus_clean.csv"
    corpus = pd.read_csv(source, dtype=str).fillna("")
    included = corpus[corpus["inclusion_status"].eq("included")].copy()
    sample = stratified_sample(included, target=900)
    labels = sample["cleaned_text"].map(weak_label)
    sample["frame_label"] = labels.map(lambda x: x[0])
    sample["frame_label_tr"] = sample["frame_label"].map(FRAME_DEFINITIONS)
    sample["label_confidence"] = labels.map(lambda x: x[1])
    sample["label_evidence_patterns"] = labels.map(lambda x: x[2])
    sample["coding_status"] = "provisional_weak_supervision_not_human_coding"
    sample["coder_id"] = "deterministic_lexicon_v1"
    sample["human_validated"] = False
    split = split_data(sample)
    out = DIRS["data_clean"] / "frame_coded_dataset.csv"
    split.to_csv(out, index=False, encoding="utf-8-sig")
    sample.to_csv(DIRS["data_sample"] / "provisional_frame_sample.csv", index=False, encoding="utf-8-sig")

    manual = sample.sample(n=min(180, len(sample)), random_state=SEED).copy()
    manual["human_frame_label"] = ""
    manual["human_coder_notes"] = ""
    manual["human_review_status"] = "pending"
    manual.to_csv(
        DIRS["data_sample"] / "human_coding_form.csv", index=False, encoding="utf-8-sig"
    )
    distribution = (
        sample["frame_label"].value_counts(dropna=False).rename_axis("frame_label")
        .reset_index(name="records")
    )
    distribution["percent"] = distribution["records"] / len(sample) * 100
    distribution.to_csv(
        DIRS["results"] / "provisional_frame_distribution.csv",
        index=False,
        encoding="utf-8-sig",
    )
    print(f"included_corpus={len(included)} sampled={len(sample)} human_form={len(manual)}")
    print(distribution.to_string(index=False))
    print(split["split"].value_counts().to_string())


if __name__ == "__main__":
    main()
