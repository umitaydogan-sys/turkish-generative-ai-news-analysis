from __future__ import annotations

import argparse
import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
import trafilatura
from googlenewsdecoder import new_decoderv1

from config import DIRS, SEED

USER_AGENT = "JAIDA-academic-research/1.0 (+public-news-metadata; no redistribution)"
_robots_cache: dict[str, tuple[bool, str]] = {}
_robots_lock = threading.Lock()


def robots_allowed(url: str) -> tuple[bool, str]:
    parts = urlparse(url)
    root = f"{parts.scheme}://{parts.netloc}"
    with _robots_lock:
        if root in _robots_cache:
            return _robots_cache[root]
    robots_url = root + "/robots.txt"
    try:
        response = requests.get(
            robots_url,
            timeout=12,
            headers={"User-Agent": USER_AGENT},
        )
        if response.status_code >= 400:
            result = (True, f"robots_http_{response.status_code}_default_allow")
        else:
            parser = RobotFileParser()
            parser.set_url(robots_url)
            parser.parse(response.text.splitlines())
            result = (parser.can_fetch(USER_AGENT, url), "robots_parsed")
    except Exception as exc:
        result = (True, f"robots_unavailable_default_allow:{type(exc).__name__}")
    with _robots_lock:
        _robots_cache[root] = result
    return result


def process_row(row: dict, pause: float) -> dict:
    record_id = row["record_id"]
    result = {
        "record_id": record_id,
        "google_news_url": row["url"],
        "original_url": "",
        "decode_status": "failed",
        "robots_allowed": "",
        "robots_note": "",
        "http_status": "",
        "final_url": "",
        "raw_text_available": False,
        "fulltext_word_count": 0,
        "fulltext_sha256": "",
        "extraction_error": "",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "fulltext": "",
    }
    try:
        decoded = new_decoderv1(row["url"])
        if not decoded.get("status"):
            result["extraction_error"] = str(decoded.get("message", "decode_failed"))
            return result
        original_url = str(decoded.get("decoded_url", ""))
        result["original_url"] = original_url
        result["decode_status"] = "success"
        allowed, note = robots_allowed(original_url)
        result["robots_allowed"] = allowed
        result["robots_note"] = note
        if not allowed:
            result["extraction_error"] = "robots_disallowed"
            return result
        response = requests.get(
            original_url,
            timeout=30,
            allow_redirects=True,
            headers={"User-Agent": USER_AGENT, "Accept-Language": "tr-TR,tr;q=0.9"},
        )
        result["http_status"] = response.status_code
        result["final_url"] = response.url
        if response.status_code != 200:
            result["extraction_error"] = f"http_{response.status_code}"
            return result
        content_type = response.headers.get("Content-Type", "")
        if "html" not in content_type.lower():
            result["extraction_error"] = f"unsupported_content_type:{content_type}"
            return result
        text = trafilatura.extract(
            response.content,
            include_comments=False,
            include_tables=False,
            include_images=False,
            include_links=False,
            favor_precision=True,
            output_format="txt",
        )
        text = (text or "").strip()
        word_count = len(text.split())
        if word_count < 80:
            result["extraction_error"] = f"insufficient_extracted_text:{word_count}"
            return result
        result["raw_text_available"] = True
        result["fulltext_word_count"] = word_count
        result["fulltext_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        result["fulltext"] = text
        return result
    except Exception as exc:
        result["extraction_error"] = f"{type(exc).__name__}: {exc}"
        return result
    finally:
        if pause:
            time.sleep(pause)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=int, default=360)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--pause", type=float, default=0.1)
    args = parser.parse_args()
    source = DIRS["data_sample"] / "provisional_frame_sample.csv"
    data = pd.read_csv(source, dtype=str).fillna("")
    data["year"] = pd.to_datetime(data["publication_date"]).dt.year
    target = min(args.target, len(data))
    per_year = target // 3
    sampled = []
    for year, group in data.groupby("year", sort=True):
        n = min(len(group), per_year)
        sampled.append(group.sample(n=n, random_state=SEED + int(year)))
    selected = pd.concat(sampled, ignore_index=True)
    if len(selected) < target:
        remaining = data[~data["record_id"].isin(selected["record_id"])]
        selected = pd.concat(
            [selected, remaining.sample(n=target - len(selected), random_state=SEED)],
            ignore_index=True,
        )

    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(process_row, row, args.pause): row["record_id"]
            for row in selected.to_dict("records")
        }
        for index, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            results.append(result)
            if index % 20 == 0 or index == len(futures):
                successful = sum(bool(item["raw_text_available"]) for item in results)
                print(f"processed={index}/{len(futures)} fulltext_success={successful}", flush=True)

    result_df = pd.DataFrame(results)
    metadata = result_df.drop(columns=["fulltext"])
    metadata.to_csv(
        DIRS["data_clean"] / "article_resolution_metadata.csv",
        index=False,
        encoding="utf-8-sig",
    )
    raw_path = DIRS["data_raw"] / "fulltext_local_research_only.jsonl"
    with raw_path.open("w", encoding="utf-8") as stream:
        for item in results:
            if item["raw_text_available"]:
                stream.write(
                    json.dumps(
                        {
                            "record_id": item["record_id"],
                            "original_url": item["original_url"],
                            "retrieved_at_utc": item["retrieved_at_utc"],
                            "copyright_notice": (
                                "Local analytical copy only; do not redistribute article text."
                            ),
                            "fulltext": item["fulltext"],
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )

    for filename in ("news_corpus_clean.csv", "frame_coded_dataset.csv"):
        path = DIRS["data_clean"] / filename
        frame = pd.read_csv(path, dtype=str).fillna("")
        drop_existing = [
            column for column in (
                "original_url", "decode_status", "robots_allowed", "robots_note",
                "http_status", "final_url", "fulltext_word_count", "fulltext_sha256",
                "extraction_error",
            )
            if column in frame.columns
        ]
        if drop_existing:
            frame = frame.drop(columns=drop_existing)
        frame = frame.merge(metadata, on="record_id", how="left", suffixes=("", "_resolved"))
        frame["raw_text_available"] = frame.get(
            "raw_text_available_resolved", frame["raw_text_available"]
        ).replace("", False)
        frame = frame.drop(
            columns=[c for c in ("raw_text_available_resolved", "google_news_url_resolved")
                     if c in frame.columns]
        )
        frame.to_csv(path, index=False, encoding="utf-8-sig")
    print(
        f"resolved={len(result_df)} decoded={(result_df['decode_status'] == 'success').sum()} "
        f"fulltext={result_df['raw_text_available'].astype(bool).sum()} raw={raw_path}"
    )


if __name__ == "__main__":
    main()
