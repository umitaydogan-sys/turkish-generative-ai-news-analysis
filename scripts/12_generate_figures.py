from __future__ import annotations

import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np
import pandas as pd
import seaborn as sns

from config import DIRS


PALETTE = sns.color_palette("colorblind", 10)
FRAME_SHORT_EN = {
    "technological_innovation": "Innovation",
    "economic_opportunity": "Economy",
    "work_employment": "Work",
    "education_learning": "Education",
    "ethics_rights": "Ethics",
    "security_misinformation": "Security",
    "regulation_governance": "Governance",
    "culture_creativity": "Culture",
    "science_health": "Science/health",
    "other_mixed": "Other/mixed",
}
FRAME_SHORT_TR = {
    "technological_innovation": "Yenilik",
    "economic_opportunity": "Ekonomi",
    "work_employment": "İş gücü",
    "education_learning": "Eğitim",
    "ethics_rights": "Etik",
    "security_misinformation": "Güvenlik",
    "regulation_governance": "Yönetişim",
    "culture_creativity": "Kültür",
    "science_health": "Bilim/sağlık",
    "other_mixed": "Diğer/karma",
}


def save(fig, stem: str) -> None:
    fig.savefig(
        DIRS["figures"] / f"{stem}.png",
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)


def workflow(language: str) -> None:
    en = language == "en"
    labels = (
        [
            "Discovery\n3,539 records",
            "Date/language/\nrelevance screening\n2,066 records",
            "Title deduplication\n1,913 records",
            "BERTopic\n19 topics + outliers",
            "Provisional weak labels\n900 records\n0 human-coded",
            "Model diagnostics\n135-record test set",
        ]
        if en
        else [
            "Keşif\n3.539 kayıt",
            "Tarih/dil/\nilgililik elemesi\n2.066 kayıt",
            "Başlık tekilleştirme\n1.913 kayıt",
            "BERTopic\n19 konu + aykırılar",
            "Geçici zayıf etiket\n900 kayıt\n0 insan kodlu",
            "Model tanılaması\n135 kayıtlık test",
        ]
    )
    fig, ax = plt.subplots(figsize=(12, 3.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 3)
    ax.axis("off")
    x_positions = np.linspace(0.2, 10.2, len(labels))
    for index, (x, label) in enumerate(zip(x_positions, labels)):
        box = FancyBboxPatch(
            (x, 1.0),
            1.6,
            1.0,
            boxstyle="round,pad=0.04,rounding_size=0.08",
            linewidth=1.2,
            edgecolor="black",
            facecolor=PALETTE[index % len(PALETTE)],
            alpha=0.45,
        )
        ax.add_patch(box)
        ax.text(x + 0.8, 1.5, label, ha="center", va="center", fontsize=9)
        if index < len(labels) - 1:
            ax.add_patch(
                FancyArrowPatch(
                    (x + 1.62, 1.5),
                    (x_positions[index + 1] - 0.03, 1.5),
                    arrowstyle="-|>",
                    mutation_scale=12,
                    linewidth=1.2,
                    color="black",
                )
            )
    title = (
        "Research workflow (human frame validation remains pending)"
        if en
        else "Araştırma iş akışı (insan çerçeve doğrulaması beklemede)"
    )
    ax.set_title(title, fontsize=12, weight="bold", pad=10)
    save(fig, f"figure_1_workflow_{language}")


def monthly(language: str) -> None:
    en = language == "en"
    monthly_df = pd.read_csv(DIRS["results"] / "descriptive_by_month.csv")
    monthly_df["month"] = pd.to_datetime(monthly_df["month"])
    fig, ax = plt.subplots(figsize=(9.0, 4.2))
    ax.plot(
        monthly_df["month"],
        monthly_df["records"],
        color=PALETTE[0],
        linewidth=1.8,
        marker="o",
        markersize=3,
    )
    ax.set_xlabel("Publication month" if en else "Yayın ayı")
    ax.set_ylabel("Included headlines" if en else "Dâhil edilen başlık")
    ax.set_title(
        "Monthly distribution of the included corpus"
        if en
        else "Dâhil edilen korpusun aylık dağılımı",
        weight="bold",
    )
    ax.grid(axis="y", alpha=0.25)
    sns.despine(ax=ax)
    fig.autofmt_xdate()
    save(fig, f"figure_2_monthly_distribution_{language}")


def topics(language: str) -> None:
    en = language == "en"
    topic_df = pd.read_csv(DIRS["results"] / "topic_model_results.csv")
    topic_df = topic_df[topic_df["topic_id"].ne(-1)].sort_values("percent")
    labels = topic_df["topic_label_en" if en else "topic_label_tr"].map(
        lambda value: "\n".join(textwrap.wrap(str(value), 31))
    )
    fig, ax = plt.subplots(figsize=(9.2, 7.4))
    bars = ax.barh(labels, topic_df["percent"], color=PALETTE[0], edgecolor="black")
    for bar, value in zip(bars, topic_df["percent"]):
        ax.text(
            value + 0.15,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.1f}%",
            va="center",
            fontsize=7.5,
        )
    ax.set_xlabel("Share of included headlines (%)" if en else "Dâhil edilen başlıklardaki pay (%)")
    ax.set_title(
        "BERTopic distribution (outliers excluded from bars)"
        if en
        else "BERTopic dağılımı (aykırılar çubuklara alınmadı)",
        weight="bold",
    )
    ax.grid(axis="x", alpha=0.25)
    sns.despine(ax=ax)
    save(fig, f"figure_3_topic_distribution_{language}")


