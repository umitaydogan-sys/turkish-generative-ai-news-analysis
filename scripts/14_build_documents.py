from __future__ import annotations

import argparse
import html
import json
import re
from copy import deepcopy
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from config import DIRS


TEMPLATE = DIRS["templates"] / "JAIDA_official_template.docx"
TITLE_EN = (
    "Framing Generative Artificial Intelligence in Turkish Digital News: "
    "An Exploratory Natural Language Processing Study Based on BERTopic and BERTurk"
)
TITLE_TR = (
    "Türkiye'de Dijital Haberlerde Üretken Yapay Zekânın Çerçevelenmesi: "
    "BERTopic ve BERTurk Temelli Keşifsel Bir Doğal Dil İşleme Araştırması"
)

REFERENCE_ORDER = [
    1, 2, 4, 5, 9, 10, 11, 14, 27, 28, 31, 39, 40, 26, 32, 42,
    35, 36, 37, 13, 15, 16, 17, 19, 20, 18, 21, 22, 38, 23,
]

MODEL_DISPLAY = {
    "majority_class": "Majority class",
    "tfidf_logistic_regression": "TF-IDF + logistic regression",
    "tfidf_linear_svm": "TF-IDF + linear SVM",
    "BERTurk_frozen_encoder_logistic_probe": (
        "Frozen DistilBERTurk + logistic probe"
    ),
}


def fact_data() -> dict:
    return json.loads(
        (DIRS["results"] / "analysis_facts.json").read_text(encoding="utf-8")
    )


def paragraph(text: str) -> dict:
    return {"type": "paragraph", "text": text}


def heading(text: str, level: int = 1) -> dict:
    return {"type": "heading", "text": text, "level": level}


def table_block(
    caption: str,
    frame: pd.DataFrame,
    widths=None,
    page_break_before: bool = False,
) -> dict:
    return {
        "type": "table",
        "caption": caption,
        "data": frame,
        "widths": widths,
        "page_break_before": page_break_before,
    }


def figure_block(caption: str, filename: str, width_cm: float) -> dict:
    return {
        "type": "figure",
        "caption": caption,
        "filename": filename,
        "width_cm": width_cm,
    }


