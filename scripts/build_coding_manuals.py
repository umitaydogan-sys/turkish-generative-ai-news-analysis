from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import DIRS, SEED


FONT_DIR = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "arialbd.ttf")))


def footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Arial", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(2 * cm, 1.1 * cm, "JAIDA GenAI news framing project")
    canvas.drawRightString(19 * cm, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


def build(language: str) -> None:
    en = language == "en"
    output = DIRS["supplementary"] / f"coding_manual_{language}.pdf"
    schema = pd.read_csv(DIRS["sources"] / "frame_schema.csv").fillna("")
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "ManualTitle",
        parent=styles["Title"],
        fontName="Arial-Bold",
        fontSize=17,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1F4E79"),
        spaceAfter=14,
    )
    heading = ParagraphStyle(
        "ManualHeading",
        parent=styles["Heading2"],
        fontName="Arial-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1F4E79"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "ManualBody",
        parent=styles["BodyText"],
        fontName="Arial",
        fontSize=9.5,
        leading=13,
        alignment=TA_JUSTIFY,
        spaceAfter=6,
    )
    small = ParagraphStyle(
        "ManualSmall",
        parent=body,
        fontSize=8.3,
        leading=10.5,
        spaceAfter=3,
    )
    warning = ParagraphStyle(
        "ManualWarning",
        parent=body,
        fontName="Arial-Bold",
        borderColor=colors.HexColor("#A61C00"),
        borderWidth=0.8,
        borderPadding=8,
        backColor=colors.HexColor("#FCE8E6"),
        textColor=colors.HexColor("#7A1700"),
        spaceAfter=10,
    )
    doc = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=(
            "Communication Frame Coding Manual"
            if en
            else "İletişimsel Çerçeve Kodlama Kılavuzu"
        ),
    )
    story = []
    story.append(
        Paragraph(
            (
                "Communication Frame Coding Manual"
                if en
                else "İletişimsel Çerçeve Kodlama Kılavuzu"
            ),
            title,
        )
    )
    story.append(
        Paragraph(
            (
                "Version 1.0 - prepared "
                + date.today().isoformat()
                + f" - sampling seed {SEED}"
            ),
            small,
        )
    )
    story.append(
        Paragraph(
            (
                "STATUS: This manual defines the planned human-coding protocol. "
                "No record in the current analytical package has been coded or "
                "validated by a human. Existing frame labels are deterministic "
                "weak-supervision outputs and must not be treated as gold labels."
                if en
                else
                "STATÜ: Bu kılavuz planlanan insan kodlama protokolünü tanımlar. "
                "Mevcut analiz paketindeki hiçbir kayıt bir insan tarafından "
                "kodlanmamış veya doğrulanmamıştır. Var olan çerçeve etiketleri "
                "deterministik zayıf denetim çıktılarıdır ve altın etiket "
                "olarak değerlendirilmemelidir."
            ),
            warning,
        )
    )
    story.append(Paragraph("1. Purpose and unit of analysis" if en else "1. Amaç ve analiz birimi", heading))
    story.append(
        Paragraph(
            (
                "The coding unit is one news headline together with publisher and "
                "date metadata. If an authorized full text is available to the "
                "coder, it may be consulted to resolve ambiguity, but the same "
                "information window must be used consistently for every coded "
                "record. Assign one dominant frame. Use Other or mixed only after "
                "checking all substantive categories."
                if en
                else
                "Kodlama birimi, yayıncı ve tarih üstverisiyle birlikte tek bir "
                "haber başlığıdır. Kodlayıcının erişim yetkisi bulunan tam metin "
                "belirsizliği gidermek için incelenebilir; ancak kodlanan her "
                "kayıtta aynı bilgi penceresi tutarlı biçimde kullanılmalıdır. "
                "Bir baskın çerçeve atanır. Diğer veya karma kategorisi yalnızca "
                "tüm içeriksel kategoriler denetlendikten sonra seçilir."
            ),
            body,
        )
    )
    story.append(Paragraph("2. General decision procedure" if en else "2. Genel karar süreci", heading))
    steps = (
        [
            "Read the complete headline without removing brand or actor names.",
            "Identify the central problem definition, causal emphasis, evaluation, or proposed response.",
            "Compare the item with every category's inclusion and exclusion criteria.",
            "Choose the single dominant frame; record ambiguity in coder notes.",
            "Do not infer a frame from a keyword alone.",
            "Mark the record for adjudication when two categories remain equally plausible.",
        ]
        if en
        else [
            "Başlığın tamamını marka veya aktör adlarını çıkarmadan oku.",
            "Merkezî sorun tanımını, nedensel vurguyu, değerlendirmeyi veya önerilen tepkiyi belirle.",
            "Kaydı her kategorinin dâhil etme ve dışlama ölçütleriyle karşılaştır.",
            "Tek baskın çerçeveyi seç; belirsizliği kodlayıcı notuna yaz.",
            "Yalnızca bir anahtar sözcükten hareketle çerçeve çıkarımı yapma.",
            "İki kategori eşit ölçüde olasıysa kaydı uzlaştırma için işaretle.",
        ]
    )
    for number, step in enumerate(steps, 1):
        story.append(Paragraph(f"{number}. {step}", body))
    story.append(Paragraph("3. Frame categories" if en else "3. Çerçeve kategorileri", heading))
    for index, row in schema.iterrows():
        frame = row["frame_label_en" if en else "frame_label_tr"]
        story.append(Paragraph(f"3.{index + 1}. {frame}", heading))
        fields = (
            [
                ("Concept", row["concept_en"]),
                ("Include when", row["include_en"]),
                ("Exclude when", row["exclude_en"]),
                ("Positive illustration", row["positive_example_en"]),
                ("Boundary illustration", row["boundary_example_en"]),
                ("Distinction", row["distinction_en"]),
            ]
            if en
            else [
                ("Kavramsal tanım", row["concept_tr"]),
                ("Dâhil etme", row["include_tr"]),
                ("Dışlama", row["exclude_tr"]),
                ("Olumlu örnek", row["positive_example_tr"]),
                ("Sınır örneği", row["boundary_example_tr"]),
                ("Ayrım ölçütü", row["distinction_tr"]),
            ]
        )
        table_data = [
            [
                Paragraph(f"<b>{label}</b>", small),
                Paragraph(str(value), small),
            ]
            for label, value in fields
        ]
        table = Table(table_data, colWidths=[3.6 * cm, 12.5 * cm], repeatRows=0)
        table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), "Arial"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#D9EAF7")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#777777")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 5))
    story.append(PageBreak())
    story.append(Paragraph("4. Reliability and adjudication protocol" if en else "4. Güvenilirlik ve uzlaştırma protokolü", heading))
    story.append(
        Paragraph(
            (
                "Preferred protocol: two independent human coders label at least "
                "20% of the 180-record form without seeing the weak labels. Report "
                "the exact overlap, raw agreement, and Cohen's kappa or "
                "Krippendorff's alpha with uncertainty where feasible. Discuss "
                "disagreements only after independent coding, revise the manual if "
                "needed, and preserve both pre-adjudication labels. If only one "
                "human coder is available, report a single-coder design and conduct "
                "a real time-separated recoding check; do not fabricate reliability."
                if en
                else
                "Tercih edilen protokol: İki bağımsız insan kodlayıcı, 180 kayıtlık "
                "formun en az %20'sini zayıf etiketleri görmeden kodlar. Tam örtüşme "
                "sayısı, ham uyum ve uygulanabiliyorsa belirsizliğiyle Cohen kappa "
                "veya Krippendorff alfa raporlanır. Uyuşmazlıklar yalnızca bağımsız "
                "kodlama tamamlandıktan sonra görüşülür; gerekirse kılavuz revize "
                "edilir ve uzlaştırma öncesi iki etiket de saklanır. Yalnızca tek "
                "insan kodlayıcı varsa tek kodlayıcılı tasarım raporlanır ve gerçek "
                "zaman aralıklı yeniden kodlama yapılır; güvenilirlik uydurulmaz."
            ),
            body,
        )
    )
    story.append(Paragraph("5. Required coding fields" if en else "5. Zorunlu kodlama alanları", heading))
    field_rows = (
        [
            ["record_id", "Immutable identifier supplied in the coding form"],
            ["human_frame_label", "One permitted frame code"],
            ["human_coder_notes", "Short rationale and ambiguity note"],
            ["human_review_status", "coded / uncertain / adjudication required"],
            ["coder_id", "Pseudonymous stable coder identifier"],
            ["coded_at", "ISO 8601 date"],
        ]
        if en
        else [
            ["record_id", "Kodlama formundaki değişmez tanımlayıcı"],
            ["human_frame_label", "İzin verilen tek çerçeve kodu"],
            ["human_coder_notes", "Kısa gerekçe ve belirsizlik notu"],
            ["human_review_status", "kodlandı / belirsiz / uzlaştırma gerekli"],
            ["coder_id", "Takma adlı sabit kodlayıcı tanımlayıcısı"],
            ["coded_at", "ISO 8601 tarih"],
        ]
    )
    fields_table = Table(field_rows, colWidths=[5 * cm, 11.1 * cm])
    fields_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Arial"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#777777")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#D9EAF7")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(fields_table)
    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            (
                "All examples in this manual are explicitly constructed "
                "illustrations; they are not presented as corpus records."
                if en
                else
                "Bu kılavuzdaki tüm örnekler açıkça kurgu örneklerdir; korpus "
                "kaydı olarak sunulmamaktadır."
            ),
            warning,
        )
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"created={output}")


def main() -> None:
    build("en")
    build("tr")


if __name__ == "__main__":
    main()
