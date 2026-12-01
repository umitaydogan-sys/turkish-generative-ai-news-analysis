from __future__ import annotations

import html
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
from langdetect import DetectorFactory, LangDetectException, detect

from config import DIRS

DetectorFactory.seed = 20260726

TARGET_DIRECT = re.compile(
    r"(?i)\b(chatgpt|openai|gpt[-\s]?(?:3|4|4o|5)|"
    r"üretken\s+yapay\s+zek[âa]|generative\s+ai|"
    r"büyük\s+dil\s+model(?:i|leri)?|large\s+language\s+models?|"
    r"\bllm(?:ler)?\b|claude|dall[\-\s]?e|midjourney)\b"
)
GEMINI = re.compile(r"(?i)\bgemini\b")
COPILOT = re.compile(r"(?i)\bcopilot\b")
AI_CONTEXT = re.compile(
    r"(?i)\b(yapay\s+zek[âa]|ai|google|microsoft|github|model|"
    r"sohbet|robot|asistan|chatbot|üretken|dil)\b"
)
TURKISH_HINTS = {
    "ve", "ile", "bir", "bu", "için", "yapay", "zeka", "zekâ", "nasıl",
    "neden", "olan", "olarak", "yeni", "mi", "mı", "mu", "mü", "artık",
    "türkiye", "türk", "dünyada", "hakkında", "kullanımı", "geldi",
}


def normalize_text(text: str) -> str:
    text = html.unescape(str(text or ""))
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def strip_source_suffix(title: str, source_name: str) -> str:
    title = normalize_text(title)
    source_name = normalize_text(source_name)
    if not source_name:
        return title
    pattern = re.compile(rf"\s+[-–—]\s+{re.escape(source_name)}(?:\s+-\s+{re.escape(source_name)})?\s*$", re.I)
    return pattern.sub("", title).strip()


def normalize_url(value: str) -> str:
    try:
        parts = urlsplit(str(value))
        query = "&".join(
            p for p in parts.query.split("&")
            if p and not p.lower().startswith(("utm_", "gclid=", "fbclid="))
        )
        return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, query, ""))
    except Exception:
        return str(value or "").strip()


def relevance_reason(title: str) -> tuple[bool, str]:
    if TARGET_DIRECT.search(title):
        return True, "direct_generational_ai_term"
    if GEMINI.search(title) and AI_CONTEXT.search(title):
        return True, "gemini_with_ai_context"
    if COPILOT.search(title) and AI_CONTEXT.search(title):
        return True, "copilot_with_ai_context"
    return False, "no_explicit_generative_ai_focus_in_title"


def probable_turkish(title: str) -> tuple[bool, str]:
    words = re.findall(r"[a-zçğıöşüâîû]+", title.casefold())
    hints = sum(word in TURKISH_HINTS for word in words)
    if hints >= 2 or re.search(r"[çğıöşü]", title.casefold()):
        return True, "turkish_orthographic_or_function_word_evidence"
    try:
        code = detect(title)
        return code == "tr", f"langdetect={code}"
    except LangDetectException:
        return False, "langdetect_failed_short_title"


def main() -> None:
    source = DIRS["data_raw"] / "news_records_discovered.csv"
    df = pd.read_csv(source, dtype=str).fillna("")
    df["title_raw"] = df["title"].map(normalize_text)
    df["title"] = [
        strip_source_suffix(title, source_name)
        for title, source_name in zip(df["title_raw"], df["source_name"])
    ]
    df["publication_date"] = pd.to_datetime(df["publication_date"], errors="coerce").dt.date.astype("string")
    df["url"] = df["url"].map(normalize_url)
    df["source_home_url"] = df["source_home_url"].map(normalize_url)

    relevance = df["title"].map(relevance_reason)
    df["relevance_pass"] = relevance.map(lambda x: x[0])
    df["relevance_reason"] = relevance.map(lambda x: x[1])
    language = df["title"].map(probable_turkish)
    df["language_pass"] = language.map(lambda x: x[0])
    df["language_reason"] = language.map(lambda x: x[1])
    df["date_pass"] = pd.to_datetime(df["publication_date"], errors="coerce").between(
        "2023-01-01", "2025-12-31"
    )
    df["title_length_pass"] = df["title"].str.len().between(15, 350)
    df["inclusion_status"] = "included_pending_deduplication"
    df["exclusion_reason"] = ""
    masks = [
        (~df["date_pass"], "invalid_or_out_of_range_date"),
        (~df["language_pass"], "not_probably_turkish"),
        (~df["title_length_pass"], "empty_or_implausible_title"),
        (~df["relevance_pass"], "not_explicitly_about_generative_ai"),
    ]
    for mask, reason in masks:
        empty = df["exclusion_reason"].eq("")
        df.loc[mask & empty, "exclusion_reason"] = reason
        df.loc[mask, "inclusion_status"] = "excluded"

    df["cleaned_text"] = df["title"]
    df["word_count"] = df["cleaned_text"].str.findall(r"\b\w+\b").str.len()
    df["raw_text_available"] = False
    df["duplicate_group"] = ""
    df["article_type"] = "news_title_metadata"
    out = DIRS["data_clean"] / "news_corpus_clean_pre_dedup.csv"
    df.to_csv(out, index=False, encoding="utf-8-sig")
    counts = (
        df.groupby(["inclusion_status", "exclusion_reason"], dropna=False)
        .size()
        .rename("records")
        .reset_index()
    )
    counts.to_csv(DIRS["results"] / "cleaning_stage_counts.csv", index=False, encoding="utf-8-sig")
    print(counts.to_string(index=False))
    print(f"output={out}")


if __name__ == "__main__":
    main()