def provisional_frames(language: str) -> None:
    en = language == "en"
    data = pd.read_csv(DIRS["results"] / "frame_distributions.csv")
    label_map = FRAME_SHORT_EN if en else FRAME_SHORT_TR
    data["label"] = data["frame_label"].map(label_map)
    data = data.sort_values("percent")
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    bars = ax.barh(
        data["label"],
        data["percent"],
        color=[PALETTE[i % 10] for i in range(len(data))],
        edgecolor="black",
    )
    for bar, value in zip(bars, data["percent"]):
        ax.text(
            value + 0.4,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.1f}%",
            va="center",
            fontsize=8,
        )
    ax.set_xlabel("Share of 900-record sample (%)" if en else "900 kayıtlık örneklemde pay (%)")
    ax.set_title(
        "Provisional deterministic weak-label distribution\n(not human-coded frames)"
        if en
        else "Geçici deterministik zayıf etiket dağılımı\n(insan kodlu çerçeveler değildir)",
        weight="bold",
    )
    ax.grid(axis="x", alpha=0.25)
    sns.despine(ax=ax)
    save(fig, f"figure_4_provisional_frame_distribution_{language}")


def confusion(language: str) -> None:
    en = language == "en"
    matrix = pd.read_csv(DIRS["results"] / "confusion_matrix.csv", index_col=0)
    label_map = FRAME_SHORT_EN if en else FRAME_SHORT_TR
    matrix.index = [label_map.get(value, value) for value in matrix.index]
    matrix.columns = [label_map.get(value, value) for value in matrix.columns]
    fig, ax = plt.subplots(figsize=(8.2, 6.8))
    sns.heatmap(
        matrix,
        annot=True,
        fmt="g",
        cmap="cividis",
        linewidths=0.4,
        linecolor="white",
        cbar_kws={"label": "Records" if en else "Kayıt"},
        ax=ax,
    )
    ax.set_xlabel("Predicted weak label" if en else "Tahmin edilen zayıf etiket")
    ax.set_ylabel("Reference weak label" if en else "Referans zayıf etiket")
    ax.set_title(
        "TF-IDF + linear SVM confusion matrix\n(weak-label agreement only; n=135)"
        if en
        else "TF-IDF + doğrusal SVM karmaşıklık matrisi\n(yalnızca zayıf etiket uyumu; n=135)",
        weight="bold",
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", fontsize=7.5)
    plt.setp(ax.get_yticklabels(), rotation=0, fontsize=7.5)
    save(fig, f"figure_5_confusion_matrix_{language}")


def explainability(language: str) -> None:
    en = language == "en"
    features = pd.read_csv(DIRS["results"] / "explainability_features.csv")
    features = features[
        features["direction"].eq("positive") & features["rank"].le(2)
    ].copy()
    label_map = FRAME_SHORT_EN if en else FRAME_SHORT_TR
    features["class_display"] = features["class"].map(label_map)
    features["display"] = features["class_display"] + ": " + features["feature"]
    features = features.sort_values("weight")
    fig, ax = plt.subplots(figsize=(8.6, 6.2))
    colors = [
        PALETTE[list(label_map).index(frame) % 10]
        for frame in features["class"]
    ]
    ax.barh(features["display"], features["weight"], color=colors, edgecolor="black")
    ax.set_xlabel("Linear SVM coefficient" if en else "Doğrusal SVM katsayısı")
    ax.set_title(
        "Most positive lexical features by provisional class\n(diagnostic; not causal attribution)"
        if en
        else "Geçici sınıflara göre en olumlu sözcüksel özellikler\n(tanısal; nedensel atıf değildir)",
        weight="bold",
    )
    ax.grid(axis="x", alpha=0.25)
    sns.despine(ax=ax)
    save(fig, f"figure_6_explainability_{language}")


def main() -> None:
    sns.set_theme(style="whitegrid", context="paper")
    for language in ("en", "tr"):
        workflow(language)
        monthly(language)
        topics(language)
        provisional_frames(language)
        confusion(language)
        explainability(language)
    print("generated=12 PNG figures at 300 dpi")


if __name__ == "__main__":
    main()