def english_blocks(f: dict) -> tuple[str, list[dict]]:
    abstract = (
        "This study examines how generative artificial intelligence became visible "
        "in Turkish digital-news discovery results between 1 January 2023 and "
        "31 December 2025. After screening 3,539 records found through Google News "
        "RSS, the study retained 1,913 unique Turkish headlines. Topic modeling "
        "revealed 19 recurring areas of attention and 226 headlines that did not "
        "fit a larger cluster (11.8%). News coverage was concentrated most strongly "
        "around Google Gemini releases and its ecosystem (17.9%), followed by "
        "guides to using ChatGPT and its features (11.3%) and stories about voice "
        "or social interaction with AI (10.4%). The overall topic structure remained "
        "highly similar when the clustering settings were changed modestly "
        "(adjusted Rand index=0.963). These findings suggest that generative AI was "
        "made familiar largely through branded products, practical instructions, "
        "and increasingly human-like forms of interaction, while law, work, culture, "
        "cost, and Turkish-language development formed smaller but distinct agendas. "
        "The planned communication-frame analysis could not be completed because no "
        "human-coded headlines were available. Automated experiments using 900 "
        "rule-labeled headlines were therefore retained only as technical checks; "
        "their model scores do not demonstrate valid recognition of journalistic "
        "frames. The study offers a transparent account of dataset construction, a "
        "stable map of the discovered news agenda, and a clear human-validation "
        "procedure for completing the frame analysis."
    )
    blocks = [
        heading("1. Introduction"),
        paragraph(
            "Generative artificial intelligence became a recurrent object of "
            "journalistic attention after the public diffusion of conversational "
            "and image-generating systems. News coverage does more than register "
            "technical events: it selects problems, actors, consequences, and "
            "possible responses. Framing research describes this selection as a "
            "process that makes some aspects of an issue more salient, while "
            "media-effects and agenda-setting research explains why visibility "
            "and interpretive emphasis matter for public understanding [1]-[4]. "
            "For generative AI, this interpretive work is consequential because "
            "the technology is simultaneously presented as a product, workplace "
            "infrastructure, cultural agent, educational tool, security threat, "
            "and object of regulation."
        ),
        paragraph(
            "For communication research, the central issue is therefore not only "
            "whether a system is technically new, but how journalism makes that "
            "novelty socially intelligible. A headline that presents AI as a useful "
            "assistant invites a different relationship than one that foregrounds "
            "job loss, deception, copyright, or public responsibility. Repetition "
            "matters as well. When a small number of product names repeatedly stand "
            "in for the wider field, readers may encounter generative AI primarily "
            "through the vocabulary and release calendars of technology companies."
        ),
        paragraph(
            "Computational communication offers tools for observing this rapidly "
            "changing discourse at scale, but scale does not remove the validity "
            "problem. Text-as-data research cautions that preprocessing, sampling, "
            "classification, and interpretation remain theoretically consequential "
            "[5]. Reviews of computational toolkits emphasize reproducibility and "
            "measurement transparency [6], while communication-methods scholarship "
            "warns against treating model outputs as direct equivalents of social "
            "scientific constructs [7], [8]. This distinction is central here: an "
            "unsupervised topic is a recurrent lexical-semantic pattern, whereas a "
            "communication frame is a theory-guided interpretation that normally "
            "requires validated human judgments."
        ),
        paragraph(
            "The project originally posed six questions about topics, frames, "
            "variation across time and publishers, topic-frame relations, model "
            "comparison, and explainability. The data support a defensible answer "
            "to RQ1 at headline level. RQ2-RQ4 remain unanswered because there are "
            "zero human-coded frames. RQ5 and RQ6 are retained only as development "
            "diagnostics against explicitly provisional weak labels. This revision "
            "prevents algorithmically generated categories from being reported as "
            "human content analysis and turns a missing resource - human validation "
            "- into a documented boundary of inference."
        ),
        paragraph(
            "Türkiye offers a particularly revealing setting for this inquiry. "
            "Global product announcements circulate alongside questions about "
            "Turkish-language capability, education, cultural production, work, "
            "and technological dependence. Headlines are only the first layer of "
            "these stories, but they are an important one: in feeds, search results, "
            "and mobile notifications, the headline is often the first and sometimes "
            "the only interpretive cue a reader encounters."
        ),
        figure_block(
            "Figure 1. Research workflow and validation boundary.",
            "figure_1_workflow_en.png",
            16.2,
        ),
        heading("2. Related Work and Theoretical Background"),
        heading("2.1. Framing generative artificial intelligence", 2),
        paragraph(
            "Existing AI-news research demonstrates that emerging technologies "
            "can be organized through innovation, benefit, risk, responsibility, "
            "and social-consequence narratives. Studies of American newspapers "
            "and broader automation discourse establish AI framing as a distinct "
            "empirical problem [9], [10]. Sentiment-oriented work shows why tone "
            "should not be equated with framing [11], and a twelve-country study "
            "extends the comparison across media systems [12]. For Türkiye, prior "
            "research has specifically examined prospect and challenge discourses "
            "in AI news [13]. The present collection begins in 2023 and therefore "
            "captures the period in which branded generative systems, rather than "
            "AI in general, became prominent discovery terms."
        ),
        paragraph(
            "Framing is especially useful here because technologies do not arrive "
            "in public life with a self-evident meaning. Journalists must decide "
            "whether a development is primarily a scientific breakthrough, a "
            "consumer product, a commercial strategy, a threat, or a matter for "
            "collective decision. Those choices direct attention toward particular "
            "causes and consequences. A story centered on speed or accuracy, for "
            "example, creates a different field of relevance from one centered on "
            "copyright, employment, discrimination, or democratic accountability."
        ),
        paragraph(
            "The familiar opposition between promise and anxiety captures part of "
            "this discourse but can also simplify it too quickly. The same headline "
            "may celebrate a new capability while implying dependence on a platform; "
            "a report about workplace efficiency may raise questions about control "
            "without using explicitly negative language. Frames are therefore not "
            "synonyms for positive and negative tone. They are broader organizing "
            "principles through which an event is defined, evaluated, and connected "
            "to possible action [1], [11], [17]."
        ),
        paragraph(
            "Journalism scholarship also treats generative AI as a tool and an "
            "institutional pressure. Work on ChatGPT and media education [14], the "
            "relationship between AI and journalism [15], and systematic reviews "
            "of opportunities and challenges [16] describe a field in which "
            "production practices, gatekeeping, professional authority, and "
            "accountability intersect. Recent theoretical and comparative frame "
            "work reinforces the need to connect technical classification with "
            "communication concepts rather than using topic labels as frames "
            "[17]-[19]."
        ),
        paragraph(
            "This double position complicates coverage. News organizations report "
            "on systems that may also be introduced into their own writing, editing, "
            "translation, recommendation, and audience workflows. As a result, "
            "journalism is simultaneously observer, potential user, economic actor, "
            "and institution under pressure. Questions about accuracy, transparency, "
            "professional identity, and editorial responsibility are not external "
            "side issues; they are part of the conditions under which AI becomes "
            "newsworthy [14]-[16]."
        ),
        paragraph(
            "Product-centered coverage adds another tension. Release announcements "
            "provide clear events, recognizable actors, and searchable names, which "
            "fit the rhythms of digital publishing. Yet this convenience can make "
            "corporate calendars disproportionately influential in defining when AI "
            "deserves attention. A stream of feature stories may normalize the "
            "technology through repetition even when no article explicitly argues "
            "that adoption is inevitable. Visibility itself can thus carry cultural "
            "consequences alongside the evaluative language of individual stories."
        ),
        heading("2.2. Computational analysis and Turkish NLP", 2),
        paragraph(
            "Automated news classification can support large-scale analysis when "
            "training and test boundaries, class imbalance, and error patterns are "
            "reported [20]. BERTopic combines transformer-based document embeddings "
            "with dimension reduction, density clustering, and class-based TF-IDF "
            "representations [21]. UMAP [22] and HDBSCAN [23] make the resulting "
            "solution sensitive to neighborhood and density assumptions, so a "
            "second parameterization is necessary as a stability check. Sentence-"
            "BERT and multilingual knowledge distillation support semantically "
            "oriented representations across languages [24], [25]."
        ),
        paragraph(
            "Unsupervised models are valuable in this setting because they can reveal "
            "recurrent associations without requiring researchers to decide every "
            "category in advance. They can show, for instance, whether product "
            "launches, education, law, or cultural production form recognizable "
            "neighborhoods among the analyzed headlines. Their openness is also a limitation: the "
            "model groups texts by representational similarity, while the researcher "
            "still supplies the socially meaningful description. Topic modeling is "
            "therefore best treated as a map for interpretation, not an automatic "
            "interpretation of the map [5]-[8], [21]."
        ),
        paragraph(
            "For supervised diagnostics, the study compares sparse lexical models "
            "with a Turkish transformer. BERT introduced contextual bidirectional "
            "representations [26], DistilBERT compressed that architecture [27], "
            "and BERTurk supplied Turkish-specific pretrained models [28]. A frozen "
            "encoder is computationally economical but should not be described as "
            "end-to-end fine-tuning. Explainability likewise requires modest claims: "
            "post-hoc text explanations have method-dependent limitations [29], and "
            "local linear explanations are diagnostic rather than causal accounts "
            "of model reasoning [30]."
        ),
        paragraph(
            "Turkish news text makes this distinction particularly important. "
            "Turkish is morphologically productive, so related meanings may appear "
            "through many surface forms, while product names and English technical "
            "terms often remain unchanged inside otherwise Turkish sentences. "
            "Semantic representations may connect some of these variations, whereas "
            "lexical models can retain the transparency of directly observed words. "
            "The comparison is consequently not a contest between an old and a new "
            "method, but a test of what each representation can recover from this "
            "specific, short-text setting."
        ),
        paragraph(
            "Headlines intensify the challenge. They compress actors and actions into "
            "very little space, frequently omit background, and favor novelty or "
            "conflict. The same economy that makes headlines influential in digital "
            "news also limits the evidence available to a classifier. A model can "
            "recognize that two titles mention a similar product or practice without "
            "knowing whether the full articles endorse, criticize, or merely describe "
            "it. This is one reason the present study separates topic discovery from "
            "validated frame analysis."
        ),
        heading("2.3. Research gap and contribution", 2),
        paragraph(
            "The contribution is threefold. First, it provides a dated and auditable "
            "headline collection for Turkish generative-AI news discovery. Second, it "
            "maps recurrent topics with a stability check rather than selecting a "
            "convenient topic count after inspecting results. Third, it demonstrates "
            "a validation-first reporting strategy: provisional frame rules, model "
            "scores, and feature weights are released as development artifacts, "
            "while substantive frame frequencies are withheld until human coding "
            "is completed."
        ),
        paragraph(
            "The empirical gap is not simply the absence of another large dataset. "
            "What is missing is a study design that keeps discovery, measurement, "
            "and interpretation visibly separate. Search indexes shape what can be "
            "found; preprocessing shapes what remains; topic models shape which "
            "similarities become visible; and coding decisions shape which "
            "communication claims can finally be defended. Reporting these stages "
            "as one seamless act of automated analysis would conceal the points at "
            "which scholarly judgment enters the process."
        ),
        paragraph(
            "The Turkish case also broadens a literature often organized around "
            "English-language systems and internationally dominant outlets. Global "
            "brands remain central, but they coexist with questions of Turkish "
            "language support, locally developed models, national institutions, and "
            "the translation of imported technologies into local cultural contexts. "
            "The study does not assume that these themes amount to a distinct "
            "national frame. It asks first how they become visible in the discovered "
            "agenda and leaves evaluative comparison to validated coding."
        ),
        heading("2.4. From visibility to everyday meaning", 2),
        paragraph(
            "The literature reviewed above suggests a layered way of reading AI "
            "news. At the first layer is visibility: which companies, systems, and "
            "events repeatedly enter the headline stream. At the second is topical "
            "association: whether AI appears beside work, education, law, creativity, "
            "health, entertainment, or security. At the third is framing: how a "
            "story defines the problem, distributes responsibility, evaluates "
            "consequences, and implies a remedy. Computational topic analysis can "
            "inform the first two layers; the third requires a stronger validation "
            "bridge to communication theory."
        ),
        paragraph(
            "This layered account also clarifies how a technology becomes ordinary. "
            "Domestication need not occur through a single persuasive message. It "
            "can emerge from repeated practical encounters: a guide to a chatbot, "
            "a new voice function, a comparison between subscriptions, or an "
            "integration into an already familiar service. Such headlines position "
            "AI as something to try, manage, purchase, or troubleshoot. Stories of "
            "harm, regulation, labor, and cultural conflict interrupt that movement "
            "by asking who benefits, who bears the cost, and who should decide."
        ),
        paragraph(
            "Accordingly, the present analysis approaches the dataset as a record of "
            "public mediation rather than a direct measure of public opinion. It "
            "does not show what readers believed or how journalists privately "
            "understood AI. It shows which recurring packages of actors, products, "
            "practices, and concerns were made discoverable through headlines. This "
            "more modest object remains theoretically useful because discoverability "
            "is one of the conditions under which public meaning can be formed."
        ),
        heading("2.5. Interpretive expectations", 2),
        paragraph(
            "The literature does not justify a fixed prediction about which Turkish "
            "frame must dominate, especially without a comparable probability sample. "
            "It does, however, support several interpretive expectations for the topic "
            "map. First, the prominence of named systems should make product cycles "
            "highly visible. Digital news has a ready supply of events whenever a "
            "model is launched, renamed, connected to another service, or given a new "
            "function. Such recurrence should generate coherent clusters even when "
            "the evaluative stance of individual stories differs."
        ),
        paragraph(
            "Second, practical-use discourse should sit near product discourse but "
            "remain analytically distinguishable. A launch story announces that a "
            "capability exists; a guide or comparison translates that capability into "
            "a choice for the reader. The latter speaks through verbs of trying, "
            "using, creating, asking, listening, or paying. If these stories form "
            "substantial clusters, the finding would indicate that journalism "
            "participates not only in the visibility of AI but also in its practical "
            "incorporation into everyday routines."
        ),
        paragraph(
            "Third, the innovation agenda should coexist with countervailing topics "
            "rather than replacing them. Earlier studies show that AI news can carry "
            "benefit, risk, responsibility, economic, and cultural narratives at the "
            "same time [9]-[13], [17]-[19]. Legal disputes, misinformation, labor "
            "concerns, service failures, and regulation may occupy smaller shares "
            "while still performing an important discursive role: they interrupt the "
            "idea that technical capability alone determines social desirability."
        ),
        paragraph(
            "Fourth, localization should appear as more than translation of product "
            "names. Turkish-language models, institutional initiatives, and questions "
            "of linguistic performance can connect AI to national capacity and "
            "cultural participation. Yet their presence should not automatically be "
            "read as technological sovereignty or public approval. The topic model "
            "can establish that localization is a recurring subject; only close "
            "reading and human coding can establish how that subject is evaluated."
        ),
        paragraph(
            "These expectations guide interpretation without functioning as formal "
            "hypotheses. They provide a conversation between theory and exploratory "
            "evidence: the model can surprise the researcher, but the resulting "
            "clusters are not interpreted in a conceptual vacuum. This balance is "
            "important for an emerging object whose vocabulary, products, and public "
            "controversies changed during the period itself."
        ),
        paragraph(
            "Time also changes the meaning of visibility. A system that appears as "
            "an unfamiliar breakthrough in early coverage may later return as a "
            "routine feature, workplace option, subscription tier, or source of "
            "service disruption. The same brand name can therefore participate in "
            "different public stories as the surrounding practices develop. A "
            "three-year topic map should be read as a record of this moving "
            "relationship, not as a timeless taxonomy of AI discourse."
        ),
        paragraph(
            "Nor does repeated visibility demonstrate media effects by itself. The "
            "dataset cannot establish whether readers adopted, resisted, trusted, or "
            "feared the systems they encountered. What it can establish is the "
            "symbolic environment made available for such responses: which names "
            "became familiar, which uses were repeatedly explained, and which "
            "controversies remained attached to the technology. Audience research "
            "would be needed to connect this environment to interpretation or "
            "behavior [3], [4]."
        ),
        paragraph(
            "News genre provides a further bridge between topic and meaning. A brief "
            "announcement, an explanatory feature, a consumer comparison, and an "
            "investigative account may mention the same model while inviting "
            "different kinds of attention. Announcements privilege immediacy; guides "
            "privilege usability; comparisons turn capabilities into market choices; "
            "and accountability stories reconnect products to institutions and "
            "consequences. Headline-level clustering cannot identify genre perfectly, "
            "but recurrent verbs and formulations can make these orientations visible."
        ),
        paragraph(
            "This point also raises the question of source power. Technology firms "
            "supply names, demonstrations, benchmarks, and release events that can be "
            "readily converted into news. Civil-society groups, workers, educators, "
            "artists, and affected communities may enter through less predictable "
            "events and vocabulary. A product-heavy agenda should therefore be "
            "interpreted not only as audience interest, but also as a possible trace "
            "of unequal capacities to generate regular, indexable news occasions."
        ),
        paragraph(
            "The Turkish setting makes the relation between global circulation and "
            "local interpretation especially visible. International announcements "
            "can be rapidly reproduced, translated, or adapted, while local debates "
            "may develop around language quality, institutional readiness, education, "
            "employment, and cultural representation. The analytical task is not to "
            "treat global and local as separate containers, but to examine how they "
            "meet within the same discoverable agenda."
        ),
        heading("3. Methodology"),
        heading("3.1. Research design and questions", 2),
        paragraph(
            "The design combines descriptive dataset construction, unsupervised "
            "topic modeling, and a provisional supervised-learning protocol. RQ1 "
            "asks which topic clusters characterize the discovered headlines. RQ2 asks "
            "which communication frames occur most often; RQ3 asks whether their "
            "distribution varies by publisher or period; RQ4 asks how topics and "
            "human-defined frames relate; RQ5 compares traditional models with a "
            "BERTurk-based model; and RQ6 examines influential lexical or semantic "
            "patterns. Only RQ1 is answered substantively. RQ2-RQ4 are deferred, "
            "and RQ5-RQ6 are labeled diagnostic."
        ),
        paragraph(
            "The sequence of the design matters. Dataset construction comes first "
            "because no model can repair a discovery process whose limits are "
            "unknown. Topic modeling comes second because it offers an exploratory "
            "view of the agenda without pretending that the theoretically defined "
            "frames have already been observed. Supervised diagnostics come last "
            "and remain provisional because their present targets were produced by "
            "rules rather than people. Each stage therefore answers a different "
            "kind of question and carries a different level of evidential authority."
        ),
        paragraph(
            "This ordering also prevents performance scores from dominating the "
            "research story. A higher score is meaningful only in relation to the "
            "target being predicted. Agreement with a dictionary can demonstrate "
            "that code, splits, and evaluation routines function as intended, but "
            "it cannot show that the categories correspond to journalistic meaning. "
            "The design treats construct validity as prior to model optimization, "
            "consistent with validation-centered computational communication "
            "research [5]-[8]."
        ),
        heading("3.2. Data sources and dataset construction", 2),
        paragraph(
            "The target period was 2023-01-01 through 2025-12-31. Search families "
            "covered ChatGPT; Turkish and English variants of generative AI; Gemini "
            "or Copilot with an AI context; and large language model or LLM terms. "
            "The GDELT DOC 2.0 API [31] was probed first, but the live endpoint "
            "returned HTTP 429 and requested slower access. No GDELT records were "
            "therefore claimed. Google News RSS [32] was used as a discovery index "
            "through 144 month-by-query requests. Its results are not a complete or "
            "probability sample of Turkish news. Query URLs, UTC retrieval times, "
            "HTTP status, and returned counts are preserved."
        ),
        paragraph(
            "The period begins in 2023 because the public diffusion of ChatGPT and "
            "competing generative systems changed both the vocabulary and tempo of "
            "AI news. The three-year window is long enough to include early novelty, "
            "subsequent product competition, and expanding discussions of use and "
            "governance, while remaining short enough for the discovery strategy to "
            "be documented consistently. Month-by-query retrieval was chosen so "
            "that a single high-volume period would not silently crowd out earlier "
            "results."
        ),
        paragraph(
            "Google News RSS should be understood as an entry point into a changing "
            "information environment rather than a transparent archive. Ranking, "
            "availability, publisher participation, and later deletion can all affect "
            "what appears. For that reason, the term discovery-based headline collection is used "
            "throughout. It names exactly what was collected without extending the "
            "claim to all Turkish journalism. The preserved query log allows later "
            "researchers to inspect this boundary instead of treating platform "
            "selection as an invisible technical detail."
        ),
        paragraph(
            "The pipeline discovered 3,539 records. Date validation retained all "
            "3,539; probabilistic Turkish-language screening retained 3,491; "
            "explicit generative-AI relevance retained 2,066; and exact or near-"
            "title deduplication removed 153, leaving 1,913 headlines. A separate "
            "stratified URL-resolution attempt sampled 360 items (120 per year); "
            "348 yielded locally extracted full text. Copyrighted full text is not "
            "included in the distributable dataset."
        ),
        table_block(
            "Table 1. Dataset construction and inclusion process.",
            pd.read_csv(
                DIRS["tables"] / "table_1_corpus_construction.csv"
            ).rename(
                columns={
                    "stage": "Stage",
                    "records_entering_or_discovered": "Entering",
                    "records_excluded_at_stage": "Excluded",
                    "exclusion_reason": "Reason",
                    "records_remaining": "Remaining",
                }
            ),
            page_break_before=True,
        ),
        heading("3.3. Cleaning, deduplication, and sampling", 2),
        paragraph(
            "Titles were HTML-decoded, normalized to Unicode NFC, stripped of "
            "invisible directional characters, and whitespace-normalized without "
            "removing Turkish characters, organizations, brands, or people. URLs "
            "were normalized by removing common tracking parameters. Relevance "
            "required an explicit generative-model, brand, or large-language-model "
            "signal in the headline. Language screening combined Turkish "
            "orthographic/function-word evidence with a seeded language detector."
        ),
        paragraph(
            "Cleaning was deliberately conservative. Removing every foreign word, "
            "brand, organization, or personal name might produce a visually tidier "
            "dataset, but it would erase actors that organize technology news. "
            "Likewise, aggressive stemming could merge distinct Turkish forms in "
            "ways that are hard to explain to readers. The objective was not to make "
            "headlines linguistically uniform; it was to remove encoding and tracking "
            "noise while preserving the vocabulary through which the issue appeared "
            "in public."
        ),
        paragraph(
            "Deduplication first grouped identical canonical titles. It then used "
            "character 3-5-gram TF-IDF nearest neighbors; titles with cosine distance "
            "at most 0.055 and publication dates within fourteen days were joined "
            "by a union-find structure. One item per component was retained. For "
            "the provisional frame protocol, 900 headlines were sampled by year-"
            "quarter strata using seed 20260726 and split 630/135/135 into train, "
            "validation, and test partitions."
        ),
        paragraph(
            "Near-duplicate removal is especially consequential in news data because "
            "agency material and lightly edited headlines can make one event appear "
            "more prominent than it is. At the same time, overly broad matching can "
            "erase genuinely different editorial choices. The conservative distance "
            "threshold and fourteen-day window were used to balance those risks. "
            "The exclusion log retains removed-to-kept links so that the effect of "
            "this decision can be audited rather than accepted on trust."
        ),
        paragraph(
            "The separate 360-item URL-resolution sample served a different purpose. "
            "It tested whether discovered links could still lead to locally "
            "extractable article text across all three years. Its 348 successful "
            "resolutions show that most sampled links remained usable at collection "
            "time, but the main analytical unit stayed the headline. This choice "
            "keeps the study aligned with what was collected consistently across the "
            "full dataset and avoids mixing complete and incomplete article bodies."
        ),
        heading("3.4. Frame coding procedure and validity boundary", 2),
        paragraph(
            "The coding manual defines ten mutually exclusive dominant-frame "
            "categories: technological innovation; economic opportunity; work and "
            "employment; education; ethics and rights; security and misinformation; "
            "regulation and governance; culture and creativity; science and health; "
            "and other or mixed. Each category specifies conceptual, inclusion, "
            "exclusion, boundary, and distinction rules. However, no human performed "
            "the coding. The 180-record human-coding form remains blank, no second "
            "coder exists, and no reliability coefficient is reported."
        ),
        paragraph(
            "A dominant-frame scheme asks coders to identify the principal way a "
            "headline organizes meaning when several themes are possible. This is "
            "not a mechanical keyword task. A reference to a company can be part of "
            "an innovation, economic, labor, regulatory, or ethical account depending "
            "on what is presented as the central issue. The manual therefore includes "
            "boundary rules and contrasts between neighboring categories, not only "
            "short definitions."
        ),
        paragraph(
            "A deterministic lexicon produced weak labels for pipeline testing. "
            "These labels encode the same words later available to TF-IDF models, "
            "creating a circular development target. Consequently, weak-label "
            "frequencies, year comparisons, class-level metrics, and feature weights "
            "must not be interpreted as evidence about actual journalistic frames. "
            "A valid continuation requires at least one real human coder and "
            "preferably two independent coders for at least 20% of the 180 records."
        ),
        paragraph(
            "The blank human-coding form is retained as evidence of work not yet "
            "completed, rather than filled with simulated judgments. In a valid next "
            "round, coders should first work independently, record uncertainty, and "
            "discuss disagreements only after an initial reliability estimate has "
            "been preserved. Agreement should be reported overall and by category "
            "where support permits. Adjudicated labels can then support training, "
            "but the final test set must remain untouched by model development."
        ),
        paragraph(
            "This boundary changes how the current results are written. Weak labels "
            "are useful for locating software errors, checking class imbalance, and "
            "testing whether the evaluation pipeline can run end to end. They are "
            "not a shortcut around interpretation. By stating that distinction "
            "before presenting model scores, the study places the meaning of the "
            "target ahead of the apparent sophistication of the classifier."
        ),
        heading("3.5. Topic modeling", 2),
        paragraph(
            "The document unit was the normalized headline. Embeddings were generated "
            "with the multilingual MiniLM sentence model and grouped with BERTopic's "
            "UMAP-HDBSCAN pipeline. The principal solution used a fixed random seed "
            "(20260726), a minimum cluster size of 19, and a documented Turkish stop "
            "list. These choices preserve words such as brands and organization "
            "names because they are part of the news agenda rather than removable "
            "noise. Complete embedding, reduction, clustering, and vectorization "
            "settings are reported in `supplementary/model_parameters.csv`."
        ),
        paragraph(
            "Topic names were assigned after joint inspection of keywords and three "
            "representative titles. Because that inspection was AI-assisted and not "
            "confirmed by a human author, the names remain provisional descriptors; "
            "topic identifiers, keywords, and representative titles are retained. "
            "A sensitivity model increased minimum cluster size from 19 to 29. "
            "Adjusted Rand index was computed only for records that were non-outliers "
            "in both solutions."
        ),
        paragraph(
            "In intuitive terms, the model first places headlines with similar "
            "semantic profiles near one another and then looks for dense regions in "
            "that space. It does not begin with a required number of topics, and it "
            "can leave isolated headlines as outliers. This is useful for a changing "
            "news agenda, where not every item belongs naturally to a large recurring "
            "theme. The outlier category is consequently treated as part of the "
            "result rather than as data to be forced into the nearest cluster."
        ),
        paragraph(
            "Naming came after clustering because labels such as product ecosystem, "
            "legal harm, or cultural production are interpretive summaries, not "
            "native outputs of the algorithm. Keywords show which terms distinguish "
            "a cluster, while representative titles show how those terms are used "
            "in context. Reading both reduces the risk of naming a topic from one "
            "striking word. Publishing the supporting material also lets readers "
            "disagree with a label without losing access to the underlying grouping."
        ),
        paragraph(
            "The sensitivity run asks a limited but important question: does a modest "
            "change in the minimum size required for a cluster substantially reorder "
            "the dataset? The high agreement found here supports confidence in the "
            "broad structure. It does not prove that the solution is uniquely correct. "
            "Different embedding models, query strategies, time windows, or full-text "
            "documents could still produce another defensible map."
        ),
        heading("3.6. Classification and evaluation", 2),
        paragraph(
            "Four diagnostics were fitted: majority class; TF-IDF with class-balanced "
            "logistic regression; TF-IDF with class-balanced linear SVM; and a "
            "logistic probe over frozen DistilBERTurk representations. All learned "
            "steps were confined to the training partition, and the transformer was "
            "not fine-tuned. Performance was examined on the held-out test set, with "
            "macro-F1 emphasized because rare categories should count alongside the "
            "largest class. Confidence intervals came from 1,000 seeded bootstrap "
            "resamples; the full evaluation settings are supplied separately."
        ),
        paragraph(
            "The majority baseline asks whether a model improves on simply choosing "
            "the largest category every time. Logistic regression and linear SVM "
            "represent transparent lexical approaches: both learn from weighted "
            "word patterns, but they draw decision boundaries differently. The "
            "DistilBERTurk probe asks whether pretrained contextual representations "
            "carry useful distinctions even when the encoder is held fixed. Together "
            "the models provide a graduated diagnostic rather than a claim that one "
            "architecture is universally best."
        ),
        paragraph(
            "Macro-F1 receives priority because accuracy can look acceptable when a "
            "model repeatedly predicts the dominant other-or-mixed category. Macro "
            "averaging gives each category equal weight and therefore makes failure "
            "on small classes visible. The confusion matrix adds a more concrete "
            "view by showing which categories are exchanged for one another. In the "
            "future human-labeled analysis, these errors should be read alongside "
            "the coding decisions that produced the categories."
        ),
        paragraph(
            "Explainability is used in the same diagnostic spirit. Positive lexical "
            "weights can reveal which words pushed a linear model toward a weak label, "
            "helping researchers detect circular rules or accidental shortcuts. They "
            "do not reveal an inner causal account of how a system understands a "
            "headline. The purpose is quality control and critical inspection, not "
            "a human-like narrative of machine reasoning [29], [30]."
        ),
        heading("3.7. Ethics and reproducibility", 2),
        paragraph(
            "The study uses public institutional and news metadata and collects no "
            "personal-user data. This does not by itself settle institutional ethics "
            "requirements; the authors must obtain or document the applicable "
            "institutional determination. Full texts may be copyrighted and are "
            "stored only in a local research file. The shared dataset contains "
            "headlines, dates, sources, URLs, hashes, and derived variables. Code, "
            "parameters, random seeds, exclusion logs, and environment versions are "
            "included in the reproducibility package."
        ),
        paragraph(
            "Reproducibility here means more than releasing a final spreadsheet. It "
            "requires a traceable path from query to inclusion, from cleaned title to "
            "cluster, and from provisional label to held-out prediction. Intermediate "
            "counts, exclusion reasons, hashes, parameters, environment versions, and "
            "random seeds are therefore retained. This record allows an independent "
            "reader to distinguish a difference caused by changing data availability "
            "from one caused by changing analytical choices."
        ),
        paragraph(
            "Ethical restraint also shapes the distributable package. Public "
            "availability does not remove copyright or contextual responsibilities. "
            "Locally extracted article bodies are not redistributed, personal-user "
            "data are outside the design, and institutional ethics status is not "
            "invented in the absence of author information. These decisions keep "
            "openness proportional to the evidence and permissions actually "
            "available."
        ),
        heading("3.8. Analytical and reporting strategy", 2),
        paragraph(
            "Analysis proceeded from description toward interpretation. Data-flow "
            "counts and time distributions were examined first to establish what the "
            "dataset contains. Topic prevalence, keywords, and representative titles "
            "were then read together, rather than allowing cluster size alone to "
            "determine importance. A large cluster demonstrates repeated visibility; "
            "a small cluster may nevertheless identify a socially significant issue "
            "such as legal responsibility, labor, or local-language development."
        ),
        paragraph(
            "Temporal counts were reported as discovery yield, not as an estimate of "
            "the total production of Turkish news. This wording is substantive rather "
            "than cosmetic. A rise can reflect more journalism, more indexed "
            "journalism, changing query fit, or a combination of these processes. "
            "The analysis therefore describes the observed trajectory and discusses "
            "plausible interpretations without assigning a single unobserved cause."
        ),
        paragraph(
            "Topic interpretation used a two-part reading. The first part asks what "
            "the cluster is about by consulting distinctive terms and representative "
            "headlines. The second asks what kind of public relationship it makes "
            "possible: encountering AI as a product, tool, companion, cost, threat, "
            "institutional project, or object of governance. This second reading is "
            "explicitly presented as communication-theoretical interpretation, not "
            "as another variable produced by BERTopic."
        ),
        paragraph(
            "The same discipline applies to absence. A small or missing cluster "
            "cannot prove that an issue was absent from Turkish public debate, because "
            "the queries and index define the observable field. Nor can outliers be "
            "treated as meaningless. Some may represent rare but important stories; "
            "others may be linguistically unusual or insufficiently similar to a "
            "larger group. The study reports their scale and avoids assigning them a "
            "single residual meaning."
        ),
        paragraph(
            "Model diagnostics are placed after the topic results so that they do not "
            "become the apparent centerpiece of a study whose valid empirical "
            "contribution is descriptive. Scores are accompanied by baselines, class "
            "imbalance, confidence intervals, and error patterns. More importantly, "
            "every table and figure using weak labels is named as provisional. This "
            "reporting order makes it difficult to detach a number from the conditions "
            "that give the number meaning."
        ),
        paragraph(
            "Finally, English and Turkish manuscripts were generated from the same "
            "analysis objects. Counts, percentages, model names, confidence intervals, "
            "and citation numbers were checked across versions. The prose is adapted "
            "to each language rather than translated word for word, but the boundary "
            "between observed results, interpretive inference, and unfinished human "
            "validation remains identical. This bilingual consistency is part of the "
            "research design because changes in wording should not silently change "
            "the strength of the claim."
        ),
        paragraph(
            "The six research questions were therefore matched to explicit stopping "
            "rules. RQ1 could proceed once the data flow, topic solution, and "
            "sensitivity analysis were documented. RQ2-RQ4 stop before substantive "
            "tables because the necessary human frame variable does not exist. "
            "RQ5-RQ6 proceed only far enough to test the technical pipeline and are "
            "marked diagnostic at every point. These rules reduce the temptation to "
            "turn available output into an answer to a different question."
        ),
        paragraph(
            "A qualitative audit accompanied the numerical topic summary. For each "
            "cluster, keywords were compared with representative and randomly "
            "selected titles to check whether the proposed name described more than "
            "a few conspicuous examples. Ambiguous clusters were given cautious "
            "descriptors, and the supporting titles were retained for author review. "
            "Because this audit was AI-assisted, it improves transparency but does "
            "not replace final human confirmation."
        ),
        paragraph(
            "The reporting strategy favors qualified verbs such as indicates, "
            "suggests, and can be read as when moving from a measured pattern to a "
            "communication interpretation. Stronger verbs are reserved for direct "
            "operations or counts: the pipeline discovered records, the filter "
            "excluded items, and the model produced clusters. This distinction makes "
            "uncertainty visible in the grammar of the article instead of confining "
            "it to a limitations paragraph."
        ),
        paragraph(
            "Choosing the headline as the common unit supports comparability across "
            "publishers and years. Article bodies differ greatly in availability, "
            "length, page design, and extraction quality, whereas every discovered "
            "record contains a title. The decision sacrifices contextual depth in "
            "exchange for a consistent field of observation. Rather than concealing "
            "that tradeoff, the study treats it as part of the object: it investigates "
            "the compact messages through which digital news first requests attention."
        ),
        paragraph(
            "Publisher information was retained as supplied by the discovery record "
            "and normalized cautiously. Outlet names can change, syndication can blur "
            "authorship, and the visible source may not identify the organization that "
            "originated a story. Source-level frame comparisons were therefore "
            "deferred with RQ3. The current source distribution is used only to "
            "describe breadth and concentration, not to rank outlets or attribute "
            "editorial positions."
        ),
        paragraph(
            "The complete workflow was designed to make later human validation an "
            "extension rather than a restart. The sampled coding form already carries "
            "stable record identifiers and strata; model pipelines accept replacement "
            "human labels; tables and figures are generated from shared analysis "
            "objects. Once coding and reliability requirements are met, the unanswered "
            "questions can be rerun without silently changing the dataset or rewriting "
            "the earlier methodological record."
        ),
        heading("4. Results"),
        heading("4.1. Descriptive characteristics of the dataset", 2),
        paragraph(
            "The final dataset contained 387 headlines from 2023 (20.2%), 461 from "
            "2024 (24.1%), and 1,065 from 2025 (55.7%). December 2025 had the largest "
            "monthly discovery count (136), followed by November (130) and October "
            "(126). These values describe indexed discovery yield, not the true "
            "volume of all Turkish news; the 2025 concentration may reflect search "
            "coverage, product attention, or both. The twelve most frequent named "
            "sources accounted for 49.2%, while all other sources together accounted "
            "for 50.8%, indicating a wide but non-probability source distribution."
        ),
        paragraph(
            "Read as a news trajectory, the distribution suggests that generative "
            "AI moved from an exceptional novelty toward a recurring editorial "
            "beat. The sharp concentration late in 2025 may partly reflect indexing, "
            "yet it also shows how frequently new models, integrations, and uses "
            "could generate headline-worthy events. The headline collection thus resembles an "
            "event-driven product ecology more than a steady public-policy debate."
        ),
        figure_block(
            "Figure 2. Monthly distribution of included headlines.",
            "figure_2_monthly_distribution_en.png",
            14.8,
        ),
        heading("4.2. Topic modeling results", 2),
        paragraph(
            "BERTopic produced 19 clusters and 226 outliers (11.8%). The three "
            "largest clusters were Google Gemini releases and ecosystem (343; "
            "17.9%), ChatGPT use, guides, and features (216; 11.3%), and voice or "
            "social-interaction features (198; 10.4%). Together they represented "
            "39.6% of all included headlines. Other clusters separated chatbots and "
            "competing assistants, Turkish large language models, OpenAI leadership, "
            "image-generation trends, legal harms, system comparisons, Copilot, "
            "monetization, outages, and multimodal integrations."
        ),
        paragraph(
            "The prominence of Gemini and ChatGPT is meaningful beyond brand counts. "
            "It suggests that the public visibility of generative AI was often tied "
            "to named interfaces that readers could try, compare, or incorporate "
            "into everyday routines. Guide-style headlines translate an abstract "
            "technology into practical action: how to use it, what has changed, and "
            "which feature is now available. In this sense, news does not merely "
            "announce innovation; it also helps domesticate it."
        ),
        paragraph(
            "The voice and social-interaction cluster adds another layer. Stories "
            "about speaking, listening, companionship, or more natural interaction "
            "bring AI closer to familiar human roles and relationships. By contrast, "
            "clusters on legal harms, outages, subscriptions, and monetization mark "
            "points where convenience meets conflict, failure, or cost. The Turkish "
            "large-language-model cluster likewise introduces a local question: who "
            "builds the systems, whose language they understand, and how global "
            "innovation is translated into national capability."
        ),
        paragraph(
            "The alternative minimum-cluster-size setting produced 16 topics and "
            "an outlier rate of 13.0%. Among 1,664 records assigned to non-outlier "
            "clusters in both runs, adjusted Rand index was 0.963. This supports "
            "structural stability under the tested perturbation, but it does not "
            "validate topic names or establish that alternative embedding or "
            "sampling choices would yield the same map."
        ),
        figure_block(
            "Figure 3. Distribution of the 19 BERTopic clusters.",
            "figure_3_topic_distribution_en.png",
            13.8,
        ),
        table_block(
            "Table 2. Leading BERTopic clusters (the full 19-topic table is supplied separately).",
            pd.read_csv(DIRS["results"] / "topic_model_results.csv")
            .query("topic_id != -1")
            .sort_values("document_count", ascending=False)
            .head(10)[
                ["topic_id", "topic_label_en", "document_count", "percent"]
            ]
            .rename(
                columns={
                    "topic_id": "ID",
                    "topic_label_en": "Provisional topic descriptor",
                    "document_count": "n",
                    "percent": "%",
                }
            ),
        ),
        heading("4.3. Provisional frame outputs", 2),
        paragraph(
            "The weak labeller assigned 472 of 900 items (52.4%) to other or mixed, "
            "137 (15.2%) to technological innovation, 75 (8.3%) to economic "
            "opportunity, and 71 (7.9%) to work and employment. The remaining "
            "categories each contained 4.7% or less. These numbers diagnose rule "
            "coverage only. They do not answer RQ2, and publisher- or year-level "
            "tests cannot answer RQ3. A retained chi-square diagnostic had minimum "
            "expected frequency 1.62; its assumptions failed, so p=0.0288 and "
            "bias-corrected Cramer's V=0.085 are not interpreted inferentially."
        ),
        heading("4.4. Model comparison", 2),
        paragraph(
            "On the 135-record test set, the majority baseline achieved the highest "
            "raw accuracy (0.526) but macro-F1 of only 0.069. TF-IDF plus linear SVM "
            "had accuracy 0.519 and the highest macro-F1, 0.390 (95% bootstrap CI "
            "0.254-0.482). Logistic regression reached macro-F1 0.293. The frozen "
            "DistilBERTurk probe reached accuracy 0.244 and macro-F1 0.196. Thus the "
            "sparse SVM agreed best with the lexicon-generated target across classes, "
            "which is expected when labels themselves depend on surface lexical cues."
        ),
        table_block(
            "Table 3. Classification performance against provisional weak labels.",
            pd.read_csv(DIRS["results"] / "model_performance.csv")
            .assign(
                model=lambda d: d["model"].map(MODEL_DISPLAY),
                accuracy=lambda d: d["accuracy"].round(3),
                macro_precision=lambda d: d["macro_precision"].round(3),
                macro_recall=lambda d: d["macro_recall"].round(3),
                macro_f1=lambda d: d["macro_f1"].round(3),
                weighted_f1=lambda d: d["weighted_f1"].round(3),
            )[
                [
                    "model", "accuracy", "macro_precision", "macro_recall",
                    "macro_f1", "weighted_f1",
                ]
            ].rename(
                columns={
                    "model": "Model",
                    "accuracy": "Acc.",
                    "macro_precision": "Macro-P",
                    "macro_recall": "Macro-R",
                    "macro_f1": "Macro-F1",
                    "weighted_f1": "Weighted-F1",
                }
            ),
        ),
        heading("4.5. Error and explainability analysis", 2),
        paragraph(
            "The linear SVM made 65 errors. Its largest confusion was other or mixed "
            "predicted as work and employment (8 records), followed by technological "
            "innovation predicted as other or mixed (7), work predicted as other or "
            "mixed (6), and the reverse innovation confusion (6). Education and "
            "regulation had zero class F1 in the small test strata, while economic "
            "opportunity reached F1 0.737. Such unstable class estimates underscore "
            "the combined effects of imbalance, small support, and noisy targets."
        ),
        paragraph(
            "Coefficient inspection found class-specific positive lexical features, "
            "but these are properties of the linear decision surface trained to "
            "reproduce lexicon outputs. They cannot establish causal influence or "
            "semantic reasoning. The confusion matrix in Figure 4 is therefore "
            "presented as a diagnostic artifact, not as evidence of automated frame "
            "validity."
        ),
        figure_block(
            "Figure 4. Confusion matrix of the best weak-label diagnostic model.",
            "figure_5_confusion_matrix_en.png",
            13.2,
        ),
        heading("5. Discussion"),
        heading("5.1. Interpretation from communication theory", 2),
        paragraph(
            "The topic map indicates that discovery results were organized strongly "
            "around branded product cycles and practical affordances. Gemini releases, "
            "ChatGPT guides, voice interaction, competing assistants, and GPT model "
            "updates dominate the largest clusters. At topic level, generative AI "
            "appears less as a single policy object than as an evolving ecosystem of "
            "products, interfaces, firms, and use instructions. Distinct clusters for "
            "legal harms, revenue, subscriptions, cultural production, and Turkish "
            "language models also show that the agenda is not purely technical."
        ),
        paragraph(
            "This pattern can be read as a form of branded visibility. Companies and "
            "products do not simply appear as actors within the story; their names "
            "organize substantial parts of the discoverable agenda. Such visibility "
            "can narrow a broad social transformation into a sequence of launches, "
            "feature comparisons, and service updates. At the same time, the smaller "
            "clusters prevent a purely promotional reading: law, labor, culture, "
            "local language, breakdown, and payment remain visible countercurrents."
        ),
        paragraph(
            "These clusters should not be translated directly into opportunity or "
            "risk frames. A product-release topic may contain promotional, skeptical, "
            "economic, and governance interpretations. Communication framing concerns "
            "problem definition and evaluation, not merely subject matter. This is why "
            "RQ2-RQ4 remain open despite a stable BERTopic solution and why the "
            "human-coding manual is a central output rather than an administrative "
            "appendix."
        ),
        heading("5.2. Comparison and methodological implications", 2),
        paragraph(
            "The coexistence of innovation-oriented, harm-oriented, economic, and "
            "cultural topics is compatible with the heterogeneous AI representations "
            "reported in prior national and comparative research [9]-[13], [18]. "
            "However, this study does not estimate whether Turkish news is more "
            "optimistic or risk-focused than other systems. Differences in periods, "
            "queries, units, and index coverage would make such a comparison invalid."
        ),
        paragraph(
            "Seen together, the findings portray technology journalism as a site of "
            "cultural translation. It converts technical change into recognizable "
            "questions of usefulness, novelty, intimacy, cost, harm, and control. "
            "The topic map identifies where these conversations gather; human frame "
            "coding is still needed to determine how journalists evaluate them and "
            "which remedies or responsibilities they foreground."
        ),
        paragraph(
            "The model comparison provides a methodological warning. A transformer "
            "is not automatically superior when the target is a small, imbalanced, "
            "lexicon-derived label set. The SVM's advantage likely reflects target-"
            "feature alignment rather than deeper construct validity. Human coding "
            "could change class boundaries, reduce the residual class, and reverse "
            "model rankings. Future evaluation should freeze a human gold test set, "
            "group duplicates before splitting, and consider fine-tuning only after "
            "reliability and class support are adequate."
        ),
        heading("6. Conclusions"),
        heading("6.1. Main conclusions and contributions", 2),
        paragraph(
            "For RQ1, the 1,913-headline discovery dataset yielded 19 stable topics "
            "plus outliers. Product ecosystems and user-facing features were most "
            "prominent, while governance, harms, economics, cultural production, and "
            "local-language model development appeared as distinct smaller agendas. "
            "The contribution is not a completed census of Turkish news, but a "
            "reproducible map of a clearly delimited discovery dataset."
        ),
        paragraph(
            "The broader story is one of normalization without consensus. Generative "
            "AI becomes ordinary through tutorials, integrations, and conversational "
            "features, yet it remains contested through stories of harm, governance, "
            "work, culture, and local capacity. Turkish digital news discovery thus "
            "presents the technology neither as one coherent revolution nor as one "
            "uniform threat, but as a changing collection of products and social "
            "questions competing for attention."
        ),
        paragraph(
            "For RQ2-RQ6, the responsible conclusion is conditional. No human-coded "
            "frames exist, so substantive distributions, cross-source associations, "
            "topic-frame relations, valid classifier performance, and word-level "
            "frame explanations cannot be claimed. The package instead provides the "
            "coding manual, blank stratified form, baseline code, BERTurk protocol, "
            "error files, and consistency checks needed to complete those questions."
        ),
        heading("6.2. Limitations and future research", 2),
        paragraph(
            "Coverage is limited by Google News indexing, query wording, unavailable "
            "or deleted pages, and the GDELT rate-limit failure. Headline analysis "
            "cannot capture every nuance of full articles. Agency copies may survive "
            "title-based deduplication; language detection can err; topic solutions "
            "depend on embeddings and density parameters; source names and brands "
            "may influence models; classes are imbalanced; and observed associations "
            "would not establish causality. The concentration in 2025 must therefore "
            "not be read as a population trend."
        ),
        paragraph(
            "The next step is a real blinded coding study. Authors should appoint "
            "human coders, independently code at least 20% overlap, report agreement "
            "without post-hoc inflation, adjudicate disagreements, and lock a human "
            "test set. Only then should RQ2-RQ6 be restored as empirical claims and "
            "the manuscript be submitted."
        ),
        heading("Declaration of Interest"),
        paragraph(
            "[TO BE COMPLETED BY THE AUTHORS. No conflict statement has been "
            "invented in this draft.]"
        ),
        heading("Acknowledgements"),
        paragraph("[TO BE COMPLETED OR REMOVED BY THE AUTHORS.]"),
        heading("Author Contributions"),
        paragraph(
            "[AUTHOR NAME]: [CONCEPTUALIZATION / METHODOLOGY / CODING / WRITING / "
            "SUPERVISION CONTRIBUTIONS TO BE COMPLETED BY THE REAL AUTHORS.]"
        ),
        heading("Data Availability Statement"),
        paragraph(
            "The project package contains discovery metadata, titles, dates, "
            "sources, URLs, derived variables, exclusion logs, and hashes. "
            "Copyrighted article full texts are not redistributed. A public "
            "repository URL and license must be supplied by the authors before "
            "submission."
        ),
        heading("Code Availability Statement"),
        paragraph(
            "Executable scripts, pinned dependencies, parameters, and seeds are "
            "included in the local reproducibility package. A permanent repository "
            "URL must be supplied by the authors before submission."
        ),
        heading("Ethics Statement"),
        paragraph(
            "The study analyzed public news and institutional metadata and did not "
            "collect personal-user data or recruit participants. The applicable "
            "institutional ethics or exemption determination has not been supplied "
            "and must be confirmed by the authors; no approval number is claimed."
        ),
        heading("Generative AI Use Statement"),
        paragraph(
            "OpenAI Codex (GPT-5 family; exact serving build not exposed) was used "
            "on 26 July 2026 for code drafting, bilingual prose drafting, layout, "
            "and AI-assisted provisional topic-name suggestions. All numerical "
            "claims derive from executed outputs, and DOI metadata were checked "
            "against Crossref/DataCite and doi.org. No AI system is listed as an "
            "author. Human frame validation and final scholarly review remain pending."
        ),
    ]
    return abstract, blocks


