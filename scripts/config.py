from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20260726
START_DATE = "2023-01-01"
END_DATE = "2025-12-31"

DIRS = {
    name: ROOT / name
    for name in (
        "article_tr",
        "article_en",
        "data_raw",
        "data_clean",
        "data_sample",
        "models",
        "results",
        "tables",
        "figures",
        "literature",
        "sources",
        "templates",
        "logs",
        "quality_control",
        "supplementary",
        "rendered_pages",
        "tmp",
    )
}

for path in DIRS.values():
    path.mkdir(parents=True, exist_ok=True)

QUERY_FAMILIES = {
    "chatgpt": "ChatGPT",
    "generative_ai": '("üretken yapay zeka" OR "üretken yapay zekâ" OR "generative AI")',
    "brands": '(Gemini OR Copilot) ("yapay zeka" OR "yapay zekâ" OR AI)',
    "llm": '("büyük dil modeli" OR "büyük dil modelleri" OR "large language model" OR LLM)',
}

FRAME_DEFINITIONS = {
    "technological_innovation": "Teknolojik yenilik ve ilerleme",
    "economic_opportunity": "Ekonomik fırsat ve verimlilik",
    "work_employment": "İş gücü, meslekler ve istihdam",
    "education_learning": "Eğitim ve öğrenme",
    "ethics_rights": "Etik, haklar ve toplumsal sorumluluk",
    "security_misinformation": "Güvenlik, yanlış bilgi ve kötüye kullanım",
    "regulation_governance": "Hukuki düzenleme ve yönetişim",
    "culture_creativity": "Kültür, sanat ve yaratıcılık",
    "science_health": "Bilimsel ve sağlık uygulamaları",
    "other_mixed": "Diğer veya karma çerçeve",
}

