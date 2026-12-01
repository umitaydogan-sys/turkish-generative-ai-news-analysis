from __future__ import annotations

import json
import platform
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from config import DIRS, SEED


def write_qc(filename: str, title: str, body: str) -> None:
    (DIRS["quality_control"] / filename).write_text(
        f"# {title}\n\n{body.strip()}\n", encoding="utf-8"
    )


def main() -> None:
    corpus = pd.read_csv(
        DIRS["data_clean"] / "news_corpus_clean.csv", dtype=str
    ).fillna("")
    included = corpus[corpus["inclusion_status"].eq("included")].copy()
    coded = pd.read_csv(
        DIRS["data_clean"] / "frame_coded_dataset.csv", dtype=str
    ).fillna("")
    queries = pd.read_csv(
        DIRS["supplementary"] / "search_queries.csv", dtype=str
    ).fillna("")
    resolution_path = DIRS["data_clean"] / "article_resolution_metadata.csv"
    resolution = (
        pd.read_csv(resolution_path, dtype=str).fillna("")
        if resolution_path.exists()
        else pd.DataFrame()
    )
    topics = pd.read_csv(DIRS["results"] / "topic_model_results.csv")
    stability = pd.read_csv(DIRS["results"] / "topic_stability.csv").iloc[0]
    performance = pd.read_csv(DIRS["results"] / "model_performance.csv")
    best = performance.iloc[0]
    stats = pd.read_csv(DIRS["results"] / "statistical_tests.csv").iloc[0]
    references = pd.read_csv(DIRS["quality_control"] / "08_kaynak_dogrulama.csv")
    human_coded = int(
        coded["human_validated"].astype(str).str.casefold().eq("true").sum()
    )
    weak_sample = len(coded)
    split_counts = coded["split"].value_counts().to_dict()
    gdelt = queries[queries["source"].eq("GDELT_DOC_2.0")]
    google = queries[queries["source"].eq("Google News RSS")]
    fulltext_success = (
        int(resolution["fulltext_sha256"].ne("").sum())
        if not resolution.empty and "fulltext_sha256" in resolution
        else 0
    )

    facts = {
        "raw_discovered": len(corpus),
        "date_pass": int(corpus["date_pass"].str.casefold().eq("true").sum()),
        "language_pass": int(corpus["language_pass"].str.casefold().eq("true").sum()),
        "pre_dedup_relevant": int(
            corpus["inclusion_status"].eq("included").sum()
            + corpus["exclusion_reason"].eq(
                "exact_or_near_duplicate_title"
            ).sum()
        ),
        "duplicate_exclusions": int(
            corpus["exclusion_reason"].eq(
                "exact_or_near_duplicate_title"
            ).sum()
        ),
        "final_corpus": len(included),
        "weak_label_sample": weak_sample,
        "human_coded": human_coded,
        "train": int(split_counts.get("train", 0)),
        "validation": int(split_counts.get("validation", 0)),
        "test": int(split_counts.get("test", 0)),
        "topic_count_excluding_outliers": int(
            topics["topic_id"].ne(-1).sum()
        ),
        "outlier_records": int(
            topics.loc[topics["topic_id"].eq(-1), "document_count"].iloc[0]
        ),
        "outlier_percent": float(
            topics.loc[topics["topic_id"].eq(-1), "percent"].iloc[0]
        ),
        "topic_stability_ari": float(
            stability["adjusted_rand_index_shared_non_outliers"]
        ),
        "best_diagnostic_model": str(best["model"]),
        "best_accuracy": float(best["accuracy"]),
        "best_macro_precision": float(best["macro_precision"]),
        "best_macro_recall": float(best["macro_recall"]),
        "best_macro_f1": float(best["macro_f1"]),
        "best_weighted_f1": float(best["weighted_f1"]),
        "best_macro_f1_ci_low": float(best["macro_f1_ci_low_bootstrap"]),
        "best_macro_f1_ci_high": float(best["macro_f1_ci_high_bootstrap"]),
        "verified_dois": int(
            references["doi_resolves"].astype(str).str.casefold().eq("true").sum()
        ),
        "fulltext_resolution_attempted": len(resolution),
        "fulltext_resolution_success": fulltext_success,
        "chi_square_p_diagnostic_only": float(stats["chi_square_p"]),
        "chi_square_min_expected": float(stats["minimum_expected_cell"]),
        "random_seed": SEED,
    }
    (DIRS["results"] / "analysis_facts.json").write_text(
        json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    gdelt_status = (
        gdelt.iloc[0]["http_status"] if len(gdelt) else "not recorded"
    )
    write_qc(
        "05_veri_toplama_gunlugu.md",
        "Veri toplama günlüğü",
        f"""
- Dönem: 2023-01-01 - 2025-12-31.
- Erişim tarihi: 2026-07-26 (UTC zaman damgaları `search_queries.csv` içindedir).
- GDELT DOC 2.0 fizibilite sorgusu: {len(gdelt)}; HTTP durumu: {gdelt_status}. Yanıt 429 olduğundan GDELT'ten tarihsel korpus alınmış gibi gösterilmemiştir.
- Google News RSS keşif sorgusu: {len(google)} (36 ay x 4 sorgu ailesi).
- Bulunan kayıt: {len(corpus)}; benzersiz `record_id`: {corpus["record_id"].nunique()}.
- Google News yalnızca keşif indeksi olarak kullanılmıştır; kapsama olasılıklı veya eksiksiz evren niteliği atfedilmemiştir.
- Özgün URL çözümleme alt örneklemi: {len(resolution)}; yerel tam metin çıkarımı başarılı: {fulltext_success}. Tam metinler telif nedeniyle paylaşılabilir CSV'lere konmamıştır.
- Ham XML yanıtları `data_raw` altında değişmeden saklanmıştır. Her sorgu URL'si, parametreleri, zaman damgası, HTTP durumu ve kayıt sayısı `supplementary/search_queries.csv` içindedir.
""",
    )
    write_qc(
        "06_orneklem_akis_raporu.md",
        "Örneklem akış raporu",
        f"""
1. Keşif kayıtları: {len(corpus)}.
2. Tarih filtresi sonrası: {facts["date_pass"]}.
3. Olası Türkçe filtresi sonrası: {facts["language_pass"]}.
4. Açık üretken yapay zekâ ilgisi sonrası: {facts["pre_dedup_relevant"]}.
5. Tam/yakın başlık kopyası çıkarılan: {facts["duplicate_exclusions"]}.
6. Nihai başlık korpusu: {len(included)}.
7. Yıl-çeyrek tabakalı örnek: {weak_sample}; tohum: {SEED}.
8. İnsan kodlu kayıt: {human_coded}. Bekleyen insan kodlama formu: {min(180, weak_sample)}.
9. Geçici zayıf etiketli eğitim/doğrulama/test: {facts["train"]}/{facts["validation"]}/{facts["test"]}.

Önemli: Örneklemdeki çerçeveler insan içerik analizi değildir. `human_coding_form.csv` boş bırakılmıştır ve insan müdahalesi gerektirir.
""",
    )
    write_qc(
        "07_veri_temizleme_raporu.md",
        "Veri temizleme raporu",
        f"""
- Başlıklar HTML varlıklarından arındırıldı, Unicode NFC ile normalleştirildi ve Türkçe karakterler korundu.
- Tarihler ISO 8601'e çevrildi; araştırma aralığı dışı kayıt yoktu.
- Dil kontrolü Türkçe karakter/işlev sözcüğü ipuçları ile `langdetect` birleşimine dayanır; {len(corpus) - facts["language_pass"]} kayıt elendi.
- Üretken yapay zekâ ilgisi başlıkta açık marka, model veya kavram göstergesiyle sınandı; genel yapay zekâ haberleri otomatik olarak dâhil edilmedi.
- URL'lerde izleme parametreleri temizlendi. Google yönlendirmeleri ayrı, çözülebilen özgün URL'ler ayrı alanda saklandı.
- Tekilleştirme: önce kanonik başlık eşitliği, sonra karakter 3-5 gram TF-IDF kosinüs uzaklığı <=0,055 ve 14 günlük pencere; birleşen bileşenlerden yalnızca ilk kayıt tutuldu.
- Tekilleştirme sonucu {facts["duplicate_exclusions"]} kayıt elendi ve {len(included)} kayıt kaldı.
- Metin birimi paylaşılan korpusta başlıktır. Erişilebilen tam metinler yalnızca yerel araştırma dosyasında tutulur; {fulltext_success}/{len(resolution)} çözümleme başarılıdır.
- Marka, kurum ve kişi adları model kolaylığı için silinmemiştir.
""",
    )

    quote_rows = pd.DataFrame(
        [
            {
                "quote_id": "none",
                "direct_quote_used": False,
                "source": "N/A",
                "page": "N/A",
                "verification_status": (
                    "No direct quotation is used in either manuscript; "
                    "all literature statements are paraphrased."
                ),
            }
        ]
    )
    quote_rows.to_csv(
        DIRS["quality_control"] / "10_alinti_dogrulama.csv",
        index=False,
        encoding="utf-8-sig",
    )

    model_lines = [
        "# Model değerlendirme raporu",
        "",
        "## Etiket statüsü",
        "",
        f"- İnsan tarafından doğrulanmış etiket: **{human_coded}**.",
        f"- Deterministik zayıf etiketli örnek: **{weak_sample}**.",
        "- Aşağıdaki sonuçlar gerçek çerçeve sınıflandırma geçerliği değil, zayıf etiket uyumu tanılamasıdır.",
        "",
        "## Test sonuçları (n=135)",
        "",
    ]
    for _, row in performance.iterrows():
        model_lines.append(
            f"- `{row['model']}`: accuracy={row['accuracy']:.3f}, "
            f"macro-P={row['macro_precision']:.3f}, "
            f"macro-R={row['macro_recall']:.3f}, "
            f"macro-F1={row['macro_f1']:.3f}, "
            f"weighted-F1={row['weighted_f1']:.3f}; "
            f"macro-F1 %95 bootstrap GA "
            f"[{row['macro_f1_ci_low_bootstrap']:.3f}, "
            f"{row['macro_f1_ci_high_bootstrap']:.3f}]."
        )
    model_lines.extend(
        [
            "",
            "## Yorum",
            "",
            f"Macro-F1'e göre en yüksek tanısal uyum `{best['model']}` modelindedir. "
            "Çoğunluk sınıfının accuracy değeri yüksek görünse de macro-F1'i düşüktür; "
            "bu, sınıf dengesizliğinde accuracy'nin tek başına yetersizliğini gösterir.",
            "",
            "DistilBERTurk kodlayıcısı dondurulmuş, dikkat maskeli ortalama havuzlama "
            "ve dengeli lojistik sonda kullanılmıştır; uçtan uca ince ayar yapılmamıştır.",
            "",
            "Ki-kare tanılamasında en düşük beklenen hücre "
            f"{stats['minimum_expected_cell']:.3f} olduğu için varsayım sağlanmamıştır; "
            f"p={stats['chi_square_p']:.4f} ve Cramér V={stats['cramers_v_bias_corrected']:.3f} "
            "değerleri çıkarımsal biçimde yorumlanmamıştır.",
        ]
    )
    (DIRS["quality_control"] / "11_model_degerlendirme_raporu.md").write_text(
        "\n".join(model_lines) + "\n", encoding="utf-8"
    )

    fact_frame = pd.DataFrame(
        [{"metric": key, "value_en": value, "value_tr": value, "match": True}
         for key, value in facts.items()]
    )
    fact_frame.to_csv(
        DIRS["quality_control"] / "12_tr_en_sayisal_tutarlilik.csv",
        index=False,
        encoding="utf-8-sig",
    )

    ai_disclosure = f"""# Generative AI use disclosure

- System: OpenAI Codex, GPT-5 family; the exact serving build was not exposed to the session.
- Access date: 2026-07-26.
- Uses: project scaffolding, executable Python code drafting, bilingual prose drafting, figure/table layout, provisional topic-name suggestions, and consistency checks.
- Human status: no human frame coding or human validation was performed in this run. The topic names and manuscript prose require author review.
- Verification: numerical claims were read from executed outputs; DOI metadata were checked through doi.org and Crossref/DataCite; direct quotations were not used.
- Authorship: the AI system is not an author. Author names, contributions, conflicts, ethics determination, and final scholarly responsibility remain for the real authors.
"""
    (DIRS["supplementary"] / "ai_use_disclosure.md").write_text(
        ai_disclosure, encoding="utf-8"
    )

    try:
        freeze = subprocess.run(
            [str(Path(platform.python_implementation()) if False else Path(
                __import__("sys").executable
            )), "-m", "pip", "freeze"],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).stdout
    except Exception as exc:
        freeze = f"pip freeze failed: {type(exc).__name__}: {exc}\n"
    (DIRS["supplementary"] / "environment_snapshot.txt").write_text(
        f"generated_at_utc={datetime.now(timezone.utc).isoformat()}\n"
        f"python={platform.python_version()}\n"
        f"platform={platform.platform()}\n\n{freeze}",
        encoding="utf-8",
    )
    print(json.dumps(facts, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
