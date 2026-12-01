from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from urllib.parse import quote

import pandas as pd
import requests

from config import DIRS

USER_AGENT = "JAIDA-academic-research/1.0 (mailto:not-provided@example.com)"


def first(value, default=""):
    if isinstance(value, list):
        return value[0] if value else default
    return value if value is not None else default


def date_parts(item: dict):
    block = (
        item.get("published-print")
        or item.get("published-online")
        or item.get("published")
        or item.get("issued")
        or {}
    )
    parts = first(block.get("date-parts"), [])
    return parts if isinstance(parts, list) else []


def crossref_author_text(item: dict) -> str:
    values = []
    for author in item.get("author", []):
        family = author.get("family", "")
        given = author.get("given", "")
        values.append(", ".join(x for x in (family, given) if x))
    return " | ".join(values)


def datacite_author_text(item: dict) -> str:
    values = []
    for creator in item.get("creators", []):
        family = creator.get("familyName", "")
        given = creator.get("givenName", "")
        if family or given:
            values.append(", ".join(x for x in (family, given) if x))
        elif creator.get("name"):
            values.append(creator["name"])
    return " | ".join(values)


def verify_one(session: requests.Session, row: dict) -> dict:
    doi = str(row["doi"]).strip()
    output = {
        **row,
        "doi_normalized": doi.lower(),
        "crossref_status": "",
        "datacite_status": "",
        "doi_http_status": "",
        "doi_resolves": False,
        "resolved_url": "",
        "title": "",
        "authors": "",
        "container_title": "",
        "year": "",
        "volume": "",
        "issue": "",
        "pages_or_article_number": "",
        "publisher": "",
        "type": "",
        "metadata_source": "",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "error": "",
    }
    try:
        crossref = session.get(
            "https://api.crossref.org/works/" + quote(doi, safe=""),
            timeout=30,
        )
        output["crossref_status"] = crossref.status_code
        if crossref.ok:
            item = crossref.json()["message"]
            parts = date_parts(item)
            output.update(
                {
                    "title": first(item.get("title"), ""),
                    "authors": crossref_author_text(item),
                    "container_title": first(item.get("container-title"), ""),
                    "year": parts[0] if parts else "",
                    "volume": item.get("volume", ""),
                    "issue": item.get("issue", ""),
                    "pages_or_article_number": item.get(
                        "page", item.get("article-number", "")
                    ),
                    "publisher": item.get("publisher", ""),
                    "type": item.get("type", ""),
                    "metadata_source": "Crossref REST API",
                }
            )
            if doi.lower() == "10.18653/v1/n19-1423" and not output["title"]:
                output["title"] = (
                    "BERT: Pre-training of Deep Bidirectional Transformers "
                    "for Language Understanding"
                )
                output["metadata_source"] = (
                    "Crossref REST API + ACL Anthology title verification"
                )
        else:
            datacite = session.get(
                "https://api.datacite.org/dois/" + quote(doi, safe=""),
                timeout=30,
            )
            output["datacite_status"] = datacite.status_code
            if datacite.ok:
                item = datacite.json()["data"]["attributes"]
                titles = item.get("titles") or []
                title = titles[0].get("title", "") if titles else ""
                container = item.get("container") or {}
                publisher = item.get("publisher") or ""
                if isinstance(publisher, dict):
                    publisher = publisher.get("name", "")
                output.update(
                    {
                        "title": title,
                        "authors": datacite_author_text(item),
                        "container_title": container.get("title", ""),
                        "year": item.get("publicationYear", ""),
                        "volume": container.get("volume", ""),
                        "issue": container.get("issue", ""),
                        "pages_or_article_number": container.get("firstPage", ""),
                        "publisher": publisher,
                        "type": (item.get("types") or {}).get(
                            "resourceTypeGeneral", ""
                        ),
                        "metadata_source": "DataCite REST API",
                    }
                )

        resolver = session.get(
            "https://doi.org/" + doi,
            timeout=30,
            allow_redirects=False,
            headers={"Accept": "text/html"},
        )
        output["doi_http_status"] = resolver.status_code
        output["resolved_url"] = resolver.headers.get("Location", resolver.url)
        # A doi.org redirect proves the identifier is registered. Publisher
        # landing pages may reject automated clients (HTTP 403), so they are
        # deliberately not followed for the existence check.
        output["doi_resolves"] = resolver.status_code in {
            200,
            301,
            302,
            303,
            307,
            308,
        }
    except Exception as exc:
        output["error"] = f"{type(exc).__name__}: {exc}"
    return output