def turkish_blocks(f: dict) -> tuple[str, list[dict]]:
    abstract = (
        "Bu çalışma, üretken yapay zekânın 1 Ocak 2023-31 Aralık 2025 döneminde "
        "Türkiye'deki dijital haber keşif sonuçlarında nasıl görünür hâle geldiğini "
        "incelemektedir. Google News RSS üzerinden bulunan 3.539 kayıt elendikten "
        "sonra 1.913 özgün Türkçe haber başlığı araştırmaya alınmıştır. Konu "
        "modellemesi, haberlerin 19 yinelenen ilgi alanında toplandığını; 226 "
        "başlığın ise daha büyük bir kümeye yerleşmediğini göstermiştir (%11,8). "
        "Haber gündeminde en geniş yeri Google Gemini sürümleri ve ürün ekosistemi "
        "(%17,9) almıştır. Bunu ChatGPT'nin nasıl kullanılacağını anlatan rehberler "
        "ve özellik haberleri (%11,3) ile yapay zekâyla sesli veya sosyal etkileşim "
        "haberleri (%10,4) izlemiştir. Kümeleme ayarları ölçülü biçimde "
        "değiştirildiğinde konu yapısı büyük ölçüde korunmuştur (düzeltilmiş Rand "
        "indeksi=0,963). Bulgular, üretken yapay zekânın kamuya çoğunlukla markalı "
        "ürünler, kullanım önerileri ve giderek insan ilişkilerine benzeyen "
        "etkileşimler üzerinden anlatıldığını düşündürmektedir. Hukuk, çalışma "
        "hayatı, kültür, maliyet ve Türkçe model geliştirme ise daha küçük fakat "
        "ayrı gündemler oluşturmuştur. İnsanlar tarafından kodlanmış başlık "
        "bulunmadığından planlanan iletişimsel çerçeve analizi tamamlanamamıştır. "
        "Bu nedenle 900 kurallı etiketle yürütülen otomatik denemeler yalnızca "
        "teknik kontrol olarak tutulmuş; model puanları gazetecilik çerçevelerinin "
        "geçerli biçimde tanındığı şeklinde yorumlanmamıştır. Çalışma, denetlenebilir "
        "denetlenebilir bir veri oluşturma süreci, kararlı bir konu haritası ve çerçeve analizini "
        "tamamlayacak açık bir insan doğrulama yolu sunmaktadır."
    )
    blocks = [
        heading("1. Giriş"),
        paragraph(
            "Üretken yapay zekâ, konuşma ve görsel üretim sistemlerinin kamusal "
            "yaygınlaşmasıyla birlikte haber gündeminin süreklilik kazanan "
            "başlıklarından biri olmuştur. Haberler yalnızca teknik olayları "
            "kaydetmez; sorunları, aktörleri, sonuçları ve olası tepkileri seçerek "
            "görünür kılar. Çerçeveleme yaklaşımı bu seçiciliği belirli yönleri "
            "öne çıkaran bir anlamlandırma süreci olarak ele alırken, medya "
            "etkileri ve gündem kurma literatürü görünürlük ile yorumlayıcı vurgunun "
            "kamusal kavrayıştaki önemini açıklar [1]-[4]. Üretken yapay zekâ "
            "bağlamında teknoloji aynı anda ürün, çalışma altyapısı, kültürel aktör, "
            "eğitim aracı, güvenlik riski ve düzenleme nesnesi olarak temsil edilir."
        ),
        paragraph(
            "İletişim araştırması açısından asıl mesele yalnızca bir sistemin "
            "teknik olarak yeni olup olmadığı değil, gazeteciliğin bu yeniliği "
            "toplumsal olarak nasıl anlaşılır kıldığıdır. Yapay zekâyı yararlı bir "
            "asistan olarak sunan başlık, iş kaybını, aldatmayı, telif hakkını ya da "
            "kamusal sorumluluğu öne çıkaran başlıktan farklı bir ilişki önerir. "
            "Tekrar da önemlidir: Az sayıdaki ürün adı alanın bütünü yerine sürekli "
            "kullanıldığında okur üretken yapay zekâyı büyük ölçüde teknoloji "
            "şirketlerinin dili ve sürüm takvimi üzerinden tanıyabilir."
        ),
        paragraph(
            "Hesaplamalı iletişim bu hızlı söylemi ölçekli biçimde inceleme olanağı "
            "sağlasa da ölçüm geçerliğini kendiliğinden çözmez. Metin-veri "
            "araştırmaları ön işleme, örnekleme, sınıflandırma ve yorumlama "
            "kararlarının kuramsal sonuçları bulunduğunu vurgular [5]. "
            "Hesaplamalı araç setlerini değerlendiren çalışmalar tekrarlanabilirlik "
            "ve ölçüm şeffaflığına [6], yöntem tartışmaları ise model çıktılarının "
            "toplumsal bilim kavramlarıyla özdeşleştirilmemesine dikkat çeker [7], "
            "[8]. Bu ayrım bu araştırmanın temelidir: Denetimsiz konu, yinelenen "
            "sözcüksel-anlamsal örüntüdür; iletişimsel çerçeve ise genellikle "
            "doğrulanmış insan yargısı gerektiren kuram güdümlü yorumdur."
        ),
        paragraph(
            "Başlangıçta konu kümeleri, çerçeve sıklıkları, dönem ve kaynağa göre "
            "değişim, konu-çerçeve ilişkisi, model karşılaştırması ve "
            "açıklanabilirlik üzerine altı soru kurulmuştur. Veriler RQ1'i başlık "
            "düzeyinde yanıtlamaktadır. İnsan kodlu çerçeve sayısı sıfır olduğu "
            "için RQ2-RQ4 yanıtsızdır. RQ5 ve RQ6 yalnızca açıkça geçici zayıf "
            "etiketler üzerinde geliştirme tanılaması olarak korunmuştur."
        ),
        paragraph(
            "Türkiye bu soru için özellikle açıklayıcı bir bağlam sunar. Küresel "
            "ürün duyuruları; Türkçe dil yetkinliği, eğitim, kültürel üretim, çalışma "
            "hayatı ve teknolojik bağımlılık tartışmalarıyla yan yana dolaşıma "
            "girer. Başlıklar haberlerin yalnızca ilk katmanıdır; ancak akışlarda, "
            "arama sonuçlarında ve mobil bildirimlerde okurun karşılaştığı ilk, "
            "bazen de tek yorumlayıcı işaret olabilir."
        ),
        figure_block(
            "Şekil 1. Araştırma iş akışı ve doğrulama sınırı.",
            "figure_1_workflow_tr.png",
            16.2,
        ),
        heading("2. İlgili Çalışmalar ve Kuramsal Arka Plan"),
        heading("2.1. Üretken yapay zekânın çerçevelenmesi", 2),
        paragraph(
            "Yapay zekâ haberleri üzerine araştırmalar, yükselen teknolojilerin "
            "yenilik, yarar, risk, sorumluluk ve toplumsal sonuç anlatılarıyla "
            "düzenlendiğini göstermektedir. Amerikan gazeteleri ve otomasyon "
            "söylemi üzerine çalışmalar yapay zekâ çerçevelemesini bağımsız bir "
            "ampirik sorun olarak kurar [9], [10]. Duygu çözümlemeli çalışmalar "
            "ton ile çerçevenin eşitlenemeyeceğini gösterirken [11], on iki ülkeyi "
            "kapsayan araştırma karşılaştırmayı farklı medya sistemlerine taşır "
            "[12]. Türkiye'deki öncül çalışma da yapay zekâ haberlerindeki olasılık "
            "ve sorun söylemlerini incelemiştir [13]."
        ),
        paragraph(
            "Çerçeveleme bu alanda özellikle işlevseldir; çünkü teknolojiler kamusal "
            "hayata anlamı baştan belli nesneler olarak girmez. Gazeteciler bir "
            "gelişmenin öncelikle bilimsel atılım, tüketici ürünü, ticari strateji, "
            "tehdit ya da ortak karar meselesi olup olmadığına ilişkin seçimler "
            "yapar. Bu seçimler dikkati belirli neden ve sonuçlara yöneltir. Örneğin "
            "hız veya doğruluğu merkeze alan haber; telif, istihdam, ayrımcılık ya da "
            "demokratik hesap verebilirliği merkeze alan haberden farklı bir anlam "
            "alanı kurar."
        ),
        paragraph(
            "Umut ile kaygı arasındaki bilindik karşıtlık söylemin bir bölümünü "
            "yakalar, fakat onu gereğinden hızlı da basitleştirebilir. Aynı başlık "
            "yeni bir yeteneği överken bir platforma bağımlılığı ima edebilir; iş "
            "verimliliği haberi açıkça olumsuz sözcük kullanmadan denetim sorununu "
            "gündeme taşıyabilir. Bu nedenle çerçeveler olumlu ve olumsuz tonun "
            "eş anlamlısı değildir. Olayın nasıl tanımlandığını, değerlendirildiğini "
            "ve olası eyleme bağlandığını belirleyen daha geniş düzenleyici "
            "ilkelerdir [1], [11], [17]."
        ),
        paragraph(
            "Gazetecilik literatürü üretken yapay zekâyı hem araç hem kurumsal "
            "baskı olarak ele alır. ChatGPT ve medya eğitimi [14], yapay zekâ ile "
            "gazetecilik ilişkisi [15] ve fırsat-sorunları sentezleyen sistematik "
            "derleme [16]; üretim pratikleri, eşik bekçiliği, mesleki otorite ve "
            "hesap verebilirliğin kesiştiği bir alan tanımlar. Güncel çerçeve "
            "çalışmaları da teknik sınıflandırmanın iletişim kavramlarıyla "
            "ilişkilendirilmesi gerektiğini destekler [17]-[19]."
        ),
        paragraph(
            "Bu ikili konum haber üretimini karmaşıklaştırır. Haber kuruluşları bir "
            "yandan sistemleri haberleştirirken diğer yandan aynı sistemleri yazım, "
            "düzeltme, çeviri, öneri ve izleyici çalışmalarına katmayı düşünebilir. "
            "Dolayısıyla gazetecilik aynı anda gözlemci, olası kullanıcı, ekonomik "
            "aktör ve baskı altındaki kurumdur. Doğruluk, şeffaflık, mesleki kimlik "
            "ve editoryal sorumluluk soruları dışarıdan eklenen yan başlıklar değil, "
            "yapay zekânın haber değeri kazanma koşullarının parçasıdır [14]-[16]."
        ),
        paragraph(
            "Ürün merkezli habercilik başka bir gerilim yaratır. Sürüm duyuruları "
            "açık olaylar, tanınabilir aktörler ve aranabilir adlar sunduğundan "
            "dijital yayıncılığın ritmine uygundur. Ancak bu kolaylık, şirket "
            "takvimlerinin yapay zekânın ne zaman ilgiye değer sayılacağını orantısız "
            "biçimde belirlemesine yol açabilir. Hiçbir haber benimsemenin kaçınılmaz "
            "olduğunu açıkça söylemese bile art arda gelen özellik haberleri "
            "teknolojiyi tekrar yoluyla normalleştirebilir. Böylece görünürlük, tek "
            "tek haberlerin değerlendirme dilinin yanında kültürel sonuçlar taşır."
        ),
        heading("2.2. Hesaplamalı haber analizi ve Türkçe NLP", 2),
        paragraph(
            "Otomatik haber sınıflandırması, eğitim-test sınırları, sınıf "
            "dengesizliği ve hata örüntüleri raporlandığında ölçekli çözümlemeyi "
            "destekler [20]. BERTopic; dönüştürücü tabanlı belge gömmelerini boyut "
            "indirgeme, yoğunluk kümeleme ve sınıf tabanlı TF-IDF ile birleştirir "
            "[21]. UMAP [22] ve HDBSCAN [23] çözümü komşuluk ve yoğunluk "
            "varsayımlarına duyarlı kıldığı için ikinci parametreleme ile kararlılık "
            "sınanmıştır. Sentence-BERT ve çok dilli bilgi damıtma, diller arası "
            "anlamsal temsilleri destekler [24], [25]."
        ),
        paragraph(
            "Denetimsiz modeller bu bağlamda değerlidir; çünkü araştırmacının her "
            "kategoriyi baştan belirlemesini gerektirmeden yinelenen ilişkileri "
            "gösterebilir. Ürün sürümlerinin, eğitimin, hukukun ya da kültürel "
            "üretimin incelenen başlıklar arasında tanınabilir komşuluklar kurup kurmadığını ortaya "
            "çıkarabilirler. Bu açıklık aynı zamanda sınırlılıktır: Model metinleri "
            "temsil benzerliğine göre gruplar, toplumsal olarak anlamlı tanımı ise "
            "araştırmacı verir. Konu modelleme bu nedenle otomatik yorum değil, "
            "yorumlanacak bir harita olarak görülmelidir [5]-[8], [21]."
        ),
        paragraph(
            "Denetimli tanılamada seyrek sözcüksel modeller Türkçe bir "
            "dönüştürücüyle karşılaştırılmıştır. BERT bağlamsal çift yönlü "
            "temsilleri geliştirmiş [26], DistilBERT mimariyi sıkıştırmış [27], "
            "BERTurk ise Türkçe ön eğitimli modeller sağlamıştır [28]. Donmuş "
            "kodlayıcı, uçtan uca ince ayar değildir. Metin açıklamalarında da "
            "yönteme bağlı sınırlılıklar [29] ve yerel doğrusal açıklamaların "
            "tanısal niteliği [30] gözetilmelidir."
        ),
        paragraph(
            "Türkçe haber metni bu ayrımı daha da önemli kılar. Türkçe üretken "
            "biçimbilgisi nedeniyle ilişkili anlamlar çok sayıda yüzey biçiminde "
            "görünebilir; buna karşılık ürün adları ve İngilizce teknik terimler "
            "Türkçe cümlelerin içinde değişmeden kalabilir. Anlamsal temsiller bu "
            "çeşitliliğin bir bölümünü ilişkilendirebilirken sözcüksel modeller "
            "doğrudan gözlenen kelimelerin şeffaflığını korur. Karşılaştırma eski "
            "ve yeni yöntem yarışı değil, her temsilin bu kısa metin bağlamında "
            "neyi yakalayabildiğine ilişkin bir sınamadır."
        ),
        paragraph(
            "Başlıklar güçlüğü artırır. Aktör ve eylemleri çok az alana sıkıştırır, "
            "arka planı çoğu kez dışarıda bırakır ve yenilik ya da çatışmayı öne "
            "çıkarır. Başlığı dijital haberde etkili yapan bu ekonomi, "
            "sınıflandırıcının elindeki kanıtı da sınırlar. Model iki başlığın benzer "
            "ürün veya uygulamadan söz ettiğini anlayabilir; fakat tam metinlerin "
            "bunu desteklediğini, eleştirdiğini ya da yalnızca aktardığını bilemez. "
            "Bu nedenle konu keşfi doğrulanmış çerçeve analizinden ayrılmıştır."
        ),
        heading("2.3. Araştırma boşluğu ve katkı", 2),
        paragraph(
            "Çalışma üç katkı hedefler: Tarihli ve denetlenebilir bir Türkçe "
            "üretken yapay zekâ haber başlığı derlemi kurmak; parametre duyarlılığını "
            "saklamadan konu haritası üretmek; geçici çerçeve kurallarını, model "
            "puanlarını ve özellik ağırlıklarını geliştirme çıktısı olarak sunarken "
            "insan kodlaması tamamlanıncaya kadar içeriksel çerçeve iddialarını "
            "ertelemek."
        ),
        paragraph(
            "Ampirik boşluk yalnızca yeni bir büyük veri kümesinin yokluğu değildir. "
            "Eksik olan; keşif, ölçüm ve yorumu görünür biçimde ayrı tutan bir "
            "araştırma düzenidir. Arama indeksleri neyin bulunacağını, ön işleme "
            "neyin kalacağını, konu modelleri hangi benzerliklerin görüneceğini, "
            "kodlama kararları ise hangi iletişim iddialarının savunulabileceğini "
            "şekillendirir. Bu aşamaları kesintisiz tek bir otomatik analiz gibi "
            "sunmak, bilimsel yargının sürece girdiği noktaları gizler."
        ),
        paragraph(
            "Türkiye örneği, çoğu kez İngilizce sistemler ve uluslararası görünürlüğü "
            "yüksek yayınlar çevresinde kurulan literatürü de genişletir. Küresel "
            "markalar merkezde kalırken Türkçe desteği, yerel geliştirilen modeller, "
            "ulusal kurumlar ve ithal teknolojilerin yerel kültürel bağlamlara "
            "çevrilmesiyle yan yana gelir. Araştırma bu temaların kendiliğinden "
            "özgün bir ulusal çerçeve oluşturduğunu varsaymaz; önce keşfedilen "
            "gündemde nasıl görünür olduklarını sorar ve değerlendirmeyi doğrulanmış "
            "kodlamaya bırakır."
        ),
        heading("2.4. Görünürlükten gündelik anlama", 2),
        paragraph(
            "Yukarıdaki literatür yapay zekâ haberlerini katmanlı okumayı önerir. "
            "İlk katman görünürlüktür: Hangi şirket, sistem ve olaylar başlık akışına "
            "tekrar tekrar girer? İkincisi konu birlikteliğidir: Yapay zekâ çalışma, "
            "eğitim, hukuk, yaratıcılık, sağlık, eğlence ya da güvenliğin yanında mı "
            "belirir? Üçüncüsü çerçevedir: Haber sorunu nasıl tanımlar, sorumluluğu "
            "nasıl dağıtır, sonuçları nasıl değerlendirir ve hangi çözümü ima eder? "
            "Hesaplamalı konu analizi ilk iki katmanı aydınlatabilir; üçüncüsü için "
            "iletişim kuramına daha güçlü bir doğrulama köprüsü gerekir."
        ),
        paragraph(
            "Bu katmanlı yaklaşım teknolojinin nasıl sıradanlaştığını da açıklar. "
            "Gündelikleşme tek bir ikna mesajıyla gerçekleşmek zorunda değildir. "
            "Sohbet robotu rehberi, yeni ses özelliği, abonelik karşılaştırması ya da "
            "tanıdık bir hizmete entegrasyon gibi tekrarlanan pratik karşılaşmalarla "
            "oluşabilir. Bu başlıklar yapay zekâyı denenmesi, yönetilmesi, satın "
            "alınması veya sorunlarının giderilmesi gereken bir nesne olarak kurar. "
            "Zarar, düzenleme, emek ve kültürel çatışma haberleri ise kimin yarar "
            "sağladığını, bedeli kimin ödediğini ve kimin karar vereceğini sorar."
        ),
        paragraph(
            "Bu doğrultuda veri kümesi kamuoyunun doğrudan ölçümü değil, kamusal "
            "aracılığın kaydı olarak ele alınmıştır. Okurların neye inandığını ya da "
            "gazetecilerin yapay zekâyı özel olarak nasıl kavradığını göstermez. "
            "Başlıklar aracılığıyla hangi aktör, ürün, uygulama ve kaygı paketlerinin "
            "keşfedilebilir hâle geldiğini gösterir. Bu daha sınırlı nesne yine de "
            "kuramsal olarak değerlidir; çünkü keşfedilebilirlik kamusal anlamın "
            "oluşma koşullarından biridir."
        ),
        heading("2.5. Yorumlayıcı beklentiler", 2),
        paragraph(
            "Literatür, özellikle karşılaştırılabilir olasılıklı bir örneklem yokken "
            "Türkiye'de hangi çerçevenin baskın çıkacağına ilişkin kesin tahmini "
            "haklı çıkarmaz. Bununla birlikte konu haritası için bazı yorumlayıcı "
            "beklentileri destekler. İlk olarak adlandırılmış sistemlerin görünürlüğü "
            "ürün döngülerini öne çıkarmalıdır. Bir model çıktığında, ad değiştirdiğinde, "
            "başka hizmete bağlandığında ya da yeni işlev kazandığında dijital haber "
            "için hazır olay oluşur. Tek tek haberlerin tutumu değişse de bu tekrarın "
            "tutarlı kümeler üretmesi beklenebilir."
        ),
        paragraph(
            "İkinci olarak pratik kullanım söylemi ürün söylemine yakın durmalı, fakat "
            "ondan analitik olarak ayrılabilmelidir. Sürüm haberi bir yeteneğin var "
            "olduğunu duyurur; rehber veya karşılaştırma bu yeteneği okurun seçimine "
            "çevirir. Deneme, kullanma, üretme, sorma, dinleme ya da ödeme fiilleriyle "
            "konuşur. Bu haberler güçlü kümeler oluşturursa gazeteciliğin yapay "
            "zekâyı yalnızca görünür kılmadığı, gündelik rutinlere pratik olarak "
            "katılmasına da aracılık ettiği düşünülebilir."
        ),
        paragraph(
            "Üçüncü olarak yenilik gündemi karşıt konuların yerini almak yerine "
            "onlarla birlikte bulunmalıdır. Önceki çalışmalar yapay zekâ haberlerinin "
            "yarar, risk, sorumluluk, ekonomi ve kültür anlatılarını aynı dönemde "
            "taşıyabildiğini gösterir [9]-[13], [17]-[19]. Hukuki uyuşmazlık, yanlış "
            "bilgi, emek kaygısı, hizmet arızası ve düzenleme daha küçük paylara "
            "sahip olsa bile önemli söylemsel işlev görebilir: Teknik yeteneğin "
            "toplumsal arzu edilirliği tek başına belirlediği fikrini kesintiye uğratır."
        ),
        paragraph(
            "Dördüncü olarak yerelleşme ürün adlarının çevrilmesinden fazlası olarak "
            "görünmelidir. Türkçe modeller, kurumsal girişimler ve dil başarımına "
            "ilişkin sorular yapay zekâyı ulusal kapasite ve kültürel katılımla "
            "ilişkilendirebilir. Ancak bunların varlığı doğrudan teknolojik egemenlik "
            "ya da toplumsal onay olarak okunamaz. Konu modeli yerelleşmenin yinelenen "
            "bir başlık olduğunu gösterebilir; nasıl değerlendirildiğini yalnızca "
            "yakın okuma ve insan kodlaması belirleyebilir."
        ),
        paragraph(
            "Bu beklentiler biçimsel hipotez değildir; yoruma yön verir. Kuram ile "
            "keşifsel kanıt arasında bir konuşma kurar: Model araştırmacıyı "
            "şaşırtabilir, ancak ortaya çıkan kümeler kavramsal boşlukta okunmaz. "
            "Söz varlığı, ürünleri ve kamusal tartışmaları incelenen dönemin içinde "
            "bile değişen yeni bir araştırma nesnesi için bu denge özellikle önemlidir."
        ),
        paragraph(
            "Zaman görünürlüğün anlamını da değiştirir. İlk haberlerde yabancı bir "
            "atılım olarak beliren sistem, daha sonra sıradan özellik, işyeri seçeneği, "
            "abonelik düzeyi ya da hizmet kesintisinin kaynağı olarak geri dönebilir. "
            "Aynı marka adı çevresindeki uygulamalar geliştikçe farklı kamusal "
            "öykülere katılabilir. Bu nedenle üç yıllık konu haritası yapay zekâ "
            "söyleminin değişmez sınıflandırması değil, hareket eden bu ilişkinin "
            "kaydı olarak okunmalıdır."
        ),
        paragraph(
            "Tekrarlanan görünürlük tek başına medya etkisini de kanıtlamaz. İncelenen başlıklar "
            "okurların karşılaştıkları sistemleri benimsediğini, reddettiğini, güvenilir "
            "bulduğunu ya da onlardan korktuğunu gösteremez. Gösterdiği şey bu "
            "tepkilere açılan simgesel ortamdır: Hangi adların tanıdıklaştığı, hangi "
            "kullanımların tekrar tekrar açıklandığı ve hangi tartışmaların teknolojiye "
            "bağlı kaldığıdır. Bu ortamı yorum veya davranışla ilişkilendirmek için "
            "izleyici araştırması gerekir [3], [4]."
        ),
        paragraph(
            "Haber türü konu ile anlam arasında başka bir köprü kurar. Kısa duyuru, "
            "açıklayıcı dosya, tüketici karşılaştırması ve araştırmacı haber aynı "
            "modelden söz ederken farklı dikkat biçimleri önerebilir. Duyuru anlık "
            "yeniliği, rehber kullanılabilirliği, karşılaştırma yeteneklerin pazar "
            "seçimine dönüşmesini, hesap verebilirlik haberi ise ürünlerin kurum ve "
            "sonuçlarla bağını öne çıkarır. Başlık kümelemesi türü kusursuz belirleyemez; "
            "ancak yinelenen fiil ve anlatım kalıpları bu yönelimleri görünür kılabilir."
        ),
        paragraph(
            "Bu nokta kaynak gücü sorusunu da açar. Teknoloji şirketleri kolayca "
            "habere dönüştürülebilen adlar, gösterimler, ölçütler ve sürüm olayları "
            "sağlar. Sivil toplum, çalışanlar, eğitimciler, sanatçılar ve etkilenen "
            "topluluklar ise daha düzensiz olaylar ve söz varlığı üzerinden gündeme "
            "girebilir. Ürün ağırlıklı gündem bu nedenle yalnızca izleyici ilgisi "
            "olarak değil, düzenli ve indekslenebilir haber olayı üretme kapasitesindeki "
            "eşitsizliğin olası izi olarak da yorumlanmalıdır."
        ),
        paragraph(
            "Türkiye bağlamı küresel dolaşım ile yerel yorum arasındaki ilişkiyi "
            "özellikle görünür kılar. Uluslararası duyurular hızla yeniden üretilebilir, "
            "çevrilebilir ya da uyarlanabilir; yerel tartışmalar ise dil kalitesi, "
            "kurumsal hazırlık, eğitim, istihdam ve kültürel temsil çevresinde "
            "gelişebilir. Analitik görev küresel ve yereli ayrı kaplar saymak değil, "
            "aynı keşfedilebilir gündemin içinde nasıl karşılaştıklarını incelemektir."
        ),
        paragraph(
            "Bu yaklaşım, nicel genişlik ile nitel yorum arasındaki ilişkiyi de "
            "yeniden kurmaktadır. Çok sayıda başlığı bir arada incelemek, tek tek "
            "örneklerle fark edilmesi güç tekrarları ve konu yoğunluklarını ortaya "
            "çıkarabilir. Yine de sayısal büyüklük tek başına toplumsal önem anlamına "
            "gelmez. Az sayıda görünen bir hukuk, emek ya da ayrımcılık tartışması "
            "kamusal sonuçları bakımından yüksek öneme sahip olabilir. Bu nedenle "
            "çalışmada konu sıklıkları gündemin yapısını betimleyen göstergeler olarak "
            "okunmakta; değer, etki veya kamuoyu desteğinin doğrudan ölçüsü olarak "
            "sunulmamaktadır. Böyle bir okuma, hesaplamalı sonuçların iletişim "
            "kuramıyla denetlenmesini araştırmanın merkezinde tutmaktadır."
        ),
        heading("3. Yöntem"),
        heading("3.1. Araştırma deseni ve sorular", 2),
        paragraph(
            "Desen, betimsel veri kümesi oluşturmayı, denetimsiz konu modellemeyi ve geçici "
            "bir denetimli öğrenme protokolünü birleştirir. RQ1 öne çıkan konu "
            "kümelerini; RQ2 çerçeve sıklıklarını; RQ3 dönem ve kaynak farklılıklarını; "
            "RQ4 konu-insan çerçevesi ilişkisini; RQ5 geleneksel modellerle "
            "BERTurk karşılaştırmasını; RQ6 etkili sözcüksel veya anlamsal "
            "örüntüleri sorar. Yalnızca RQ1 içeriksel olarak yanıtlanır."
        ),
        paragraph(
            "Desendeki sıralama önemlidir. Veri kümesinin oluşturulması önce gelir; çünkü sınırları "
            "bilinmeyen bir keşif sürecini hiçbir model sonradan düzeltemez. Konu "
            "modelleme ikinci sıradadır; kuramsal çerçevelerin gözlendiğini varsaymadan "
            "gündemin keşifsel görünümünü sunar. Denetimli tanılamalar ise hedefleri "
            "insanlar yerine kurallar ürettiği için en sonda ve geçici konumda kalır. "
            "Her aşama böylece farklı bir soruya yanıt verir ve farklı kanıt gücü "
            "taşır."
        ),
        paragraph(
            "Bu sıralama başarım puanlarının araştırma anlatısına hâkim olmasını da "
            "önler. Yüksek puan ancak tahmin edilen hedefle ilişkisi içinde anlamlıdır. "
            "Sözlükle uyum, kodun, veri bölmelerinin ve değerlendirme hattının "
            "çalıştığını gösterebilir; kategorilerin gazetecilik anlamına karşılık "
            "geldiğini gösteremez. Desen, doğrulama merkezli hesaplamalı iletişim "
            "yaklaşımına uygun biçimde kavram geçerliğini model optimizasyonundan "
            "önce tutar [5]-[8]."
        ),
        heading("3.2. Veri kaynakları ve veri kümesinin oluşturulması", 2),
        paragraph(
            "Araştırma dönemi 2023-01-01 ile 2025-12-31'dir. Sorgu aileleri "
            "ChatGPT'yi; üretken yapay zekâ Türkçe/İngilizce biçimlerini; yapay zekâ "
            "bağlamıyla Gemini ya da Copilot'u; büyük dil modeli ve LLM ifadelerini "
            "kapsamıştır. Önce GDELT DOC 2.0 API [31] sınanmış, ancak canlı uç nokta "
            "HTTP 429 döndürmüştür. Bu nedenle GDELT kaydı kullanıldığı iddia "
            "edilmemiştir. Google News RSS [32], ay-sorgu birleşimlerinden oluşan "
            "144 istekte yalnızca keşif indeksi olarak kullanılmıştır."
        ),
        paragraph(
            "Dönemin 2023'te başlamasının nedeni ChatGPT ve rakip üretken sistemlerin "
            "kamusal yaygınlaşmasıyla yapay zekâ haberlerinin hem söz varlığının hem "
            "temposunun değişmesidir. Üç yıllık pencere ilk yenilik dönemini, ardından "
            "gelen ürün rekabetini ve genişleyen kullanım-yönetişim tartışmalarını "
            "içerecek kadar uzun; keşif stratejisinin tutarlı belgelenmesini "
            "sağlayacak kadar sınırlıdır. Tek bir yüksek hacimli dönemin eski "
            "sonuçları sessizce dışlamaması için ay-sorgu düzeyinde erişim seçilmiştir."
        ),
        paragraph(
            "Google News RSS saydam bir arşivden çok değişen bilgi ortamına giriş "
            "noktası olarak anlaşılmalıdır. Sıralama, erişilebilirlik, yayıncı "
            "katılımı ve sonradan silinme hangi sonuçların görüneceğini etkileyebilir. "
            "Bu nedenle çalışma boyunca keşif yoluyla oluşturulan başlık derlemi ifadesi kullanılır. Bu ifade "
            "toplanan şeyi tam olarak adlandırır, fakat iddiayı Türkiye'deki bütün "
            "gazeteciliğe genişletmez. Korunan sorgu günlüğü, platform seçimini "
            "görünmez teknik ayrıntı olmaktan çıkarıp incelenebilir sınır hâline getirir."
        ),
        paragraph(
            "Hat 3.539 kayıt bulmuştur. Tarih doğrulaması 3.539, olası Türkçe "
            "elemesi 3.491, açık üretken yapay zekâ ilgisi 2.066 kayıt bırakmış; "
            "tam ve yakın başlık kopyalarından 153'ü çıkarılınca 1.913 başlık "
            "kalmıştır. Yıl başına 120 kayıttan oluşan ayrı URL çözümleme alt "
            "örnekleminde 360 kaydın 348'inden yerel tam metin çıkarılmıştır. Telifli "
            "tam metinler dağıtılabilir veri kümesine alınmamıştır."
        ),
        table_block(
            "Tablo 1. Veri kümesinin oluşturulması ve dâhil etme süreci.",
            pd.read_csv(
                DIRS["tables"] / "table_1_corpus_construction.csv"
            ).replace(
                {
                    "Discovery results": "Keşif sonuçları",
                    "Valid date within 2023–2025": "2023-2025 içinde geçerli tarih",
                    "Probable Turkish language": "Olası Türkçe",
                    "Explicit generative-AI relevance": "Açık üretken YZ ilgisi",
                    "Exact/near-title deduplication": "Tam/yakın başlık tekilleştirme",
                    "Google News RSS discovery; GDELT probe unavailable (HTTP 429)": "Google News RSS keşfi; GDELT sınaması kullanılamadı (HTTP 429)",
                    "Invalid or out-of-range date": "Geçersiz ya da aralık dışı tarih",
                    "Not probably Turkish": "Olası Türkçe değil",
                    "No explicit generative-AI focus or implausible title": "Açık üretken YZ odağı yok ya da başlık uygun değil",
                    "Exact or near-duplicate title": "Tam ya da yakın kopya başlık",
                }
            ).rename(
                columns={
                    "stage": "Aşama",
                    "records_entering_or_discovered": "Giren",
                    "records_excluded_at_stage": "Çıkan",
                    "exclusion_reason": "Gerekçe",
                    "records_remaining": "Kalan",
                }
            ),
        ),
        heading("3.3. Temizleme, tekilleştirme ve örnekleme", 2),
        paragraph(
            "Başlıklar HTML varlıklarından arındırılmış, Unicode NFC ile "
            "normalleştirilmiş ve Türkçe karakter, kuruluş, marka ya da kişi adları "
            "silinmemiştir. URL izleme parametreleri çıkarılmıştır. İlgililik, "
            "başlıkta açık bir üretken model, marka veya büyük dil modeli "
            "göstergesi gerektirir. Dil denetimi Türkçe yazım/işlev sözcüğü "
            "kanıtlarını tohumlanmış dil algılayıcıyla birleştirir."
        ),
        paragraph(
            "Temizleme bilinçli olarak ölçülü tutulmuştur. Her yabancı sözcüğü, marka, "
            "kuruluş ya da kişi adını çıkarmak daha düzenli görünen bir veri kümesi "
            "üretebilirdi; fakat teknoloji haberlerini düzenleyen aktörleri silerdi. "
            "Aynı biçimde aşırı kök indirgeme farklı Türkçe biçimleri açıklanması güç "
            "biçimde birleştirebilirdi. Amaç başlıkları dil bakımından tek tipe "
            "sokmak değil; sorunun kamusal alanda göründüğü söz varlığını korurken "
            "kodlama ve izleme gürültüsünü temizlemektir."
        ),
        paragraph(
            "Tekilleştirme önce kanonik başlık eşitliğini, ardından karakter 3-5 "
            "gram TF-IDF komşuluğunu kullanmıştır. Kosinüs uzaklığı 0,055'i aşmayan "
            "ve on dört gün içindeki başlıklar union-find ile birleştirilmiş, her "
            "bileşenden bir kayıt tutulmuştur. Geçici çerçeve protokolü için yıl-"
            "çeyrek tabakalarından 20260726 tohumu ile 900 başlık seçilmiş; "
            "eğitim/doğrulama/test dağılımı 630/135/135 olmuştur."
        ),
        paragraph(
            "Yakın kopyaların çıkarılması haber verisinde özellikle önemlidir; çünkü "
            "ajans metinleri ve küçük değişikliklerle yeniden yazılan başlıklar tek "
            "bir olayı olduğundan görünür gösterebilir. Buna karşılık çok geniş "
            "eşleştirme farklı editoryal tercihleri silebilir. Ölçülü uzaklık eşiği "
            "ile on dört günlük pencere bu iki riski dengelemek için kullanılmıştır. "
            "Dışlama günlüğü çıkarılan ve korunan kayıtlar arasındaki bağı sakladığı "
            "için kararın etkisi güvene bırakılmadan denetlenebilir."
        ),
        paragraph(
            "360 kayıttan oluşan ayrı URL çözümleme örneklemi başka bir amaca hizmet "
            "etmiştir. Keşfedilen bağlantıların üç yıl boyunca yerel olarak "
            "çıkarılabilir haber metnine ulaşıp ulaşmadığını sınamıştır. 348 başarılı "
            "çözümleme, toplama sırasında örneklenen bağlantıların çoğunun "
            "kullanılabilir olduğunu gösterir; ancak ana analiz birimi başlık olarak "
            "kalmıştır. Böylece çalışma tüm veri kümesinde tutarlı toplanan birimle uyumunu "
            "korur ve eksik-tam haber gövdelerini birbirine karıştırmaz."
        ),
        heading("3.4. Çerçeve kodlama ve geçerlik sınırı", 2),
        paragraph(
            "Kodlama kılavuzu on baskın kategori tanımlar: teknolojik yenilik; "
            "ekonomik fırsat; iş gücü; eğitim; etik; güvenlik ve yanlış bilgi; "
            "düzenleme; kültür; bilim ve sağlık; diğer/karma. Her kategori kavramsal "
            "tanım, dâhil etme, dışlama, sınır ve ayrım ölçütlerine sahiptir. Bununla "
            "birlikte hiçbir insan kodlama yapmamıştır. 180 kayıtlık form boştur; "
            "ikinci kodlayıcı ve güvenilirlik katsayısı yoktur."
        ),
        paragraph(
            "Baskın çerçeve düzeni, birden fazla tema mümkün olduğunda kodlayıcının "
            "başlığın anlamını öncelikle nasıl örgütlediğini belirlemesini ister. "
            "Bu mekanik bir anahtar sözcük görevi değildir. Şirket adı, merkezdeki "
            "soruna göre yenilik, ekonomi, emek, düzenleme ya da etik anlatısının "
            "parçası olabilir. Bu nedenle kılavuz yalnızca kısa tanımlar değil, "
            "komşu kategorileri birbirinden ayıran sınır kuralları ve karşılaştırmalı "
            "örnekler içerir."
        ),
        paragraph(
            "Deterministik sözlük yalnızca hattı sınamak üzere zayıf etiket "
            "üretmiştir. Bu etiketler TF-IDF modeline de giren sözcüklere "
            "dayandığından hedef-özellik döngüsü vardır. Dolayısıyla zayıf etiket "
            "sıklıkları, yıl karşılaştırmaları, sınıf ölçütleri ve özellik ağırlıkları "
            "gerçek gazetecilik çerçevesi kanıtı değildir."
        ),
        paragraph(
            "Boş insan kodlama formu, yapılmamış çalışmanın benzetilmiş yargılarla "
            "doldurulması yerine açık kanıtı olarak korunmuştur. Geçerli sonraki "
            "turda kodlayıcılar önce bağımsız çalışmalı, belirsizliği kaydetmeli ve "
            "uyuşmazlıkları ancak ilk güvenilirlik tahmini korunduktan sonra "
            "tartışmalıdır. Uyum, destek yeterliyse hem genel hem kategori düzeyinde "
            "raporlanmalıdır. Uzlaştırılmış etiketler eğitime girebilir; nihai test "
            "kümesi ise model geliştirmeden ayrı tutulmalıdır."
        ),
        paragraph(
            "Bu sınır güncel sonuçların yazımını da değiştirir. Zayıf etiketler "
            "yazılım hatalarını bulmak, sınıf dengesizliğini görmek ve değerlendirme "
            "hattının baştan sona çalışmasını sınamak için yararlıdır. Yorumu "
            "atlamanın yolu değildir. Ayrımın model puanlarından önce belirtilmesi, "
            "hedefin anlamını sınıflandırıcının görünen karmaşıklığından öne alır."
        ),
        heading("3.5. Konu modelleme", 2),
        paragraph(
            "Belge birimi normalleştirilmiş başlıktır. `paraphrase-multilingual-"
            "MiniLM-L12-v2` çok dilli cümle modeliyle gömmeler üretilmiş ve "
            "BERTopic'in UMAP-HDBSCAN hattıyla gruplanmıştır. Temel çözüm sabit "
            "rastgele tohum (20260726), 19 minimum küme büyüklüğü ve belgelenmiş "
            "Türkçe durak sözcükleri kullanır. Marka ve kuruluş adları, haber "
            "gündeminin parçası oldukları için gürültü sayılarak silinmemiştir. "
            "Gömme, boyut indirgeme, kümeleme ve vektörleştirme ayarlarının tamamı "
            "`supplementary/model_parameters.csv` dosyasında verilmiştir."
        ),
        paragraph(
            "Konu adları anahtar sözcüklerle üç temsilci başlığın birlikte "
            "incelenmesiyle önerilmiştir. İnceleme yapay zekâ destekli ve insan "
            "yazar onaysız olduğundan adlar geçicidir. Duyarlılık modeli minimum "
            "küme büyüklüğünü 19'dan 29'a çıkarmıştır; düzeltilmiş Rand indeksi iki "
            "çözümde de aykırı olmayan kayıtlarla hesaplanmıştır."
        ),
        paragraph(
            "Sezgisel olarak model önce benzer anlamsal profile sahip başlıkları "
            "birbirine yaklaştırır, ardından bu uzaydaki yoğun bölgeleri arar. "
            "Başlangıçta zorunlu bir konu sayısı belirlemez ve yalıtılmış başlıkları "
            "aykırı bırakabilir. Her haberin büyük ve yinelenen bir temaya doğal "
            "olarak girmediği değişken bir gündem için bu özellik yararlıdır. Aykırı "
            "kategori bu nedenle en yakın kümeye zorlanacak veri değil, sonucun bir "
            "parçası olarak ele alınır."
        ),
        paragraph(
            "Adlandırma kümelemeden sonra yapılmıştır; çünkü ürün ekosistemi, hukuki "
            "zarar ya da kültürel üretim gibi etiketler algoritmanın doğal çıktısı "
            "değil yorumlayıcı özetlerdir. Anahtar sözcükler kümeyi ayıran terimleri, "
            "temsilci başlıklar ise bu terimlerin bağlamda nasıl kullanıldığını "
            "gösterir. İkisini birlikte okumak çarpıcı tek bir sözcükten hareketle "
            "konu adlandırma riskini azaltır. Destekleyici malzemenin paylaşılması, "
            "okurun kümeyi kaybetmeden etikete itiraz edebilmesini sağlar."
        ),
        paragraph(
            "Duyarlılık çalışması sınırlı fakat önemli bir soru sorar: Bir küme için "
            "gerekli minimum büyüklük ölçülü biçimde değiştiğinde başlık kümelerinin düzeni "
            "büyük ölçüde değişiyor mu? Buradaki yüksek uyum genel yapıya güveni "
            "destekler; çözümün tek doğru çözüm olduğunu kanıtlamaz. Başka gömme "
            "modelleri, sorgu stratejileri, zaman pencereleri ya da tam metinler "
            "başka bir savunulabilir harita üretebilir."
        ),
        heading("3.6. Sınıflandırma ve değerlendirme", 2),
        paragraph(
            "Çoğunluk sınıfı, TF-IDF ve dengeli lojistik regresyon, TF-IDF ve "
            "doğrusal SVM ile donmuş DistilBERTurk temsilleri üzerinde lojistik "
            "sonda karşılaştırılmıştır. Öğrenilen bütün adımlar eğitim bölmesiyle "
            "sınırlandırılmış, dönüştürücüye ince ayar yapılmamıştır. Başarım ayrı "
            "test kümesinde değerlendirilmiş; seyrek kategorilerin de büyük sınıf "
            "kadar hesaba katılması için macro-F1 öne çıkarılmıştır. Güven aralıkları "
            "1.000 tohumlu bootstrap örneklemesinden üretilmiş, ayrıntılı ayarlar "
            "ek dosyada sunulmuştur."
        ),
        paragraph(
            "Çoğunluk temeli, modelin her seferinde en büyük kategoriyi seçmenin "
            "ötesine geçip geçmediğini sorar. Lojistik regresyon ile doğrusal SVM "
            "şeffaf sözcüksel yaklaşımlardır: İkisi de ağırlıklı sözcük örüntülerini "
            "öğrenir, fakat karar sınırlarını farklı kurar. DistilBERTurk sondası, "
            "kodlayıcı sabitken ön eğitimli bağlamsal temsillerin yararlı ayrımlar "
            "taşıyıp taşımadığını sınar. Modeller birlikte, tek bir mimarinin her "
            "durumda üstün olduğu iddiasından çok kademeli bir tanılama sunar."
        ),
        paragraph(
            "Macro-F1'e öncelik verilmesinin nedeni modelin sürekli diğer/karma "
            "kategorisini seçerek kabul edilebilir görünen accuracy üretme "
            "olasılığıdır. Makro ortalama her kategoriye eşit ağırlık vererek küçük "
            "sınıflardaki başarısızlığı görünür kılar. Karmaşıklık matrisi hangi "
            "kategorilerin birbiriyle değiştirildiğini somutlaştırır. Gelecekteki "
            "insan etiketli analizde bu hatalar, kategorileri üreten kodlama "
            "kararlarıyla birlikte okunmalıdır."
        ),
        paragraph(
            "Açıklanabilirlik de aynı tanısal ruhla kullanılmıştır. Olumlu sözcüksel "
            "ağırlıklar doğrusal modeli zayıf etikete hangi sözcüklerin ittiğini "
            "göstererek döngüsel kuralları veya tesadüfi kestirmeleri bulmaya yardım "
            "edebilir. Sistemin başlığı nasıl anladığına ilişkin içsel ve nedensel "
            "bir anlatı sunmaz. Amaç insan benzeri makine aklı öyküsü kurmak değil, "
            "kalite kontrolü ve eleştirel incelemedir [29], [30]."
        ),
        heading("3.7. Etik ve tekrarlanabilirlik", 2),
        paragraph(
            "Çalışma kamusal haber ve kurumsal üstveri kullanır; kişisel kullanıcı "
            "verisi ve katılımcı yoktur. Bunun kurumsal etik gerekliliğini "
            "kendiliğinden ortadan kaldırdığı varsayılmamış; teyit gerçek yazarlara "
            "bırakılmıştır. Paylaşılan veri kümesinde başlık, tarih, kaynak, URL, hash ve "
            "türetilmiş değişkenler; pakette kod, parametre, tohum ve dışlama "
            "günlükleri yer alır."
        ),
        paragraph(
            "Burada tekrarlanabilirlik yalnızca son elektronik tablonun paylaşılması "
            "değildir. Sorgudan dâhil etmeye, temizlenmiş başlıktan kümeye, geçici "
            "etiketten ayrı test tahminine kadar izlenebilir bir yol gerektirir. "
            "Ara sayılar, dışlama nedenleri, hash değerleri, parametreler, ortam "
            "sürümleri ve rastgele tohumlar bu nedenle korunmuştur. Böylece bağımsız "
            "okur, değişen veri erişiminden kaynaklanan farkla analitik tercih "
            "değişikliğinden kaynaklanan farkı ayırabilir."
        ),
        paragraph(
            "Etik ölçülülük dağıtılabilir paketi de şekillendirir. Kamusal erişim "
            "telif ve bağlam sorumluluklarını ortadan kaldırmaz. Yerel çıkarılan "
            "haber gövdeleri yeniden dağıtılmamış, kişisel kullanıcı verileri "
            "tasarımın dışında tutulmuş ve yazar bilgisi yokken kurumsal etik durumu "
            "uydurulmamıştır. Bu tercihler açıklığı gerçekten mevcut kanıt ve "
            "izinlerle orantılı tutar."
        ),
        heading("3.8. Analiz ve raporlama stratejisi", 2),
        paragraph(
            "Analiz betimlemeden yoruma doğru ilerlemiştir. Önce veri akış sayıları "
            "ve zaman dağılımı incelenerek veri kümesinin ne içerdiği kurulmuştur. "
            "Ardından konu yaygınlığı, anahtar sözcükler ve temsilci başlıklar birlikte "
            "okunmuş; önemin yalnızca küme büyüklüğüyle belirlenmesine izin "
            "verilmemiştir. Büyük küme tekrarlanan görünürlüğü gösterir; küçük küme "
            "ise hukuki sorumluluk, emek ya da yerel dil gelişimi gibi toplumsal "
            "açıdan önemli sorunu ayırabilir."
        ),
        paragraph(
            "Zamansal sayılar Türkiye'deki toplam haber üretiminin tahmini değil, "
            "keşif verimi olarak raporlanmıştır. Bu ifade kozmetik değil içerikseldir. "
            "Bir artış daha fazla haberi, daha fazla indekslenmiş haberi, sorgularla "
            "değişen uyumu ya da bunların birleşimini yansıtabilir. Analiz bu nedenle "
            "gözlenen seyri betimler ve görünmeyen tek bir nedeni atamak yerine olası "
            "yorumları sınırlarıyla tartışır."
        ),
        paragraph(
            "Konu yorumu iki parçalı yürütülmüştür. İlk parça ayırt edici terim ve "
            "temsilci başlıklardan hareketle kümenin ne hakkında olduğunu sorar. "
            "İkinci parça nasıl bir kamusal ilişkiyi mümkün kıldığını inceler: Yapay "
            "zekâyla ürün, araç, arkadaş, maliyet, tehdit, kurumsal proje ya da "
            "yönetişim nesnesi olarak mı karşılaşılır? Bu ikinci okuma BERTopic'in "
            "ürettiği başka değişken değil, açıkça iletişim kuramsal yorumdur."
        ),
        paragraph(
            "Aynı disiplin yokluk için de geçerlidir. Küçük ya da görünmeyen küme "
            "bir sorunun Türkiye'deki kamusal tartışmada bulunmadığını kanıtlayamaz; "
            "çünkü gözlenebilir alanı sorgu ve indeks belirler. Aykırı kayıtlar da "
            "anlamsız sayılamaz. Bazıları seyrek fakat önemli haberleri, bazıları "
            "dil bakımından alışılmadık veya büyük gruplara yeterince benzemeyen "
            "başlıkları temsil edebilir. Çalışma hacimlerini raporlar, hepsine tek "
            "bir artık anlam yüklemez."
        ),
        paragraph(
            "Model tanılamaları konu bulgularından sonra sunulmuştur; böylece geçerli "
            "ampirik katkısı betimsel olan çalışmanın görünür merkezi hâline gelmez. "
            "Puanlara temel modeller, sınıf dengesizliği, güven aralıkları ve hata "
            "örüntüleri eşlik eder. Daha önemlisi, zayıf etiket kullanan her tablo ve "
            "şekil geçici olarak adlandırılır. Bu raporlama sırası bir sayıyı ona "
            "anlam veren koşullardan koparmayı zorlaştırır."
        ),
        paragraph(
            "Son olarak İngilizce ve Türkçe makaleler aynı analiz nesnelerinden "
            "üretilmiştir. Sayılar, yüzdeler, model adları, güven aralıkları ve atıf "
            "numaraları sürümler arasında denetlenmiştir. Anlatım her dilin akışına "
            "uyarlanmış, sözcüğü sözcüğüne çeviri yapılmamıştır; ancak gözlenen "
            "sonuç, yorumlayıcı çıkarım ve tamamlanmamış insan doğrulaması arasındaki "
            "sınır aynı tutulmuştur. İfade değişikliğinin iddia gücünü sessizce "
            "değiştirmemesi iki dilli araştırma tasarımının parçasıdır."
        ),
        paragraph(
            "Altı araştırma sorusu bu nedenle açık durdurma kurallarıyla "
            "eşleştirilmiştir. RQ1 veri akışı, konu çözümü ve duyarlılık analizi "
            "belgelendiğinde ilerleyebilir. Gerekli insan çerçevesi değişkeni "
            "bulunmadığı için RQ2-RQ4 içeriksel tablolardan önce durur. RQ5-RQ6 ise "
            "yalnızca teknik hattı sınayacak kadar ilerler ve her aşamada tanısal "
            "olarak işaretlenir. Böylece mevcut çıktının başka bir soruya cevapmış "
            "gibi kullanılma eğilimi azaltılır."
        ),
        paragraph(
            "Sayısal konu özetine nitel bir denetim eşlik etmiştir. Her kümede "
            "anahtar sözcükler, temsilci ve rastgele seçilmiş başlıklarla "
            "karşılaştırılarak önerilen adın yalnızca birkaç çarpıcı örneği anlatıp "
            "anlatmadığı incelenmiştir. Belirsiz kümelere ihtiyatlı tanımlar verilmiş, "
            "destekleyici başlıklar yazar incelemesi için korunmuştur. Bu denetim "
            "yapay zekâ destekli olduğundan şeffaflığı artırır, fakat nihai insan "
            "onayının yerini almaz."
        ),
        paragraph(
            "Raporlama stratejisi, ölçülen örüntüden iletişimsel yoruma geçerken "
            "göstermektedir, düşündürmektedir ve şöyle okunabilir gibi sınırlı "
            "fiilleri tercih eder. Daha güçlü fiiller doğrudan işlem ve sayımlara "
            "ayrılır: Hat kayıt bulmuş, filtre öğe çıkarmış, model küme üretmiştir. "
            "Bu ayrım belirsizliği yalnızca sınırlılıklar bölümüne hapsetmek yerine "
            "makalenin dilbilgisinde görünür kılar."
        ),
        paragraph(
            "Başlığın ortak birim olarak seçilmesi yayıncılar ve yıllar arasında "
            "karşılaştırılabilirliği destekler. Haber gövdeleri erişim, uzunluk, sayfa "
            "tasarımı ve çıkarım kalitesi bakımından büyük ölçüde değişirken keşfedilen "
            "her kayıt bir başlık taşır. Karar bağlamsal derinlikten vazgeçerek tutarlı "
            "bir gözlem alanı kazanır. Çalışma bu ödünleşimi gizlemek yerine araştırma "
            "nesnesinin parçası sayar: Dijital haberin dikkati ilk kez istediği yoğun "
            "mesajları inceler."
        ),
        paragraph(
            "Yayıncı bilgisi keşif kaydında sunulduğu biçimde korunmuş ve ihtiyatla "
            "normalleştirilmiştir. Kuruluş adları değişebilir, ortak yayıncılık "
            "yazarlığı bulanıklaştırabilir ve görünen kaynak haberi ilk üreten kurumu "
            "göstermeyebilir. Bu nedenle kaynak düzeyindeki çerçeve karşılaştırmaları "
            "RQ3 ile ertelenmiştir. Güncel kaynak dağılımı yayınları sıralamak veya "
            "editoryal tutum atfetmek için değil, yalnızca çeşitlilik ve yoğunlaşmayı "
            "betimlemek için kullanılır."
        ),
        paragraph(
            "Tam iş akışı gelecekteki insan doğrulamasını yeniden başlangıç değil "
            "mevcut çalışmanın uzantısı yapacak biçimde kurulmuştur. Örneklenmiş "
            "kodlama formu sabit kayıt kimliklerini ve tabakaları taşır; model hatları "
            "insan etiketleriyle değiştirmeyi kabul eder; tablo ve şekiller ortak "
            "analiz nesnelerinden üretilir. Kodlama ve güvenilirlik koşulları "
            "sağlandığında yanıtsız sorular veri kümesi sessizce değiştirilmeden ve önceki "
            "yöntem kaydı yeniden yazılmadan çalıştırılabilir."
        ),
        heading("4. Bulgular"),
        heading("4.1. Veri kümesinin betimsel özellikleri", 2),
        paragraph(
            "Nihai veri kümesi 2023'ten 387 (%20,2), 2024'ten 461 (%24,1) ve 2025'ten "
            "1.065 (%55,7) başlık içerir. En yüksek aylık keşif sayıları Aralık "
            "2025'te 136, Kasım'da 130 ve Ekim'de 126'dır. Bunlar tüm Türkiye "
            "haberlerinin gerçek hacmini değil, indeks keşif verimini betimler. "
            "İlk on iki adlandırılmış kaynak %49,2, diğer kaynaklar birlikte %50,8 "
            "pay almıştır."
        ),
        paragraph(
            "Bir haber seyri olarak okunduğunda bu dağılım, üretken yapay zekânın "
            "istisnai bir yenilik olmaktan çıkıp yinelenen bir editoryal alana "
            "dönüştüğünü düşündürür. 2025 sonundaki yoğunluk kısmen indeksleme "
            "etkisi taşıyabilir; yine de yeni modellerin, entegrasyonların ve kullanım "
            "biçimlerinin ne kadar sık haber olayı üretebildiğini gösterir. Başlık derlemi bu "
            "yönüyle düzenli bir kamu politikası tartışmasından çok olay güdümlü bir "
            "ürün ekolojisine benzemektedir."
        ),
        figure_block(
            "Şekil 2. Dâhil edilen başlıkların aylık dağılımı.",
            "figure_2_monthly_distribution_tr.png",
            14.8,
        ),
        heading("4.2. Konu modelleme bulguları", 2),
        paragraph(
            "BERTopic 19 küme ve 226 aykırı kayıt (%11,8) üretmiştir. En büyük üç "
            "küme Google Gemini sürümleri ve ekosistemi (343; %17,9), ChatGPT "
            "kullanımı, rehberleri ve özellikleri (216; %11,3) ile sesli ya da "
            "sosyal etkileşim özellikleridir (198; %10,4). Bu üç küme incelenen başlıkların %39,6'sını "
            "oluşturur. Daha küçük kümeler rakip asistanları, Türkçe büyük dil "
            "modellerini, OpenAI yönetimini, görsel üretim akımlarını, hukuki "
            "zararları, karşılaştırmaları, Copilot'u, ticarileştirmeyi ve "
            "kesintileri ayırmıştır."
        ),
        paragraph(
            "Gemini ve ChatGPT'nin görünürlüğü salt marka sayımından daha fazla şey "
            "söyler. Üretken yapay zekânın kamusal görünürlüğü çoğu zaman okurun "
            "deneyebileceği, karşılaştırabileceği ya da gündelik hayatına katabileceği "
            "adlandırılmış arayüzlere bağlanmıştır. Rehber türü başlıklar soyut bir "
            "teknolojiyi eyleme çevirir: Nasıl kullanılacağı, neyin değiştiği ve hangi "
            "özelliğin erişime açıldığı anlatılır. Haber böylece yeniliği yalnızca "
            "duyurmaz, gündelikleştirilmesine de aracılık eder."
        ),
        paragraph(
            "Sesli ve sosyal etkileşim kümesi başka bir katman ekler. Konuşma, "
            "dinleme, arkadaşlık ya da daha doğal etkileşim anlatıları yapay zekâyı "
            "tanıdık insan rolleri ve ilişkilerine yaklaştırır. Buna karşılık hukuki "
            "zarar, kesinti, abonelik ve ticarileştirme kümeleri kolaylığın çatışma, "
            "başarısızlık veya maliyetle karşılaştığı noktaları görünür kılar. Türkçe "
            "büyük dil modeli kümesi de yerel bir soru açar: Sistemleri kim kuruyor, "
            "hangi dili ne ölçüde anlıyorlar ve küresel yenilik ulusal kapasiteye "
            "nasıl çevriliyor?"
        ),
        paragraph(
            "Alternatif çözüm 16 konu ve %13,0 aykırı oranı üretmiştir. İki "
            "çözümde de aykırı olmayan 1.664 kayıt için düzeltilmiş Rand indeksi "
            "0,963'tür. Bu sonuç sınanan değişikliğe karşı yapısal kararlılığı "
            "destekler; konu adlarını veya farklı gömme/örnekleme kararlarını "
            "doğrulamaz."
        ),
        figure_block(
            "Şekil 3. On dokuz BERTopic kümesinin dağılımı.",
            "figure_3_topic_distribution_tr.png",
            15.2,
        ),
        table_block(
            "Tablo 2. En büyük BERTopic kümeleri (19 konuluk tam tablo ayrı sunulmuştur).",
            pd.read_csv(DIRS["results"] / "topic_model_results.csv")
            .query("topic_id != -1")
            .sort_values("document_count", ascending=False)
            .head(10)[
                ["topic_id", "topic_label_tr", "document_count", "percent"]
            ]
            .rename(
                columns={
                    "topic_id": "No",
                    "topic_label_tr": "Geçici konu tanımı",
                    "document_count": "n",
                    "percent": "%",
                }
            ),
        ),
        heading("4.3. Geçici çerçeve çıktıları", 2),
        paragraph(
            "Zayıf etiketleyici 900 kaydın 472'sini (%52,4) diğer/karma, 137'sini "
            "(%15,2) teknolojik yenilik, 75'ini (%8,3) ekonomik fırsat ve 71'ini "
            "(%7,9) iş gücü olarak atamıştır. Diğer kategorilerin her biri %4,7'nin "
            "altındadır. Bu değerler yalnızca kural kapsamını tanılar ve RQ2'yi "
            "yanıtlamaz. En düşük beklenen hücresi 1,62 olan ki-kare tanılamasının "
            "varsayımı sağlanmamış; p=0,0288 ve düzeltilmiş Cramér V=0,085 "
            "çıkarımsal yorumlanmamıştır."
        ),
        heading("4.4. Model karşılaştırması", 2),
        paragraph(
            "135 kayıtlık testte çoğunluk modeli 0,526 accuracy fakat yalnızca "
            "0,069 macro-F1 elde etmiştir. TF-IDF ve doğrusal SVM'nin accuracy'si "
            "0,519, macro-F1'i 0,390'dır (%95 bootstrap GA 0,254-0,482). Lojistik "
            "regresyon 0,293 macro-F1; donmuş DistilBERTurk sondası 0,244 accuracy "
            "ve 0,196 macro-F1 üretmiştir. Seyrek SVM sözlük hedefiyle sınıflar "
            "arasında en yüksek uyumu göstermiştir; bu, hedeflerin yüzey "
            "sözcüklerine dayanmasıyla uyumludur."
        ),
        table_block(
            "Tablo 3. Geçici zayıf etiketlere karşı sınıflandırma başarımı.",
            pd.read_csv(DIRS["results"] / "model_performance.csv")
            .assign(
                model=lambda d: d["model"].map(MODEL_DISPLAY),
                accuracy=lambda d: d["accuracy"].round(3),
                macro_precision=lambda d: d["macro_precision"].round(3),
                macro_recall=lambda d: d["macro_recall"].round(3),
                macro_f1=lambda d: d["macro_f1"].round(3),
                weighted_f1=lambda d: d["weighted_f1"].round(3),
            )[
                [
                    "model", "accuracy", "macro_precision", "macro_recall",
                    "macro_f1", "weighted_f1",
                ]
            ].rename(
                columns={
                    "model": "Model",
                    "accuracy": "Acc.",
                    "macro_precision": "Macro-P",
                    "macro_recall": "Macro-R",
                    "macro_f1": "Macro-F1",
                    "weighted_f1": "Weighted-F1",
                }
            ),
        ),
        heading("4.5. Hata ve açıklanabilirlik", 2),
        paragraph(
            "Doğrusal SVM 65 hata yapmıştır. En sık karmaşalar diğer/karma "
            "etiketinin iş gücü olarak tahmini (8), teknolojik yeniliğin diğer/karma "
            "olarak tahmini (7), iş gücünün diğer/karma olarak tahmini (6) ve "
            "diğer/karmanın teknolojik yenilik olarak tahminidir (6). Eğitim ve "
            "düzenleme küçük test tabakalarında sıfır F1 üretirken ekonomik fırsat "
            "0,737 F1'e ulaşmıştır."
        ),
        paragraph(
            "SVM katsayıları sınıfa özgü olumlu sözcüksel özellikler sunmuştur; "
            "ancak bunlar sözlük çıktılarını taklit eden doğrusal yüzeyin "
            "özellikleridir. Nedensel etki veya anlamsal akıl yürütme göstermez. "
            "Şekil 4 bu nedenle geçerlik kanıtı değil tanısal çıktı olarak sunulur."
        ),
        figure_block(
            "Şekil 4. En iyi zayıf etiket tanılama modelinin karmaşıklık matrisi.",
            "figure_5_confusion_matrix_tr.png",
            13.2,
        ),
        heading("5. Tartışma"),
        heading("5.1. İletişim kuramı açısından yorum", 2),
        paragraph(
            "Konu haritası keşif sonuçlarının markalı ürün döngüleri ve gündelik "
            "kullanım olanakları çevresinde güçlü biçimde düzenlendiğini gösterir. "
            "Gemini sürümleri, ChatGPT rehberleri, sesli etkileşim, rakip asistanlar "
            "ve model güncellemeleri büyük kümeleri oluşturur. Hukuki zarar, gelir, "
            "abonelik, kültürel üretim ve Türkçe model kümeleri gündemin yalnızca "
            "teknik olmadığını ortaya koyar."
        ),
        paragraph(
            "Bu örüntü markalı görünürlük biçimi olarak okunabilir. Şirket ve ürün "
            "adları yalnızca haberin içindeki aktörler değildir; keşfedilebilir "
            "gündemin önemli bölümlerini düzenler. Böyle bir görünürlük, geniş bir "
            "toplumsal dönüşümü sürüm, özellik karşılaştırması ve hizmet güncellemesi "
            "dizisine daraltabilir. Bununla birlikte küçük kümeler bütünüyle tanıtımcı "
            "bir okumayı engeller: Hukuk, emek, kültür, yerel dil, arıza ve ödeme "
            "meseleleri karşı akımlar olarak varlığını korur."
        ),
        paragraph(
            "Bu kümeler doğrudan fırsat veya risk çerçevesine çevrilemez. Bir ürün "
            "duyurusu kümesi aynı anda tanıtıcı, eleştirel, ekonomik ve yönetişimsel "
            "yorumlar içerebilir. Çerçeveleme konu benzerliğinden çok sorun tanımı "
            "ve değerlendirmeyle ilgilidir. Dolayısıyla kararlı BERTopic çözümüne "
            "rağmen RQ2-RQ4 açık kalmaktadır."
        ),
        heading("5.2. Karşılaştırma ve yöntemsel sonuçlar", 2),
        paragraph(
            "Yenilik, zarar, ekonomi ve kültür konularının birlikte bulunması, önceki "
            "ulusal ve karşılaştırmalı çalışmalardaki heterojen yapay zekâ "
            "temsilleriyle uyumludur [9]-[13], [18]. Bununla birlikte dönem, sorgu, "
            "birim ve indeks kapsamı farklılıkları nedeniyle Türkiye haberlerinin "
            "başka sistemlerden daha iyimser ya da risk odaklı olduğu ileri "
            "sürülemez."
        ),
        paragraph(
            "Bulgular birlikte düşünüldüğünde teknoloji gazeteciliği bir kültürel "
            "çeviri alanı olarak görünür. Teknik değişimi yararlılık, yenilik, "
            "yakınlık, maliyet, zarar ve denetim gibi tanınabilir sorulara dönüştürür. "
            "Konu haritası bu konuşmaların nerede toplandığını gösterir; gazetecilerin "
            "bunları nasıl değerlendirdiğini, hangi çözüm ve sorumlulukları öne "
            "çıkardığını belirlemek içinse insan çerçeve kodlaması hâlâ gereklidir."
        ),
        paragraph(
            "Model karşılaştırması önemli bir uyarı sunar: Hedef küçük, dengesiz ve "
            "sözlükten türetilmişse dönüştürücü otomatik olarak üstün değildir. "
            "SVM avantajı daha derin geçerlikten çok hedef-özellik hizalanmasını "
            "yansıtabilir. İnsan kodlaması sınıf sınırlarını, diğer/karma payını ve "
            "model sıralamasını değiştirebilir."
        ),
        heading("6. Sonuç"),
        heading("6.1. Temel sonuçlar ve katkılar", 2),
        paragraph(
            "RQ1 için keşif yoluyla oluşturulan 1.913 başlık, 19 kararlı konu ve aykırı kayıtlar "
            "üretmiştir. Ürün ekosistemleri ile kullanıcıya dönük özellikler en "
            "görünür kümelerdir; yönetişim, zarar, ekonomi, kültürel üretim ve yerel "
            "dil modeli gelişimi daha küçük ayrı gündemlerdir. Sonuç, tüm Türkiye "
            "haberlerinin sayımı değil, sınırları açık bir başlık derleminin "
            "tekrarlanabilir haritasıdır."
        ),
        paragraph(
            "Daha geniş anlatı, uzlaşı olmadan gündelikleşmedir. Üretken yapay zekâ "
            "rehberler, entegrasyonlar ve konuşmaya dayalı özelliklerle sıradanlaşır; "
            "zarar, yönetişim, çalışma, kültür ve yerel kapasite haberleriyle de "
            "tartışmalı kalır. Türkiye'deki dijital haber keşfi teknolojiyi ne tek "
            "parça bir devrim ne de tek biçimli bir tehdit olarak sunar; dikkat için "
            "yarışan değişken ürünler ve toplumsal sorular bütünü olarak görünür kılar."
        ),
        paragraph(
            "RQ2-RQ6 bakımından doğru sonuç koşulludur. İnsan kodlu çerçeve "
            "bulunmadığı için içeriksel dağılım, kaynak ilişkisi, konu-çerçeve "
            "bağlantısı, geçerli sınıflandırma başarımı ve sözcük düzeyinde çerçeve "
            "açıklaması ileri sürülemez. Paket bu soruları tamamlamak için kılavuz, "
            "boş tabakalı form, temel modeller, BERTurk protokolü ve hata dosyalarını "
            "sunmaktadır."
        ),
        heading("6.2. Sınırlılıklar ve gelecek araştırma", 2),
        paragraph(
            "Kapsam Google News indeksine, sorgu sözcüklerine, silinen sayfalara ve "
            "GDELT hız sınırı hatasına bağlıdır. Başlıklar tam metin nüansını "
            "taşımaz; ajans kopyaları başlık tekilleştirmesinden kaçabilir; dil "
            "algılama hata yapabilir; konu çözümleri gömme ve yoğunluk parametrelerine "
            "duyarlıdır; marka ve kaynak adları modelleri etkileyebilir; sınıflar "
            "dengesizdir; gözlenen ilişkiler nedensellik kurmaz. 2025 yoğunluğu "
            "evren eğilimi sayılmamalıdır."
        ),
        paragraph(
            "Sonraki adım gerçek ve körlenmiş kodlamadır. Yazarlar insan "
            "kodlayıcılar belirlemeli, en az %20 örtüşmeyi bağımsız kodlamalı, uyumu "
            "sonradan şişirmeden raporlamalı, uyuşmazlıkları uzlaştırmalı ve insan "
            "etiketli test kümesini kilitlemelidir. Ancak bundan sonra RQ2-RQ6 "
            "ampirik iddia olarak yeniden kurulabilir."
        ),
        heading("Çıkar Çatışması Beyanı"),
        paragraph(
            "[GERÇEK YAZARLAR TARAFINDAN DOLDURULMALIDIR. Bu taslakta çıkar "
            "çatışması beyanı uydurulmamıştır.]"
        ),
        heading("Teşekkür"),
        paragraph("[YAZARLAR TARAFINDAN DOLDURULMALI VEYA ÇIKARILMALIDIR.]"),
        heading("Yazar Katkıları"),
        paragraph(
            "[YAZAR ADI]: [KAVRAMSALLAŞTIRMA / YÖNTEM / KODLAMA / YAZIM / "
            "DANIŞMANLIK KATKILARI GERÇEK YAZARLARCA DOLDURULMALIDIR.]"
        ),
        heading("Veri Kullanılabilirliği Beyanı"),
        paragraph(
            "Paket keşif üstverisi, başlık, tarih, kaynak, URL, türetilmiş "
            "değişken, dışlama günlüğü ve hash değerlerini içerir. Telifli tam "
            "metinler yeniden dağıtılmaz. Yazarlar gönderim öncesinde kalıcı depo "
            "URL'si ve lisans eklemelidir."
        ),
        heading("Kod Kullanılabilirliği Beyanı"),
        paragraph(
            "Çalıştırılabilir betikler, sabit bağımlılıklar, parametreler ve "
            "tohumlar yerel tekrarlanabilirlik paketindedir. Gönderim öncesinde "
            "kalıcı depo URL'si eklenmelidir."
        ),
        heading("Etik Beyanı"),
        paragraph(
            "Çalışma kamusal haber ve kurumsal üstveriyi incelemiş, kişisel "
            "kullanıcı verisi toplamamış ve katılımcı kullanmamıştır. Uygulanabilir "
            "kurumsal etik veya muafiyet kararı sunulmamıştır; yazarlarca teyit "
            "edilmelidir ve onay numarası iddia edilmemektedir."
        ),
        heading("Üretken Yapay Zekâ Kullanım Beyanı"),
        paragraph(
            "OpenAI Codex (GPT-5 ailesi; kesin sunucu derlemesi oturuma "
            "açıklanmamıştır) 26 Temmuz 2026'da kod taslağı, iki dilli metin "
            "taslağı, düzen ve yapay zekâ destekli geçici konu adı önerileri için "
            "kullanılmıştır. Sayısal iddialar çalıştırılmış çıktılardan alınmış, DOI "
            "üstverisi Crossref/DataCite ve doi.org ile denetlenmiştir. Yapay zekâ "
            "yazar değildir; insan çerçeve doğrulaması ve son bilimsel inceleme "
            "beklemektedir."
        ),
    ]
    blocks = rewrite_turkish_literature_and_method(blocks)
    return abstract, blocks


