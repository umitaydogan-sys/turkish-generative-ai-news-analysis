from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlparse

import feedparser
import pandas as pd
import requests

from config import DIRS, END_DATE, QUERY_FAMILIES, START_DATE


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 Chrome/140 Safari/537.36 "
    "JAIDA-academic-research/1.0"
)
GOOGLE_RSS = "https://news.google.com/rss/search"
GDELT_DOC = "https://api.gdeltproject.org/api/v2/doc/doc"


def month_windows(start: str, end: str):
    current = pd.Timestamp(start).normalize()
    final = pd.Timestamp(end).normalize()
    while current <= final:
        next_month = current + pd.offsets.MonthBegin(1)
        yield current.date(), min((next_month - pd.Timedelta(days=1)).date(), final.date())
        current = next_month


def next_day(value: date) -> date:
    return (pd.Timestamp(value) + pd.Timedelta(days=1)).date()


def build_google_url(query: str, start: date, end: date) -> str:
    bounded = f"{query} after:{(start - pd.Timedelta(days=1)).isoformat()} before:{next_day(end).isoformat()}"
    return (
        f"{GOOGLE_RSS}?q={quote(bounded)}&hl=tr&gl=TR&ceid=TR%3Atr"
    )


def text_of(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        return str(
            value.get("title")
            or value.get("value")
            or value.get("#text")
            or ""
        )
    return str(value)


def domain_of(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host.removeprefix("www.")


def probe_gdelt(session: requests.Session, log_rows: list[dict]) -> None:
    params = {
        "query": "ChatGPT sourcelang:turkish",
        "mode": "ArtList",
        "format": "json",
        "maxrecords": 10,
        "startdatetime": "20230101000000",
        "enddatetime": "20230131235959",
        "sort": "datedesc",
    }
    started = datetime.now(timezone.utc)
    status = None
    body_preview = ""
    error = ""
    count = None
    try:
        response = session.get(GDELT_DOC, params=params, timeout=75)
        status = response.status_code
        body_preview = response.text[:500]
        if response.ok:
            payload = response.json()
            count = len(payload.get("articles", []))
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    log_rows.append(
        {
            "source": "GDELT_DOC_2.0",
            "query_family": "feasibility_probe",
            "period_start": "2023-01-01",
            "period_end": "2023-01-31",
            "request_url": requests.Request("GET", GDELT_DOC, params=params).prepare().url,
            "retrieved_at_utc": started.isoformat(),
            "http_status": status,
            "returned_records": count,
            "error": error,
            "response_preview": body_preview.replace("\r", " ").replace("\n", " "),
        }
    )


def collect_google_news(
    session: requests.Session,
    pause: float,
    limit_windows: int | None = None,
) -> tuple[list[dict], list[dict]]:
    rows: list[dict] = []
    logs: list[dict] = []
    windows = list(month_windows(START_DATE, END_DATE))
    if limit_windows:
        windows = windows[:limit_windows]
    for start, end in windows:
        for family, query in QUERY_FAMILIES.items():
            url = build_google_url(query, start, end)
            retrieved = datetime.now(timezone.utc)
            status = None
            error = ""
            feed_items = []
            try:
                response = session.get(url, timeout=60)
                status = response.status_code
                response.raise_for_status()
                parsed = feedparser.parse(response.content)
                if getattr(parsed, "bozo", False) and not parsed.entries:
                    raise RuntimeError(str(parsed.bozo_exception))
                feed_items = parsed.entries
                raw_path = DIRS["data_raw"] / f"google_{start:%Y%m}_{family}.xml"
                raw_path.write_bytes(response.content)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            accepted_in_window = 0
            for item in feed_items:
                published = pd.to_datetime(item.get("published", ""), utc=True, errors="coerce")
                if pd.isna(published):
                    continue
                published_date = published.date()
                if not (start <= published_date <= end):
                    continue
                source = item.get("source", {})
                source_name = text_of(source).strip()
                source_url = ""
                if isinstance(source, dict):
                    source_url = str(source.get("href") or source.get("url") or "").strip()
                title = str(item.get("title", "")).strip()
                google_url = str(item.get("link", "")).strip()
                if not title or not google_url:
                    continue
                record_key = f"{title}|{published_date.isoformat()}|{source_name}"
                rows.append(
                    {
                        "record_id": hashlib.sha256(record_key.encode("utf-8")).hexdigest()[:20],
                        "title": title,
                        "publication_date": published_date.isoformat(),
                        "source_name": source_name,
                        "source_domain": domain_of(source_url),
                        "url": google_url,
                        "google_news_url": google_url,
                        "source_home_url": source_url,
                        "language": "tr",
                        "query_term": family,
                        "retrieval_date": retrieved.date().isoformat(),
                        "retrieval_timestamp_utc": retrieved.isoformat(),
                        "discovery_source": "Google News RSS",
                        "article_type": "unverified_news_or_analysis",
                        "raw_text_available": False,
                        "raw_text": "",
                    }
                )
                accepted_in_window += 1
            logs.append(
                {
                    "source": "Google News RSS",
                    "query_family": family,
                    "query_expression": query,
                    "period_start": start.isoformat(),
                    "period_end": end.isoformat(),
                    "request_url": url,
                    "retrieved_at_utc": retrieved.isoformat(),
                    "http_status": status,
                    "returned_records": len(feed_items),
                    "date_valid_records": accepted_in_window,
                    "error": error,
                    "response_preview": "",
                }
            )
            print(
                f"{start:%Y-%m} {family}: http={status} "
                f"feed={len(feed_items)} kept={accepted_in_window}",
                flush=True,
            )
            if pause:
                time.sleep(pause)
    return rows, logs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pause", type=float, default=0.35)
    parser.add_argument("--limit-windows", type=int)
    parser.add_argument("--skip-gdelt-probe", action="store_true")
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.5"})
    query_logs: list[dict] = []
    if not args.skip_gdelt_probe:
        probe_gdelt(session, query_logs)
    records, google_logs = collect_google_news(session, args.pause, args.limit_windows)
    query_logs.extend(google_logs)

    raw_df = pd.DataFrame(records)
    log_df = pd.DataFrame(query_logs)
    raw_out = DIRS["data_raw"] / "news_records_discovered.csv"
    log_out = DIRS["supplementary"] / "search_queries.csv"
    raw_df.to_csv(raw_out, index=False, encoding="utf-8-sig")
    log_df.to_csv(log_out, index=False, encoding="utf-8-sig")
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "record_count": int(len(raw_df)),
        "unique_record_ids": int(raw_df["record_id"].nunique()) if len(raw_df) else 0,
        "query_count": int(len(log_df)),
        "period": [START_DATE, END_DATE],
        "files": [str(raw_out), str(log_out)],
    }
    (DIRS["data_raw"] / "collection_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