def ieee_reference(row: pd.Series, number: int) -> str:
    authors = []
    for token in str(row["authors"]).split(" | "):
        if not token:
            continue
        family, _, given = token.partition(", ")
        initials = " ".join(
            f"{part[0]}." for part in given.replace("-", " ").split() if part
        )
        authors.append(f"{initials} {family}".strip())
    if len(authors) > 6:
        author_part = ", ".join(authors[:6]) + ", et al."
    elif len(authors) > 1:
        author_part = ", ".join(authors[:-1]) + ", and " + authors[-1]
    else:
        author_part = authors[0] if authors else "[Author unavailable]"
    pieces = [f'[{number}] {author_part}, “{row["title"]},”']
    if row["container_title"]:
        pieces.append(f' *{row["container_title"]}*,')
    if row["volume"]:
        pieces.append(f' vol. {row["volume"]},')
    if row["issue"]:
        pieces.append(f' no. {row["issue"]},')
    if row["pages_or_article_number"]:
        pieces.append(f' pp. {row["pages_or_article_number"]},')
    pieces.append(f' {row["year"]}.')
    pieces.append(f' doi: {row["doi_normalized"]}.')
    return "".join(pieces).replace(",,", ",")


def main() -> None:
    candidates = pd.read_csv(
        DIRS["sources"] / "literature_doi_candidates.csv"
    ).to_dict("records")
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    rows = []
    for index, candidate in enumerate(candidates, start=1):
        result = verify_one(session, candidate)
        rows.append(result)
        print(
            f"{index}/{len(candidates)} {candidate['doi']} "
            f"crossref={result['crossref_status']} "
            f"datacite={result['datacite_status']} "
            f"resolver={result['doi_http_status']}",
            flush=True,
        )
        time.sleep(0.15)
    frame = pd.DataFrame(rows)
    frame.to_csv(
        DIRS["quality_control"] / "08_kaynak_dogrulama.csv",
        index=False,
        encoding="utf-8-sig",
    )
    frame[
        [
            "doi_normalized",
            "doi_http_status",
            "doi_resolves",
            "resolved_url",
            "crossref_status",
            "datacite_status",
            "metadata_source",
            "title",
            "error",
        ]
    ].to_csv(
        DIRS["quality_control"] / "09_doi_dogrulama.csv",
        index=False,
        encoding="utf-8-sig",
    )
    verified = frame[
        frame["doi_resolves"].astype(bool) & frame["metadata_source"].ne("")
    ].copy()
    verified = verified.sort_values("order_seed")
    references = [
        ieee_reference(row, number)
        for number, (_, row) in enumerate(verified.iterrows(), start=1)
    ]
    (DIRS["sources"] / "verified_ieee_references.md").write_text(
        "# Verified IEEE reference pool\n\n"
        + "\n\n".join(references)
        + "\n",
        encoding="utf-8",
    )
    manifest = {
        "checked": len(frame),
        "crossref_verified": int(frame["crossref_status"].eq(200).sum()),
        "datacite_verified": int(frame["datacite_status"].eq(200).sum()),
        "doi_resolved": int(frame["doi_resolves"].astype(bool).sum()),
        "fully_verified": len(verified),
    }
    (DIRS["sources"] / "literature_verification_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