def rewrite_turkish_literature_and_method(blocks: list[dict]) -> list[dict]:
    """Replace the Turkish literature/method section with native academic prose."""
    start = next(
        index
        for index, block in enumerate(blocks)
        if block["type"] == "heading"
        and block["text"] == "2. İlgili Çalışmalar ve Kuramsal Arka Plan"
    )
    end = next(
        index
        for index, block in enumerate(blocks)
        if block["type"] == "heading" and block["text"] == "4. Bulgular"
    )
    replacement = [
        heading("2. İlgili Çalışmalar ve Kuramsal Arka Plan"),
        heading("2.1. Yapay zekâ haberlerini çerçeveleme yaklaşımıyla okumak", 2),
        paragraph(
            "Haber medyası, yeni teknolojileri yalnızca duyuran bir aktarım kanalı "
            "değildir; aynı zamanda bu teknolojilerin ne anlama geldiğini, hangi "
            "sorunlarla ilişkilendirileceğini ve kimlerin sorumlu tutulacağını "
            "belirleyen başlıca toplumsal kurumlardan biridir. Entman'ın çerçeveleme "
            "yaklaşımında haber metni, gerçekliğin bazı yönlerini seçip öne çıkarırken "
            "diğer yönlerini geri planda bırakır [1]. Böylece bir gelişme yenilik, "
            "ekonomik fırsat, toplumsal tehdit ya da düzenleme sorunu olarak anlam "
            "kazanabilir. Üretken yapay zekâ söz konusu olduğunda bu seçim daha da "
            "önemlidir; çünkü teknoloji aynı anda bir tüketici ürünü, çalışma aracı, "
            "kültürel üretim ortamı ve kamusal denetim konusu olarak haberleşmektedir."
        ),
        paragraph(
            "Çerçeveleme, yalnızca haberde hangi sözcüklerin kullanıldığıyla değil, "
            "olayın nasıl bir neden-sonuç ilişkisi içinde kurulduğuyla ilgilidir. "
            "Örneğin yeni bir modelin hızını ve kullanım kolaylığını öne çıkaran "
            "başlık, okuru teknolojik ilerleme anlatısına davet eder. Aynı modeli "
            "telif hakkı, iş kaybı ya da yanlış bilgi bağlamında sunan başlık ise "
            "farklı bir sorun tanımı ve sorumluluk alanı oluşturur. Bu nedenle "
            "çerçeve, olumlu ya da olumsuz tondan daha kapsamlıdır. Duygu çözümlemesi "
            "metnin iyimser veya kaygılı sesini gösterebilir; ancak haberin neyi sorun "
            "olarak tanımladığını ve hangi çözümü ima ettiğini tek başına açıklayamaz "
            "[1], [11]."
        ),
        paragraph(
            "Gündem kurma yaklaşımı da bu tartışmayı tamamlamaktadır. McCombs ve "
            "Shaw'ın ortaya koyduğu üzere medyanın etkisi, insanlara yalnızca ne "
            "düşüneceklerini söylemesinden değil, hangi konular üzerinde düşünmeye "
            "yöneleceklerini belirlemesinden kaynaklanır [2]. Medya etkilerine ilişkin "
            "sonraki çalışmalar görünürlüğün, tekrarın ve yorumlayıcı vurgunun kamusal "
            "kavrayış üzerindeki rolünü ayrıntılandırmıştır [3], [4]. Bu açıdan bir "
            "ürün adının haber akışında sürekli tekrarlanması, açık bir övgü içermese "
            "bile önemlidir. Tekrar, belirli şirket ve uygulamaları yapay zekâ alanının "
            "doğal temsilcileri hâline getirebilir; başka aktör ve sorunların "
            "görünürlüğünü ise görece azaltabilir."
        ),
        paragraph(
            "Yapay zekâ haberleri üzerine yapılan araştırmalar, bu teknolojinin tek "
            "bir anlatı içinde sunulmadığını göstermektedir. Amerika Birleşik "
            "Devletleri'ndeki gazeteleri inceleyen çalışmalar ile otomasyon "
            "söylemine odaklanan araştırmalar; yenilik, ekonomik yarar, toplumsal "
            "risk ve sorumluluk anlatılarının aynı haber ortamında yan yana "
            "bulunabildiğini ortaya koymuştur [9], [10]. On iki ülkeyi kapsayan "
            "karşılaştırmalı inceleme de yapay zekânın farklı medya sistemlerinde "
            "benzer temalarla, fakat değişen ağırlıklarla haberleştirildiğini "
            "göstermektedir [12]. Türkiye üzerine yapılan çalışma ise olasılık ve "
            "sorun söylemlerinin birlikte işlediğine dikkat çekmektedir [13]. "
            "Dolayısıyla bu araştırma, haberleri baştan iyimser ya da karamsar olarak "
            "sınıflandırmak yerine, önce hangi konu alanlarının belirginleştiğini "
            "ortaya çıkarmayı amaçlamaktadır."
        ),
        paragraph(
            "Bu çalışmalar birlikte okunduğunda, fırsat ve risk anlatılarının "
            "birbirini dışlayan iki ayrı haber türü olmadığı görülmektedir. Aynı "
            "ürün duyurusu verimlilik ve erişilebilirlik vaadiyle sunulurken telif, "
            "gizlilik veya mesleki sorumluluk sorularını da gündeme getirebilir. "
            "Benzer biçimde düzenleme haberi yalnızca tehdide işaret etmez; güvenli "
            "kullanım için kurumsal bir çözüm beklentisi de üretir. Bu iç içelik, "
            "çerçeveleri birkaç anahtar sözcüğün varlığına indirgemeyi güçleştirir. "
            "Haber başlığındaki baskın vurgu ancak metnin tanımladığı sorun, öne "
            "çıkardığı aktör ve ima ettiği sonuç birlikte değerlendirilerek "
            "anlaşılabilir. Araştırmanın insan kodlamasına verdiği önem de buradan "
            "kaynaklanmaktadır."
        ),
        heading("2.2. Gazetecilik, ürün gündemi ve teknolojinin gündelikleşmesi", 2),
        paragraph(
            "Üretken yapay zekâ ile gazetecilik arasındaki ilişki iki yönlüdür. Haber "
            "kuruluşları bir yandan yapay zekâyı toplumsal bir gelişme olarak "
            "haberleştirirken, diğer yandan aynı teknolojiyi yazma, düzenleme, çeviri, "
            "öneri sistemi ve izleyici analizi gibi işlerde kullanmayı tartışmaktadır. "
            "ChatGPT'nin medya eğitimi üzerindeki etkisini ele alan çalışmalar [14], "
            "yapay zekâ ile gazetecilik arasındaki kurumsal ilişkiyi inceleyen "
            "araştırmalar [15] ve fırsatlarla sorunları birlikte değerlendiren "
            "sistematik derlemeler [16], gazeteciliğin bu süreçte yalnızca gözlemci "
            "olmadığını göstermektedir. Haber kurumu aynı zamanda kullanıcı, ekonomik "
            "aktör ve mesleki dönüşümün doğrudan tarafıdır."
        ),
        paragraph(
            "Bu ikili konum, yapay zekâ haberlerinin diline de yansımaktadır. Bir "
            "haber metni yeni bir uygulamanın özelliklerini anlatırken okura kullanım "
            "rehberi sunabilir; aynı zamanda gazetecilik mesleğinin geleceğine ilişkin "
            "bir kaygıyı da taşıyabilir. Dolayısıyla ürün, meslek ve toplumsal sonuç "
            "başlıkları birbirinden kesin çizgilerle ayrılmaz. Güncel çerçeveleme "
            "çalışmalarının vurguladığı temel nokta da budur: Teknik sınıflandırma, "
            "iletişimsel anlamı kendiliğinden vermez; model çıktısının kuramsal "
            "kavramlarla ilişkilendirilmesi gerekir [17]-[19]. Bu araştırmada konu "
            "kümeleri ile iletişimsel çerçevelerin ayrı tutulmasının nedeni, söz "
            "konusu kavramsal farktır."
        ),
        paragraph(
            "Dijital haberciliğin üretim ritmi, ürün duyurularına özel bir avantaj "
            "sağlamaktadır. Yeni bir modelin piyasaya çıkması, başka bir hizmete "
            "eklenmesi ya da yeni bir özellik kazanması; açık zamanı, aktörü ve adı "
            "olan kolay haberleştirilebilir olaylardır. Buna karşılık çalışanların, "
            "eğitimcilerin, sanatçıların veya hak ihlalinden etkilenen grupların "
            "deneyimleri daha dağınık olaylar üzerinden gündeme gelebilir. Bu nedenle "
            "ürün merkezli görünürlük yalnızca okur ilgisinin sonucu olarak "
            "yorumlanamaz; teknoloji şirketlerinin düzenli ve indekslenebilir haber "
            "olayı üretme kapasitesini de yansıtabilir."
        ),
        paragraph(
            "Ürün ve kullanım haberlerinin tekrarı, teknolojinin gündelikleşmesine "
            "aracılık eder. Kullanım rehberleri, abonelik karşılaştırmaları, sesli "
            "etkileşim özellikleri ve mevcut hizmetlere yapılan entegrasyonlar, "
            "üretken yapay zekâyı soyut bir teknolojiden gündelik kararların konusu "
            "olan bir araca dönüştürür. Okur bu haberlerde yapay zekâyla yalnızca "
            "geleceğe ilişkin bir vaat olarak değil; denenebilecek, satın alınabilecek, "
            "yönetilebilecek veya sorunları giderilebilecek bir hizmet olarak "
            "karşılaşır. Buna karşılık hukuk, emek, yanlış bilgi ve düzenleme haberleri "
            "bu normalleşmeye sınır çizer; teknolojik imkânın toplumsal açıdan "
            "kendiliğinden arzu edilir olmadığını hatırlatır."
        ),
        paragraph(
            "Türkiye bağlamında küresel ürün gündemi ile yerel tartışmalar iç içe "
            "geçmektedir. Uluslararası şirketlerin duyuruları kısa sürede Türkçe "
            "haber akışına taşınırken, dil desteği, Türkçe model geliştirme, eğitim, "
            "istihdam ve kültürel temsil gibi konular teknolojinin yerel anlamını "
            "belirlemektedir. Bu nedenle küresel ve yerel gündemi birbirinden ayrı "
            "iki alan olarak düşünmek yerine, aynı haber ortamında nasıl "
            "karşılaştıklarını incelemek daha açıklayıcıdır. Çalışmada Türkçe büyük "
            "dil modellerinin ayrı bir konu kümesi oluşturup oluşturmadığına "
            "bakılması, bu yerelleşme boyutunu görünür kılmaya yöneliktir."
        ),
        paragraph(
            "Yayıncı çeşitliliği de bu görünürlüğün nasıl yorumlanacağını etkiler. "
            "Teknoloji odaklı yayınlar yeni özellikleri ve kullanım ayrıntılarını "
            "hızla haberleştirirken, genel haber kuruluşları aynı gelişmeyi ekonomi, "
            "eğitim, siyaset veya kültür sayfalarına taşıyabilir. Farklı yayıncıların "
            "benzer bir duyuruyu yeniden başlıklandırması, tek bir kurumsal olayın "
            "haber akışında olduğundan daha büyük görünmesine yol açabilir. Bu "
            "nedenle çalışma yalnızca başlıkların içeriğine değil, tekrarların ve "
            "yayıncı dağılımının veri içinde nasıl oluştuğuna da dikkat etmektedir. "
            "Yakın kopyaların ayıklanması bu sorunu bütünüyle çözmez; ancak aynı "
            "olayın küçük sözcük değişiklikleriyle defalarca sayılmasını azaltarak "
            "konu dağılımının daha ölçülü biçimde yorumlanmasını sağlar."
        ),
        heading("2.3. Hesaplamalı iletişim araştırmaları ve Türkçe metin analizi", 2),
        paragraph(
            "Dijital haberlerin sayısal olarak çoğalması, iletişim araştırmalarında "
            "geniş metin koleksiyonlarını birlikte incelemeyi mümkün kılmıştır. "
            "Bununla birlikte büyük veri, ölçüm sorunlarını kendiliğinden ortadan "
            "kaldırmaz. Metnin nasıl toplandığı, hangi kayıtların dışarıda bırakıldığı, "
            "hangi birimin çözümlendiği ve model çıktısına nasıl anlam verildiği "
            "araştırmanın kuramsal niteliğini doğrudan etkiler [5]. Hesaplamalı "
            "iletişim araçlarını değerlendiren çalışmalar, yeniden üretilebilirliğin "
            "yanı sıra kavram geçerliğini de temel bir ölçüt olarak ele almaktadır "
            "[6]-[8]. Bu uyarı özellikle çerçeveleme gibi doğrudan gözlenemeyen ve "
            "yorum gerektiren kavramlarda önem kazanmaktadır."
        ),
        paragraph(
            "Konu modelleme, araştırmacının bütün kategorileri önceden belirlemeden "
            "metinlerdeki yinelenen benzerlikleri görmesine yardımcı olur. BERTopic, "
            "başlıkların anlamsal sayısal temsillerini boyut indirgeme ve yoğunluk "
            "temelli kümelemeyle birleştirerek birbirine yakın metin grupları üretir "
            "[21]. UMAP benzer başlıkların çok boyutlu uzaydaki komşuluğunu daha "
            "düşük boyutlu bir yapıda korumaya çalışırken [22], HDBSCAN bu yapıdaki "
            "yoğun bölgeleri kümeler ve hiçbir kümeye doğal biçimde girmeyen kayıtları "
            "aykırı bırakabilir [23]. Bu yaklaşım, gündemi önceden belirlenmiş birkaç "
            "etikete zorlamadan keşfetme olanağı sağlar; ancak kümelerin toplumsal "
            "anlamını yine araştırmacı yorumlar."
        ),
        paragraph(
            "Anlamsal temsil yöntemleri, kısa haber başlıklarında aynı konuya farklı "
            "sözcüklerle değinilmesini yakalama açısından yararlıdır. Sentence-BERT "
            "yaklaşımı cümleleri karşılaştırılabilir sayısal temsillere dönüştürür "
            "[24]; çok dilli bilgi damıtma çalışmaları da bu temsillerin farklı "
            "dillerde kullanılabilmesini destekler [25]. Bununla birlikte Türkçe, "
            "eklemeli yapısı nedeniyle aynı kökün çok sayıda biçimde görünmesine "
            "olanak tanırken; marka adları ve İngilizce teknik terimler Türkçe "
            "cümlelerde çoğu zaman değişmeden kalır. Dolayısıyla anlamsal modeller "
            "ile doğrudan sözcük örüntülerine dayanan yöntemler farklı avantajlara "
            "sahiptir. Bu araştırmada iki yaklaşımın birlikte değerlendirilmesi, "
            "Türkçe kısa metinlerin bu karma yapısından kaynaklanmaktadır."
        ),
        paragraph(
            "Denetimli sınıflandırma açısından BERT, bağlamı iki yönlü olarak "
            "öğrenmeye dayanan güçlü bir dil modeli yaklaşımı geliştirmiştir [26]. "
            "DistilBERT bu mimariyi daha küçük ve hesaplama bakımından daha ekonomik "
            "bir yapıya taşırken [27], BERTurk Türkçe metinler üzerinde önceden "
            "eğitilmiş modeller sağlamıştır [28]. Ancak daha karmaşık modelin her "
            "koşulda daha geçerli sonuç vereceği varsayılamaz. Eğitim verisi küçük, "
            "sınıflar dengesiz ve etiketler sözcük kurallarından türetilmişse, basit "
            "bir doğrusal model bu kuralları daha kolay taklit edebilir. Böyle bir "
            "başarı, gazetecilik çerçevelerinin daha iyi anlaşıldığını değil, hedefle "
            "özelliklerin birbirine benzediğini gösterebilir [20]."
        ),
        paragraph(
            "Model açıklamaları da aynı ihtiyatla ele alınmalıdır. Sözcük "
            "ağırlıklarının incelenmesi, bir sınıflandırıcının hangi ifadelerden "
            "yararlandığını göstermesi bakımından değerlidir; fakat bu ağırlıklar "
            "nedensel etki ya da insan benzeri bir düşünme süreci kanıtı değildir. "
            "Metin açıklama yöntemlerinin sonuçları kullanılan modele ve açıklama "
            "tekniğine bağlıdır [29]. Yerel doğrusal açıklamalar da modelin belirli "
            "bir tahmin çevresindeki davranışını yaklaşık olarak betimler; sistemin "
            "içsel gerekçesini bütünüyle açığa çıkarmaz [30]. Bu nedenle çalışmadaki "
            "açıklanabilirlik çıktıları, kuramsal sonuçtan çok yöntemsel denetim aracı "
            "olarak kullanılmaktadır."
        ),
        paragraph(
            "Burada özellikle konu ile çerçeve arasındaki ayrımı korumak gerekir. "
            "Konu modeli, başlıkların hangi nesne, olay veya kullanım alanı çevresinde "
            "birbirine benzediğini gösterir; çerçeve çözümlemesi ise bu konunun nasıl "
            "anlamlandırıldığını sorar. Örneğin eğitimle ilgili iki başlık aynı konu "
            "kümesinde yer alabilir, ancak biri kişiselleştirilmiş öğrenme fırsatını, "
            "diğeri ölçme ve değerlendirmedeki güvenilirlik sorununu öne çıkarabilir. "
            "Algoritmik kümenin doğrudan iletişimsel çerçeve diye adlandırılması bu "
            "farkı görünmez kılar. Bu çalışmada denetimsiz konu haritası ile insan "
            "yargısı gerektiren çerçeve kodlamasının ayrı aşamalarda ele alınması, "
            "teknik bir tercihten çok kuramsal bir zorunluluktur [17]-[20]."
        ),
        paragraph(
            "Haber başlığının çözümleme birimi olarak seçilmesi de bu kuramsal "
            "ayrımla bağlantılıdır. Başlık, haberin bütün anlamını taşımaz; ancak "
            "yayıncının olayı okura hangi ilk vurgu üzerinden sunduğunu gösterir. "
            "Arama motorları, haber uygulamaları ve sosyal medya akışlarında kullanıcı "
            "çoğu zaman önce bu kısa metinle karşılaşır. Dolayısıyla başlıklar, hem "
            "editoryal seçimin hem de dijital dolaşımın kesiştiği görünürlük "
            "birimleridir. Buna karşılık yalnızca başlıklara dayanmak, haber gövdesinde "
            "yer alan gerekçeleri, karşıt görüşleri ve ayrıntılı sorumluluk atıflarını "
            "görmeyi engeller. Çalışma bu sınırlılığı kabul ederek başlıkları bütün "
            "haberin özeti değil, kamusal karşılaşmanın ilk eşiği olarak ele almaktadır."
        ),
        heading("2.4. Araştırma boşluğu ve çalışmanın yaklaşımı", 2),
        paragraph(
            "Mevcut araştırmalar yapay zekânın yenilik, yarar, risk ve sorumluluk "
            "anlatılarıyla haberleştirildiğini ortaya koymakla birlikte, 2023 sonrasında "
            "markalı üretken yapay zekâ sistemlerinin Türkiye'deki dijital haber "
            "gündemini nasıl düzenlediğine ilişkin geniş ölçekli ve denetlenebilir "
            "çalışmalar sınırlıdır. Buradaki boşluk yalnızca daha fazla başlığın "
            "toplanması değildir. Asıl gereksinim; veri keşfini, konu haritasını ve "
            "iletişimsel çerçeve yorumunu birbirine karıştırmadan aynı araştırma "
            "tasarımı içinde ilişkilendirmektir. Bu ayrım yapılmadığında, bir algoritmanın "
            "benzer sözcükleri gruplaması doğrudan toplumsal anlamın ölçümü gibi "
            "sunulabilmektedir."
        ),
        paragraph(
            "Bu çalışma söz konusu sorunu üç aşamada ele almaktadır. İlk aşamada "
            "Google News RSS üzerinden erişilen Türkçe haber başlıklarının kapsamı "
            "ve dışlama süreci görünür kılınmaktadır. İkinci aşamada BERTopic ile "
            "yinelenen konu alanları belirlenmekte ve farklı kümeleme ayarlarıyla "
            "elde edilen yapının kararlılığı sınanmaktadır. Üçüncü aşamada ise "
            "iletişimsel çerçevelerin otomatik sınıflandırılmasına yönelik yöntemsel "
            "altyapı kurulmakta; fakat insan kodlaması bulunmadığı için bu altyapının "
            "çıktıları içeriksel bulgu olarak sunulmamaktadır. Böylece modelin "
            "üretebildiği sonuç ile araştırmanın geçerli biçimde ileri sürebileceği "
            "iddia arasındaki sınır korunmaktadır."
        ),
        paragraph(
            "Çalışmanın konusu bu nedenle doğrudan kamuoyu değildir. Haber "
            "başlıkları, okurların teknolojiye inanıp inanmadığını ya da onu "
            "benimseyip benimsemediğini göstermez. Buna karşılık hangi şirketlerin, "
            "ürünlerin, kullanım biçimlerinin ve toplumsal kaygıların haber keşif "
            "ortamında tekrar tekrar görünür olduğunu ortaya koyar. Araştırmanın "
            "iletişim bilimleri açısından katkısı, bu görünürlük yapısını gündem "
            "kurma ve çerçeveleme tartışmalarıyla ilişkilendirirken, çıkarım sınırlarını "
            "açık biçimde belirtmesidir."
        ),
        paragraph(
            "Bu yaklaşım, nicel genişlik ile nitel yorum arasındaki ilişkiyi de "
            "yeniden kurmaktadır. Çok sayıda başlığı bir arada incelemek, tek tek "
            "örneklerle fark edilmesi güç tekrarları ve konu yoğunluklarını ortaya "
            "çıkarabilir. Yine de sayısal büyüklük tek başına toplumsal önem anlamına "
            "gelmez. Az sayıda görünen bir hukuk, emek ya da ayrımcılık tartışması "
            "kamusal sonuçları bakımından yüksek öneme sahip olabilir. Bu nedenle "
            "çalışmada konu sıklıkları gündemin yapısını betimleyen göstergeler olarak "
            "okunmakta; değer, etki veya kamuoyu desteğinin doğrudan ölçüsü olarak "
            "sunulmamaktadır. Böyle bir okuma, hesaplamalı sonuçların iletişim "
            "kuramıyla denetlenmesini araştırmanın merkezinde tutmaktadır."
        ),
        heading("3. Yöntem"),
        heading("3.1. Araştırmanın amacı, deseni ve soruları", 2),
        paragraph(
            "Araştırmanın temel amacı, 2023-2025 döneminde Türkiye'deki dijital haber "
            "keşif sonuçlarında üretken yapay zekânın hangi konu alanlarıyla görünür "
            "olduğunu belirlemek ve iletişimsel çerçevelerin daha sonra geçerli "
            "biçimde sınıflandırılabilmesi için denetlenebilir bir yöntem geliştirmektir. "
            "Bu amaç doğrultusunda betimsel veri çözümlemesi, denetimsiz konu modelleme "
            "ve denetimli sınıflandırma adımları aynı tasarım içinde birleştirilmiştir. "
            "Bununla birlikte her adımın kanıt gücü aynı kabul edilmemiştir: Konu "
            "modeli keşifsel bulgu üretirken, çerçeve sınıflandırması insan kodlaması "
            "tamamlanıncaya kadar yöntemsel deneme düzeyinde tutulmuştur."
        ),
        paragraph(
            "Araştırma altı soruya dayanmaktadır. RQ1, haber başlıklarında hangi konu "
            "kümelerinin öne çıktığını; RQ2, hangi iletişimsel çerçevelerin daha sık "
            "kullanıldığını; RQ3, çerçevelerin dönem ve yayıncıya göre değişip "
            "değişmediğini; RQ4, konu kümeleriyle insan tarafından tanımlanan "
            "çerçeveler arasındaki ilişkiyi sorgulamaktadır. RQ5 geleneksel sözcüksel "
            "modeller ile BERTurk temelli yaklaşımın başarımını, RQ6 ise modellerin "
            "hangi sözcüksel veya anlamsal örüntülere dayandığını incelemektedir. "
            "Mevcut veriler RQ1'in yanıtlanmasına olanak vermiş; RQ2-RQ4 insan kodlu "
            "etiket bulunmadığı için ertelenmiş, RQ5 ve RQ6 ise yalnızca teknik "
            "tanılama olarak raporlanmıştır."
        ),
        paragraph(
            "Analiz sırası bu geçerlik anlayışına göre kurulmuştur. Önce hangi "
            "haberlerin araştırmaya girdiği ve hangilerinin hangi gerekçeyle dışarıda "
            "bırakıldığı belirlenmiş, ardından başlıkların konu yapısı incelenmiştir. "
            "Sınıflandırma modelleri en son aşamada çalıştırılmıştır. Böylece yüksek "
            "bir model puanının, ölçülmek istenen kavramın geçerli biçimde temsil "
            "edildiği anlamına gelmediği tasarımın başından itibaren kabul edilmiştir. "
            "Başka bir ifadeyle çalışmada model başarısı, kavram geçerliğinin yerine "
            "geçen bir ölçüt değil; ancak geçerli etiketler sağlandıktan sonra anlam "
            "kazanacak bir değerlendirme aracı olarak görülmektedir [5]-[8]."
        ),
        heading("3.2. Veri kaynağı ve veri kümesinin oluşturulması", 2),
        paragraph(
            "Araştırmanın zaman aralığı 1 Ocak 2023 ile 31 Aralık 2025 olarak "
            "belirlenmiştir. Başlangıç tarihinin 2023 seçilmesinde, ChatGPT'nin "
            "kamusal kullanıma yayılmasıyla birlikte üretken yapay zekâ haberlerinin "
            "hem sayısının hem de söz varlığının belirgin biçimde değişmesi etkili "
            "olmuştur. Üç yıllık dönem; ilk yenilik haberlerini, daha sonra yoğunlaşan "
            "ürün rekabetini ve kullanım, emek, kültür ile yönetişim tartışmalarını "
            "birlikte izlemeye olanak vermektedir. Verilerin ay ve sorgu birleşimleri "
            "üzerinden toplanması, yüksek hacimli son ayların önceki dönemleri "
            "görünmez kılmasını önlemeye yönelik bir tercihtir."
        ),
        paragraph(
            "Arama terimleri, üretken yapay zekâ alanının Türkçe haberlerde "
            "kullanılan başlıca adlarını kapsayacak biçimde oluşturulmuştur. Sorgu "
            "ailelerinde ChatGPT, üretken yapay zekâ ve generative AI ifadeleri; "
            "yapay zekâ bağlamıyla birlikte Gemini ve Copilot adları; ayrıca büyük "
            "dil modeli ve LLM terimleri yer almıştır. Veri kaynağı olarak önce GDELT "
            "DOC 2.0 API sınanmış [31], ancak canlı uç noktanın HTTP 429 yanıtı "
            "vermesi nedeniyle bu kaynaktan veri alındığı ileri sürülmemiştir. Bunun "
            "üzerine Google News RSS, 144 ay-sorgu isteğiyle haberleri bulmaya yarayan "
            "bir keşif indeksi olarak kullanılmıştır [32]."
        ),
        paragraph(
            "Google News RSS eksiksiz ve değişmez bir haber arşivi değildir. Sonuçlar "
            "platformun sıralama sistemi, yayıncıların indekslenme durumu, sayfaların "
            "erişilebilirliği ve zaman içinde silinmesi gibi etkenlerden etkilenebilir. "
            "Bu nedenle araştırmada elde edilen veri, Türkiye'deki bütün dijital "
            "haberlerin temsilî bir örneklemi olarak değil, belirli sorgularla "
            "keşfedilmiş bir haber başlığı derlemi olarak tanımlanmıştır. Bu ifade, "
            "bulguların kapsamını açık tutmakta ve indeks sonuçlarını ülke genelindeki "
            "haber üretiminin doğrudan ölçüsü gibi yorumlama riskini azaltmaktadır."
        ),
        paragraph(
            "Toplama sürecinde 3.539 kayıt bulunmuştur. Tarih denetiminden sonra kayıt "
            "sayısı değişmemiş; Türkçe olma olasılığına ilişkin eleme 3.491 kaydı, "
            "üretken yapay zekâyla açık ilgililik denetimi ise 2.066 kaydı bırakmıştır. "
            "Tam ve birbirine çok yakın başlıkların çıkarılmasıyla 153 kayıt elenmiş "
            "ve nihai veri kümesi 1.913 başlıktan oluşmuştur. Ayrıca her yıldan 120 "
            "kaydın seçildiği 360 bağlantılık ayrı bir alt örneklemde haber sayfalarına "
            "erişim sınanmış; 348 sayfadan yerel olarak tam metin çıkarılabilmiştir. "
            "Telif hakkı nedeniyle bu metinler paylaşılabilir veri kümesine "
            "eklenmemiştir. Veri toplama ve eleme süreci Tablo 1'de özetlenmektedir."
        ),
        table_block(
            "Tablo 1. Veri kümesinin oluşturulması ve dâhil etme süreci.",
            pd.read_csv(DIRS["tables"] / "table_1_corpus_construction.csv")
            .replace(
                {
                    "Discovery results": "Keşif sonuçları",
                    "Valid date within 2023–2025": "2023-2025 içinde geçerli tarih",
                    "Probable Turkish language": "Olası Türkçe",
                    "Explicit generative-AI relevance": "Açık üretken YZ ilgisi",
                    "Exact/near-title deduplication": "Tam/yakın başlık tekilleştirme",
                    "Google News RSS discovery; GDELT probe unavailable (HTTP 429)": "Google News RSS keşfi; GDELT sınaması kullanılamadı (HTTP 429)",
                    "Invalid or out-of-range date": "Geçersiz ya da aralık dışı tarih",
                    "Not probably Turkish": "Olası Türkçe değil",
                    "No explicit generative-AI focus or implausible title": "Açık üretken YZ odağı yok ya da başlık uygun değil",
                    "Exact or near-duplicate title": "Tam ya da yakın kopya başlık",
                }
            )
            .rename(
                columns={
                    "stage": "Aşama",
                    "records_entering_or_discovered": "Giren",
                    "records_excluded_at_stage": "Çıkan",
                    "exclusion_reason": "Gerekçe",
                    "records_remaining": "Kalan",
                }
            ),
        ),
        paragraph(
            "Sorgu temelli keşif tasarımında her terim aynı tür haberi yakalamamaktadır. "
            "Marka adları belirli şirket ve ürünlere ilişkin yüksek kesinlikli "
            "sonuçlar verirken, üretken yapay zekâ gibi genel ifadeler daha çeşitli "
            "uygulama ve tartışmaları görünür kılmaktadır. Büyük dil modeli ve LLM "
            "terimleri ise daha teknik haberleri yakalama eğilimindedir. Bu farklılığı "
            "dengelemek için sorgular birbiriyle yarıştırılmamış, sonuçlar ortak bir "
            "havuzda birleştirilmiştir. Aynı haberin birden fazla sorguyla bulunması "
            "keşif kaydında korunmuş, çözümleme veri kümesinde ise tekilleştirme "
            "kuralları uygulanmıştır. Böylece sorgunun erişim izi kaybolmadan, haberin "
            "konu analizinde birden çok kez sayılması önlenmiştir."
        ),
        heading("3.3. Verilerin temizlenmesi, tekilleştirilmesi ve örneklenmesi", 2),
        paragraph(
            "Başlıklar çözümlenmeden önce HTML işaretlerinden arındırılmış, Unicode "
            "NFC biçiminde standartlaştırılmış, görünmeyen yön karakterleri çıkarılmış "
            "ve gereksiz boşluklar düzeltilmiştir. Türkçe karakterler ile kişi, kurum "
            "ve marka adları korunmuştur. Bu tercih özellikle teknoloji haberciliği "
            "açısından önemlidir; çünkü ürün ve şirket adları yalnızca dilsel gürültü "
            "değil, gündemi düzenleyen aktörlerdir. Bağlantılardaki yaygın izleme "
            "parametreleri çıkarılmış; bir başlığın araştırmaya alınması için üretken "
            "model, ilgili marka ya da büyük dil modeli ifadesi içermesi şartı "
            "aranmıştır. Dil denetiminde Türkçe yazım ve işlev sözcükleriyle sabit "
            "tohum kullanan bir dil belirleyicinin sonucu birlikte değerlendirilmiştir."
        ),
        paragraph(
            "Tekilleştirme iki aşamada yapılmıştır. Önce yazımı standartlaştırıldıktan "
            "sonra bütünüyle aynı olan başlıklar bir araya getirilmiştir. Daha sonra "
            "karakter temelli üçlü, dörtlü ve beşli diziler kullanılarak birbirine çok "
            "benzeyen başlıklar belirlenmiştir. Kosinüs uzaklığı 0,055'i aşmayan ve "
            "on dört gün içinde yayımlanan başlıklar aynı haber olayının olası "
            "kopyaları olarak değerlendirilmiş; her gruptan bir kayıt korunmuştur. "
            "Bu işlem, ajans metinlerinin veya küçük başlık değişikliklerinin tek bir "
            "olayı olduğundan daha görünür göstermesini önlemeyi amaçlamaktadır. "
            "Çıkarılan kayıtlarla korunan kayıtlar arasındaki bağ dışlama günlüğünde "
            "saklanmıştır."
        ),
        paragraph(
            "Geçici çerçeve sınıflandırması için veri kümesinden 900 başlık "
            "seçilmiştir. Örnekleme sırasında yıl ve çeyrek dağılımı korunmuş, "
            "rastgele işlemlerde 20260726 tohumu kullanılmıştır. Seçilen başlıkların "
            "630'u eğitim, 135'i doğrulama ve 135'i test grubuna ayrılmıştır "
            "(630/135/135). "
            "Başlıkların tekilleştirilmesi veri bölünmeden önce tamamlandığı için, "
            "aynı haberin küçük değişikliklerle hem eğitim hem test grubuna düşmesi "
            "önlenmiştir. Bununla birlikte bu 900 başlıktaki mevcut çerçeve etiketleri "
            "insan yargısına değil, anahtar sözcük kurallarına dayanmaktadır; dolayısıyla "
            "örneklem model geliştirme sürecini sınamakta, geçerli içerik analizi "
            "sonucu üretmemektedir."
        ),
        heading("3.4. Konu modelleme süreci", 2),
        paragraph(
            "Konu modellemede çözümleme birimi haber başlığıdır. Ön işleme sonrasında "
            "her başlık, `paraphrase-multilingual-MiniLM-L12-v2` modeli kullanılarak "
            "384 boyutlu anlamsal bir sayısal temsile dönüştürülmüştür. Çok dilli "
            "modelin seçilmesinde, Türkçe cümlelerde marka adları ve İngilizce teknik "
            "terimlerin birlikte bulunması etkili olmuştur. Elde edilen temsiller "
            "BERTopic içinde önce UMAP ile daha düşük boyutlu bir uzaya aktarılmış, "
            "ardından HDBSCAN ile yoğunluklarına göre kümelenmiştir. Temel çözümde "
            "rastgele tohum 20260726, minimum küme büyüklüğü 19 ve minimum örnek "
            "sayısı 5 olarak belirlenmiştir. Bütün parametreler ek dosyada ayrıntılı "
            "olarak sunulmaktadır."
        ),
        paragraph(
            "Modelin önceden sabit bir konu sayısına zorlanmaması, hızla değişen haber "
            "gündemi açısından önemli bir avantajdır. Birbirine yakın başlıklar yoğun "
            "bölgelerde kümelenirken, daha seyrek veya özgün başlıklar aykırı kayıt "
            "olarak kalabilmektedir. Bu kayıtlar en yakın konuya zorla atanmadığı için, "
            "küme sınırlarının yapay biçimde genişlemesi önlenmiştir. Bununla birlikte "
            "aykırı kayıtların anlamsız olduğu varsayılmamıştır; bazıları daha az "
            "sayıda haberleştirilen fakat toplumsal açıdan önemli olayları temsil "
            "edebilir. Bu nedenle aykırıların sayısı ve oranı bulgular içinde ayrıca "
            "raporlanmıştır."
        ),
        paragraph(
            "Konu adları, her kümenin ayırt edici anahtar sözcükleri ile üç temsilci "
            "başlığın birlikte okunması sonucunda önerilmiştir. Yalnızca en sık "
            "sözcüğe bakmak, bir kümeyi çarpıcı fakat yanıltıcı bir ifadeyle "
            "adlandırma riski taşır. Bu nedenle anahtar sözcüklerin küme içindeki "
            "bağlamı temsilci ve rastgele seçilmiş başlıklarla karşılaştırılmıştır. "
            "Bununla birlikte adlandırma süreci yapay zekâ desteğiyle yürütülmüş ve "
            "gerçek yazar tarafından henüz onaylanmamıştır. Konu adları bu nedenle "
            "kesin sınıflar değil, okuyucunun başlık gruplarını anlamasını kolaylaştıran "
            "geçici betimlemeler olarak sunulmaktadır."
        ),
        paragraph(
            "Konu yapısının tek bir parametre seçimine aşırı ölçüde bağlı olup "
            "olmadığını görmek için ikinci bir çözümleme yapılmıştır. Bu çözümlemede "
            "minimum küme büyüklüğü 19'dan 29'a çıkarılmış; diğer temel kararlar "
            "korunmuştur. Her iki çözümde de aykırı sayılmayan başlıkların küme "
            "üyelikleri düzeltilmiş Rand indeksiyle karşılaştırılmıştır. Bu ölçüm, "
            "küme sayılarının aynı olmasını değil, başlık çiftlerinin benzer biçimde "
            "bir araya gelip gelmediğini değerlendirmektedir. Yüksek uyum konu "
            "yapısının sınanan değişikliğe karşı kararlı olduğunu gösterebilir; ancak "
            "başka gömme modellerinin veya veri kaynaklarının aynı sonucu vereceğini "
            "kanıtlamaz."
        ),
        paragraph(
            "Küme kararlılığı ile konu adlarının geçerliği aynı şey değildir. "
            "Düzeltilmiş Rand indeksinin yüksek olması, iki çözümün başlıkları benzer "
            "biçimde grupladığını gösterir; fakat araştırmacının kümeye verdiği adın "
            "kuramsal olarak isabetli olduğunu kanıtlamaz. Bu nedenle nicel kararlılık "
            "denetimi, temsilci başlıkların okunmasıyla tamamlanmıştır. Ayrıca modelin "
            "aykırı bıraktığı başlıkların oranı da başarısızlık gibi gizlenmemiştir. "
            "Yoğunluk temelli yöntemde bu kayıtlar, veri yapısının daha seyrek ve "
            "çeşitli bölümünü gösterir. Bulgular yorumlanırken hem belirgin kümelerin "
            "ağırlığı hem de modelin tek bir konu altında birleştiremediği bu bölüm "
            "birlikte dikkate alınmıştır."
        ),
        heading("3.5. Çerçeve kodlama süreci ve geçerlik sınırı", 2),
        paragraph(
            "Araştırma için teknolojik yenilik, ekonomik fırsat, çalışma ve istihdam, "
            "eğitim, etik ve haklar, güvenlik ve yanlış bilgi, düzenleme ve yönetişim, "
            "kültür ve yaratıcılık, bilim ve sağlık ile diğer/karma olmak üzere on "
            "baskın çerçeve tanımlanmıştır. Kodlama kılavuzunda her çerçevenin "
            "kavramsal tanımı, dâhil etme ve dışlama ölçütleri, sınır durumları ve "
            "yakın kategorilerden ayrıldığı noktalar açıklanmıştır. Baskın çerçeve "
            "yaklaşımı, bir başlıkta birden fazla tema bulunsa bile haberin temel "
            "sorun tanımını belirlemeyi amaçlamaktadır. Bu nedenle şirket veya ürün "
            "adının varlığı tek başına belirli bir çerçeveye karar vermek için "
            "yeterli değildir."
        ),
        paragraph(
            "Ancak hazırlanan 180 başlıklı insan kodlama formu henüz doldurulmamış, "
            "ikinci bir kodlayıcı görevlendirilmemiş ve kodlayıcılar arası uyum "
            "hesaplanmamıştır. Bu nedenle araştırmada geçerli insan çerçevesi değişkeni "
            "bulunmamaktadır. Kodlama yapılmış gibi bir sonuç üretmek yerine, formun "
            "boş bırakılması ve bu eksikliğin açıkça raporlanması tercih edilmiştir. "
            "Geçerli bir sonraki aşamada en az iki kodlayıcının örneklemin en az "
            "%20'sini bağımsız olarak değerlendirmesi, ilk uyum sonucunun korunması, "
            "uyuşmazlıkların daha sonra uzlaştırılması ve insan etiketli test grubunun "
            "model geliştirmeden ayrı tutulması gerekmektedir."
        ),
        paragraph(
            "Yazılım sürecini sınamak amacıyla 900 başlığa anahtar sözcüklerden "
            "üretilen geçici etiketler atanmıştır. Bu etiketler, sınıflandırma "
            "modellerinin de kullandığı sözcüklere dayandığı için hedef ile özellik "
            "arasında döngüsel bir ilişki bulunmaktadır. Bu nedenle geçici etiketlerin "
            "sıklıkları, yıllara göre dağılımı, sınıf başarımları ve sözcük ağırlıkları "
            "gazetecilik çerçevelerine ilişkin ampirik kanıt olarak yorumlanamaz. "
            "Bu çıktılar yalnızca veri bölme, model eğitme, ölçüm ve hata inceleme "
            "adımlarının teknik olarak çalıştığını göstermeye yarayan geliştirme "
            "çıktılarıdır."
        ),
        paragraph(
            "İnsan kodlama aşamasında amaç, başlıktaki her sözcüğü ayrı ayrı "
            "işaretlemek değil, baskın sorun tanımını gerekçeli biçimde belirlemektir. "
            "Kodlayıcıların önce kılavuz üzerinde eğitim yapması, ardından küçük bir "
            "pilot grubu bağımsız olarak kodlaması öngörülmektedir. Pilot sonuçları "
            "kategori sınırlarının anlaşılmadığı noktaları gösterecek; gerekli "
            "açıklamalar ana kodlamadan önce kılavuza işlenecektir. Buna karşılık ana "
            "örneklemdeki ilk bağımsız kararlar sonradan silinmeyecek, uyum hesabı bu "
            "kararlar üzerinden yapılacaktır. Uzlaştırılmış etiketler eğitim için "
            "kullanılabilse de modelin nihai sınaması, geliştirme sırasında görülmeyen "
            "insan kodlu bir test grubu üzerinde gerçekleştirilecektir."
        ),
        heading("3.6. Sınıflandırma modelleri ve değerlendirme ölçütleri", 2),
        paragraph(
            "Geçici etiketler üzerinde dört sınıflandırma yaklaşımı karşılaştırılmıştır. "
            "İlk yaklaşım her başlığa en büyük sınıfı atayan çoğunluk temelidir. "
            "İkinci ve üçüncü yaklaşımlar, TF-IDF ile ağırlıklandırılmış sözcük "
            "örüntülerini kullanan dengeli lojistik regresyon ve doğrusal destek "
            "vektör makinesidir. Dördüncü yaklaşımda Türkçe için önceden eğitilmiş "
            "DistilBERTurk modelinden elde edilen sabit cümle temsilleri üzerinde "
            "dengeli bir lojistik sınıflandırıcı kurulmuştur. Dönüştürücü modelin "
            "ağırlıkları güncellenmediği için bu işlem uçtan uca ince ayar değil, "
            "önceden öğrenilmiş temsillerin yararını sınayan bir sonda niteliğindedir."
        ),
        paragraph(
            "Veri sızıntısını önlemek amacıyla TF-IDF ağırlıkları yalnızca eğitim "
            "grubunda öğrenilmiş; doğrulama ve test başlıkları model kurma sürecinin "
            "dışında tutulmuştur. Başarım, 135 başlıktan oluşan ayrı test grubunda "
            "doğruluk, makro kesinlik, makro duyarlılık, macro-F1, ağırlıklı F1 ve "
            "sınıf düzeyindeki ölçülerle değerlendirilmiştir. Sınıflar dengesiz "
            "olduğundan temel karşılaştırma ölçüsü macro-F1 olarak belirlenmiştir. "
            "Bu ölçü her sınıfa eşit ağırlık vererek modelin yalnızca diğer/karma "
            "gibi büyük bir sınıfı tahmin ederek yüksek başarı izlenimi oluşturmasını "
            "sınırlar. Macro-F1 için belirsizlik, 1.000 sabit tohumlu bootstrap "
            "örneklemesiyle hesaplanan güven aralığıyla gösterilmiştir."
        ),
        paragraph(
            "Model sonuçları tek bir puanla sınırlandırılmamıştır. Karmaşıklık matrisi "
            "hangi çerçevelerin birbiriyle karıştırıldığını; sınıf ölçüleri ise küçük "
            "kategorilerdeki başarısızlıkları görünür kılmaktadır. Doğrusal modelin "
            "sözcük ağırlıkları da olası kestirmeleri ve etiket kurallarıyla oluşan "
            "döngüyü incelemek amacıyla değerlendirilmiştir. Bununla birlikte bütün "
            "bu sonuçlar geçici etiketlerle uyumu göstermektedir. İnsan kodlu bir "
            "altın standart oluşturulmadan elde edilen puanların, gerçek çerçeve "
            "sınıflandırma başarısı olarak sunulması yöntemsel açıdan uygun değildir."
        ),
        heading("3.7. Etik, şeffaflık ve yeniden üretilebilirlik", 2),
        paragraph(
            "Araştırma kamuya açık haber ve kurumsal üstveriye dayanmakta; kişisel "
            "kullanıcı verisi ya da insan katılımcı içermemektedir. Bununla birlikte "
            "kamusal erişim, telif ve araştırma etiğine ilişkin bütün sorumlulukları "
            "ortadan kaldırmaz. Bağlantı örnekleminden çıkarılan tam haber metinleri "
            "yalnızca yerel araştırma dosyasında tutulmuş ve dağıtılabilir pakete "
            "eklenmemiştir. Paylaşılan veri kümesi başlık, tarih, kaynak, bağlantı, "
            "özet hash değerleri ve türetilmiş değişkenlerle sınırlandırılmıştır. "
            "Kurumsal etik kurul ya da muafiyet gerekliliği ise gerçek yazar ve kurum "
            "bilgileri sağlanmadan varsayılmamış; gönderim öncesi teyit edilmek üzere "
            "açık bırakılmıştır."
        ),
        paragraph(
            "Yeniden üretilebilirlik, yalnızca nihai bir elektronik tablonun "
            "paylaşılması olarak görülmemiştir. Sorgu adresleri, erişim zamanları, "
            "HTTP yanıtları, dışlama nedenleri, tekilleştirme bağlantıları, model "
            "parametreleri, yazılım sürümleri ve rastgele tohumlar araştırma paketinde "
            "saklanmıştır. Böylece başka bir araştırmacı, sonuçlardaki olası farkın "
            "zaman içinde değişen veri erişiminden mi yoksa analitik bir tercihten mi "
            "kaynaklandığını izleyebilir. İngilizce ve Türkçe metinler de aynı analiz "
            "çıktılarından üretilmiş; sayı, yüzde, model adı, güven aralığı ve atıf "
            "numaraları iki sürüm arasında karşılaştırılmıştır."
        ),
    ]
    return blocks[:start] + replacement + blocks[end:]


