from __future__ import annotations

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from config import DIRS


TOPIC_LABELS = {
    -1: ("Outliers / heterogeneous residuals", "Aykırı / heterojen artık kayıtlar"),
    0: ("Google Gemini releases and ecosystem", "Google Gemini sürümleri ve ekosistemi"),
    1: ("ChatGPT use, guides, and features", "ChatGPT kullanımı, rehberler ve özellikler"),
    2: ("Voice and social interaction features", "Sesli ve sosyal etkileşim özellikleri"),
    3: ("Chatbots and competing assistants", "Sohbet botları ve rakip asistanlar"),
    4: ("Large language models and Türkiye", "Büyük dil modelleri ve Türkiye"),
    5: ("OpenAI leadership and Sam Altman", "OpenAI yönetimi ve Sam Altman"),
    6: ("OpenAI products, partnerships, and reliability", "OpenAI ürünleri, ortaklıkları ve güvenilirlik"),
    7: ("Image generation and the Ghibli trend", "Görsel üretimi ve Ghibli akımı"),
    8: ("Legal disputes and severe social harms", "Hukuki uyuşmazlıklar ve ağır toplumsal zararlar"),
    9: ("Comparisons among generative AI systems", "Üretken yapay zekâ sistemlerinin karşılaştırılması"),
    10: ("Generative AI applications and adoption", "Üretken yapay zekâ uygulamaları ve benimseme"),
    11: ("GPT model releases and capabilities", "GPT model sürümleri ve yetenekleri"),
    12: ("Service outages and access problems", "Hizmet kesintileri ve erişim sorunları"),
    13: ("Microsoft and GitHub Copilot", "Microsoft ve GitHub Copilot"),
    14: ("Revenue, investment, and monetization", "Gelir, yatırım ve ticarileştirme"),
    15: ("Subscriptions and pricing", "Abonelikler ve fiyatlandırma"),
    16: ("Writing, authorship, and cultural production", "Yazarlık ve kültürel üretim"),
    17: ("WhatsApp and multimodal integration", "WhatsApp ve çok kipli bütünleşme"),
    18: ("AI search, browsers, and Google rivalry", "Yapay zekâ araması, tarayıcılar ve Google rekabeti"),
}

STOPWORDS = [
    "acaba", "ama", "ancak", "artık", "aslında", "az", "bazı", "belki", "ben",
    "bile", "bir", "birçok", "biz", "bu", "böyle", "da", "daha", "de", "diye",
    "dolayı", "en", "gibi", "hem", "hep", "hepsi", "her", "hiç", "için", "ile",
    "ise", "kez", "ki", "kim", "mı", "mi", "mu", "mü", "nasıl", "ne", "neden",
    "nerede", "o", "olarak", "olan", "oldu", "olduğu", "olmak", "sonra", "şey",
    "siz", "şu", "tüm", "ve", "veya", "ya", "yani", "çok", "çünkü", "üzere",
    "yapay", "zeka", "zekâ", "chatgpt",
]


def topic_keywords(assignments: pd.DataFrame) -> dict[int, str]:
    grouped = (
        assignments.groupby("topic_id", sort=True)["title"]
        .apply(lambda values: " ".join(values.astype(str)))
    )
    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        min_df=1,
        max_df=0.95,
        stop_words=STOPWORDS,
        token_pattern=r"(?u)\b[^\W\d_][^\W_]+\b",
    )
    matrix = vectorizer.fit_transform(grouped.tolist())
    features = vectorizer.get_feature_names_out()
    output = {}
    for row_index, topic_id in enumerate(grouped.index):
        weights = matrix[row_index].toarray().ravel()
        best = weights.argsort()[-10:][::-1]
        output[int(topic_id)] = "; ".join(features[best])
    return output


def main() -> None:
    summary_path = DIRS["results"] / "topic_model_results.csv"
    summary = pd.read_csv(summary_path)
    assignments = pd.read_csv(
        DIRS["results"] / "topic_document_assignments.csv", dtype=str
    )
    assignments["topic_id"] = assignments["topic_id"].astype(int)
    keywords = topic_keywords(assignments)
    summary["topic_label_en"] = summary["topic_id"].map(
        lambda value: TOPIC_LABELS[int(value)][0]
    )
    summary["topic_label_tr"] = summary["topic_id"].map(
        lambda value: TOPIC_LABELS[int(value)][1]
    )
    summary["topic_label"] = summary["topic_label_en"]
    summary["display_keywords"] = summary["topic_id"].map(keywords)
    summary["human_reviewed_name"] = False
    summary["label_review_status"] = (
        "AI-assisted joint review of keywords and representative titles; "
        "human confirmation pending"
    )
    ordered = [
        "topic_id", "topic_label", "topic_label_en", "topic_label_tr",
        "display_keywords", "keywords", "document_count", "percent",
        "representative_titles", "human_reviewed_name", "label_review_status",
    ]
    summary[ordered].to_csv(summary_path, index=False, encoding="utf-8-sig")
    print(summary[["topic_id", "topic_label", "display_keywords"]].to_string(index=False))


if __name__ == "__main__":
    main()