def authors_from_row(row: pd.Series) -> str:
    authors = []
    for token in str(row["authors"]).split(" | "):
        token = token.strip()
        if not token:
            continue
        family, _, given = token.partition(", ")
        initials = " ".join(
            f"{part[0]}." for part in given.replace("-", " ").split() if part
        )
        authors.append(f"{initials} {family}".strip())
    if len(authors) > 6:
        return ", ".join(authors[:6]) + ", et al."
    if len(authors) > 1:
        return ", ".join(authors[:-1]) + ", and " + authors[-1]
    return authors[0] if authors else "[Author unavailable]"


def references() -> list[str]:
    metadata = pd.read_csv(
        DIRS["quality_control"] / "08_kaynak_dogrulama.csv"
    ).set_index("order_seed")
    refs = []
    for number, seed in enumerate(REFERENCE_ORDER, start=1):
        row = metadata.loc[seed]
        def clean_number(value) -> str:
            if pd.isna(value) or str(value) == "":
                return ""
            if isinstance(value, float) and value.is_integer():
                return str(int(value))
            text = str(value)
            return text[:-2] if text.endswith(".0") else text

        pieces = [
            f'[{number}] {authors_from_row(row)}, '
            f'“{html.unescape(str(row["title"]))},”'
        ]
        container = html.unescape(str(row["container_title"]))
        if container and container != "nan":
            pieces.append(f" {container},")
        volume = clean_number(row["volume"])
        issue = clean_number(row["issue"])
        if volume:
            pieces.append(f" vol. {volume},")
        if issue:
            pieces.append(f" no. {issue},")
        pages = row["pages_or_article_number"]
        if pd.notna(pages) and str(pages) != "":
            pieces.append(f" pp. {pages},")
        pieces.append(f' {int(row["year"])}. doi: {row["doi_normalized"]}.')
        refs.append("".join(pieces).replace(",,", ","))
    refs.extend(
        [
            "[31] GDELT Project, “GDELT DOC 2.0 API Debuts,” Mar. 15, 2017. "
            "[Online]. Available: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ "
            "[Accessed: Jul. 26, 2026].",
            "[32] Google, “Google News RSS search.” [Online]. Available: "
            "https://news.google.com/rss [Accessed: Jul. 26, 2026].",
        ]
    )
    return refs


def clear_body(doc: Document) -> None:
    body = doc._element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = tc_pr.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        tc_pr.append(shading)
    shading.set(qn("w:fill"), fill)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_headers(doc: Document, anonymized: bool, language: str) -> None:
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    first_lines = [
        "Journal of Artificial Intelligence and Data Science (JAIDA)\t"
        "[Editorial volume, issue, and pages]",
        "e-ISSN: 2791-8335\tResearch Article - DRAFT",
        "https://dergipark.org.tr/pub/jaida\t"
        "[Received and accepted dates: editorial use]",
    ]
    header = section.first_page_header
    while len(header.paragraphs) < 3:
        header.add_paragraph()
    for para, text in zip(header.paragraphs[:3], first_lines):
        para.text = text
        para.style = doc.styles["Header"]
        for run in para.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(50, 50, 50)

    running = section.header
    para = (
        running.paragraphs[0]
        if running.paragraphs
        else running.add_paragraph()
    )
    if language == "en":
        left = "Anonymous" if anonymized else "[AUTHOR SURNAME] et al."
        text = f"{left} / JAIDA - manuscript draft"
    else:
        text = "[YAZAR SOYADI] ve ark. / JAIDA - Türkçe kontrol nüshası"
    para.text = text
    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(8)
        run.font.italic = True


def configure_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.left_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.right_margin = Cm(1.5)
    section.header_distance = Cm(1.1)
    section.footer_distance = Cm(1.1)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.first_line_indent = Cm(0.5)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0
    for level in (1, 2, 3):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(11)
        style.font.bold = level < 3
        style.font.italic = level == 3
        style.font.underline = level == 3
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.first_line_indent = Cm(0)


def add_body_paragraph(doc: Document, text: str) -> None:
    para = doc.add_paragraph()
    para.style = doc.styles["Normal"]
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    para.paragraph_format.first_line_indent = Cm(0.5)
    para.paragraph_format.keep_together = False
    para.add_run(text)


def add_table(doc: Document, block: dict) -> None:
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = True
    cap.paragraph_format.page_break_before = block.get(
        "page_break_before", False
    )
    cap.paragraph_format.first_line_indent = Cm(0)
    run = cap.add_run(block["caption"])
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)
    frame = block["data"].copy()
    if "%" in frame.columns:
        frame["%"] = frame["%"].map(lambda value: f"{float(value):.1f}")
    rows, cols = frame.shape
    table = doc.add_table(rows=rows + 1, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for col_index, name in enumerate(frame.columns):
        table.cell(0, col_index).text = str(name)
        set_cell_shading(table.cell(0, col_index), "D9EAF7")
    set_repeat_table_header(table.rows[0])
    for row_index, (_, values) in enumerate(frame.iterrows(), start=1):
        for col_index, value in enumerate(values):
            if isinstance(value, float):
                text = f"{value:.3f}"
            else:
                text = str(value)
            table.cell(row_index, col_index).text = text
    for row in table.rows:
        prevent_row_split(row)
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.first_line_indent = Cm(0)
                para.paragraph_format.space_after = Pt(0)
                for run in para.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(7.5 if cols >= 5 else 8)
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_mar = tc_pr.first_child_found_in("w:tcMar")
            if tc_mar is None:
                tc_mar = OxmlElement("w:tcMar")
                tc_pr.append(tc_mar)
            for edge in ("top", "left", "bottom", "right"):
                node = tc_mar.find(qn(f"w:{edge}"))
                if node is None:
                    node = OxmlElement(f"w:{edge}")
                    tc_mar.append(node)
                node.set(qn("w:w"), "45")
                node.set(qn("w:type"), "dxa")
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_figure(doc: Document, block: dict) -> None:
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next = True
    para.paragraph_format.first_line_indent = Cm(0)
    run = para.add_run()
    run.add_picture(
        str(DIRS["figures"] / block["filename"]),
        width=Cm(block["width_cm"]),
    )
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.keep_with_next = False
    cap_run = cap.add_run(block["caption"])
    cap_run.bold = True
    cap_run.font.name = "Times New Roman"
    cap_run.font.size = Pt(10)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.first_line_indent = Cm(0)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(1)
    spacer.add_run(" ").font.size = Pt(1)


def add_references(doc: Document, refs: list[str]) -> None:
    p = doc.add_paragraph("References", style="Heading 1")
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.page_break_before = True
    for ref in refs:
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        para.paragraph_format.left_indent = Cm(0.6)
        para.paragraph_format.first_line_indent = Cm(-0.6)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.keep_together = False
        run = para.add_run(ref)
        run.font.name = "Times New Roman"
        run.font.size = Pt(8.4)


def add_frontmatter(
    doc: Document,
    title_text: str,
    abstract: str,
    language: str,
    anonymized: bool,
) -> None:
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.first_line_indent = Cm(0)
    title_p.paragraph_format.space_after = Pt(8)
    title_r = title_p.add_run(title_text)
    title_r.font.name = "Times New Roman"
    title_r.font.size = Pt(14)
    title_r.bold = True

    author_p = doc.add_paragraph()
    author_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    author_p.paragraph_format.first_line_indent = Cm(0)
    author_p.paragraph_format.space_after = Pt(6)
    if anonymized:
        author_text = "[ANONYMIZED FOR PEER REVIEW]"
    else:
        author_text = (
            "[AUTHOR NAME]\n[AFFILIATION]\n[EMAIL] | [ORCID]"
            if language == "en"
            else "[YAZAR ADI]\n[KURUM]\n[E-POSTA] | [ORCID]"
        )
    for line_index, line in enumerate(author_text.splitlines()):
        if line_index:
            author_p.add_run().add_break()
        run = author_p.add_run(line)
        run.font.name = "Times New Roman"
        run.font.size = Pt(10.5)

    warning_p = doc.add_paragraph()
    warning_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    warning_p.paragraph_format.first_line_indent = Cm(0)
    warning_p.paragraph_format.space_after = Pt(8)
    warning = (
        "DRAFT - HUMAN FRAME VALIDATION, AUTHOR DECLARATIONS, AND "
        "INSTITUTIONAL ETHICS CONFIRMATION REQUIRED BEFORE SUBMISSION"
        if language == "en"
        else
        "TASLAK - GÖNDERİM ÖNCESİNDE İNSAN ÇERÇEVE DOĞRULAMASI, YAZAR "
        "BEYANLARI VE KURUMSAL ETİK TEYİDİ GEREKLİDİR"
    )
    warning_r = warning_p.add_run(warning)
    warning_r.bold = True
    warning_r.font.name = "Times New Roman"
    warning_r.font.size = Pt(8.5)
    warning_r.font.color.rgb = RGBColor(170, 0, 0)

    abs_head = doc.add_paragraph()
    abs_head.paragraph_format.first_line_indent = Cm(0)
    abs_head.paragraph_format.keep_with_next = True
    abs_run = abs_head.add_run("Abstract" if language == "en" else "Öz")
    abs_run.bold = True
    abs_run.font.name = "Times New Roman"
    abs_run.font.size = Pt(11)
    abs_p = doc.add_paragraph()
    abs_p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    abs_p.paragraph_format.first_line_indent = Cm(0)
    abs_p.add_run(abstract)
    keys = doc.add_paragraph()
    keys.paragraph_format.first_line_indent = Cm(0)
    key_text = (
        "Keywords: BERTopic; BERTurk; computational communication; generative "
        "artificial intelligence; news framing; Turkish digital news."
        if language == "en"
        else
        "Anahtar Kelimeler: BERTopic; BERTurk; haber çerçeveleme; hesaplamalı "
        "iletişim; Türkçe dijital haber; üretken yapay zekâ."
    )
    key_run = keys.add_run(key_text)
    key_run.font.name = "Times New Roman"
    key_run.font.size = Pt(11)


def create_docx(
    output: Path,
    language: str,
    anonymized: bool,
    abstract: str,
    blocks: list[dict],
    refs: list[str],
) -> None:
    doc = Document(str(TEMPLATE))
    clear_body(doc)
    configure_document(doc)
    set_headers(doc, anonymized, language)
    add_frontmatter(
        doc,
        TITLE_EN if language == "en" else TITLE_TR,
        abstract,
        language,
        anonymized,
    )
    for block in blocks:
        if block["type"] == "heading":
            p = doc.add_paragraph(
                block["text"], style=f'Heading {block["level"]}'
            )
            p.paragraph_format.first_line_indent = Cm(0)
        elif block["type"] == "paragraph":
            add_body_paragraph(doc, block["text"])
        elif block["type"] == "table":
            add_table(doc, block)
        elif block["type"] == "figure":
            add_figure(doc, block)
    add_references(doc, refs)
    core = doc.core_properties
    core.title = TITLE_EN if language == "en" else TITLE_TR
    core.subject = (
        "JAIDA manuscript draft - human validation required"
        if language == "en"
        else "JAIDA Türkçe kontrol taslağı - insan doğrulaması gerekli"
    )
    core.author = "Anonymous" if anonymized else "[AUTHOR NAME]"
    core.keywords = "BERTopic; BERTurk; generative AI; digital news; framing"
    doc.save(str(output))


def markdown_text(
    language: str,
    anonymized: bool,
    abstract: str,
    blocks: list[dict],
    refs: list[str],
) -> str:
    title = TITLE_EN if language == "en" else TITLE_TR
    author = (
        "[ANONYMIZED FOR PEER REVIEW]"
        if anonymized
        else (
            "[AUTHOR NAME] - [AFFILIATION] - [EMAIL] - [ORCID]"
            if language == "en"
            else "[YAZAR ADI] - [KURUM] - [E-POSTA] - [ORCID]"
        )
    )
    warning = (
        "DRAFT: human frame validation, author declarations, and institutional "
        "ethics confirmation are required before submission."
        if language == "en"
        else
        "TASLAK: Gönderim öncesinde insan çerçeve doğrulaması, yazar beyanları "
        "ve kurumsal etik teyidi gereklidir."
    )
    lines = [f"# {title}", "", author, "", f"> {warning}", ""]
    lines.extend(
        [
            "## Abstract" if language == "en" else "## Öz",
            "",
            abstract,
            "",
            (
                "**Keywords:** BERTopic; BERTurk; computational communication; "
                "generative artificial intelligence; news framing; Turkish digital news."
                if language == "en"
                else
                "**Anahtar Kelimeler:** BERTopic; BERTurk; haber çerçeveleme; "
                "hesaplamalı iletişim; Türkçe dijital haber; üretken yapay zekâ."
            ),
            "",
        ]
    )
    for block in blocks:
        if block["type"] == "heading":
            lines.extend(
                [
                    f'{"#" * (block["level"] + 1)} {block["text"]}',
                    "",
                ]
            )
        elif block["type"] == "paragraph":
            lines.extend([block["text"], ""])
        elif block["type"] == "table":
            lines.extend([f'**{block["caption"]}**', ""])
            try:
                lines.extend([block["data"].to_markdown(index=False), ""])
            except ImportError:
                lines.extend(["```csv", block["data"].to_csv(index=False), "```", ""])
        elif block["type"] == "figure":
            lines.extend(
                [
                    f'![{block["caption"]}](../figures/{block["filename"]})',
                    "",
                    f'*{block["caption"]}*',
                    "",
                ]
            )
    lines.extend(
        ["## References" if language == "en" else "## Kaynaklar", ""]
    )
    for ref in refs:
        lines.extend([ref, ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--staging",
        action="store_true",
        help="Write documents below tmp/staging instead of final article folders.",
    )
    args = parser.parse_args()
    f = fact_data()
    refs = references()
    en_abstract, en_blocks = english_blocks(f)
    tr_abstract, tr_blocks = turkish_blocks(f)
    if len(en_abstract.split()) > 250:
        raise ValueError(
            f"English abstract exceeds 250 words: {len(en_abstract.split())}"
        )
    if len(tr_abstract.split()) > 250:
        raise ValueError(
            f"Turkish abstract exceeds 250 words: {len(tr_abstract.split())}"
        )

    if args.staging:
        en_dir = DIRS["tmp"] / "staging" / "article_en"
        tr_dir = DIRS["tmp"] / "staging" / "article_tr"
        en_dir.mkdir(parents=True, exist_ok=True)
        tr_dir.mkdir(parents=True, exist_ok=True)
    else:
        en_dir = DIRS["article_en"]
        tr_dir = DIRS["article_tr"]
    en_anon = en_dir / "JAIDA_submission_anonymized.docx"
    en_auth = en_dir / "JAIDA_submission_with_authors.docx"
    tr_doc = tr_dir / "makale_turkce.docx"
    create_docx(en_anon, "en", True, en_abstract, en_blocks, refs)
    create_docx(en_auth, "en", False, en_abstract, en_blocks, refs)
    create_docx(tr_doc, "tr", False, tr_abstract, tr_blocks, refs)
    (en_dir / "JAIDA_article_en.md").write_text(
        markdown_text("en", True, en_abstract, en_blocks, refs),
        encoding="utf-8",
    )
    (tr_dir / "makale_turkce.md").write_text(
        markdown_text("tr", False, tr_abstract, tr_blocks, refs),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "english_abstract_words": len(en_abstract.split()),
                "turkish_abstract_words": len(tr_abstract.split()),
                "references": len(refs),
                "documents": [str(en_anon), str(en_auth), str(tr_doc)],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
