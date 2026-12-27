"""
News Collector Script
Fetches news metadata (title, snippet, og_image, published_at, source, region, category, url)
from configured RSS feeds and GDELT API, then saves to data/raw_news.json.
"""

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import feedparser
import requests
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from config import GDELT_API_URL, GDELT_QUERIES, REQUEST_TIMEOUT, RSS_SOURCES, USER_AGENT


def clean_html(raw_html: str) -> str:
    """Strip HTML tags and normalize whitespace for snippets."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def make_id(url: str, title: str) -> str:
    """Generate a deterministic short ID from URL or title."""
    key = (url or title).encode("utf-8")
    return hashlib.sha256(key).hexdigest()[:16]


def parse_date(date_str: str) -> str:
    """Parse date string into ISO 8601 UTC format."""
    if not date_str:
        return datetime.now(timezone.utc).isoformat()
    try:
        dt = date_parser.parse(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return datetime.now(timezone.utc).isoformat()


def extract_og_image(url: str, fetch_og: bool = False) -> str:
    """
    Optionally fetch only the <head> meta og:image from the target URL.
    Disabled by default in fast/lightweight mode to avoid blocking or slowdowns.
    """
    if not fetch_og or not url:
        return ""
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
        resp.raise_for_status()
        # Read only first 32KB to find og:image without downloading full page
        chunk = resp.raw.read(32768, decode_content=True)
        soup = BeautifulSoup(chunk, "html.parser")
        tag = soup.find("meta", property="og:image")
        if tag and tag.get("content"):
            return tag["content"].strip()
    except Exception:
        pass
    return ""


def fetch_rss_source(source_cfg: dict, limit: int, fetch_og: bool) -> list[dict]:
    """Fetch entries from a single RSS feed."""
    items = []
    try:
        resp = requests.get(
            source_cfg["url"],
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)

        for entry in feed.entries[:limit]:
            title = clean_html(entry.get("title", ""))
            url = entry.get("link", "").strip()
            if not title or not url:
                continue

            snippet = clean_html(entry.get("summary", entry.get("description", "")))
            published_at = parse_date(entry.get("published", entry.get("updated", "")))

            # Try media_thumbnail / media_content from RSS first
            og_image = ""
            if entry.get("media_thumbnail"):
                og_image = entry["media_thumbnail"][0].get("url", "")
            elif entry.get("media_content"):
                og_image = entry["media_content"][0].get("url", "")
            elif fetch_og:
                og_image = extract_og_image(url, fetch_og=True)

            source_name = source_cfg["name"]
            if hasattr(entry, "source") and isinstance(entry.source, dict):
                source_name = entry.source.get("title", source_name)

            items.append(
                {
                    "id": make_id(url, title),
                    "title": title,
                    "snippet": snippet[:400],
                    "og_image": og_image,
                    "published_at": published_at,
                    "source": source_name,
                    "source_tier": source_cfg.get("source_tier", 2),
                    "region": source_cfg["region"],
                    "category": source_cfg["category"],
                    "url": url,
                }
            )
    except Exception as exc:
        print(f"[WARN] Failed RSS '{source_cfg['name']}': {exc}")
    return items


def fetch_gdelt_source(gdelt_cfg: dict, limit: int) -> list[dict]:
    """Fetch articles from GDELT 2.0 Doc API (JSON mode)."""
    items = []
    try:
        params = {
            "query": gdelt_cfg["query"],
            "mode": "ArtList",
            "maxrecords": limit,
            "format": "json",
            "sort": "DateDesc",
        }
        resp = requests.get(
            GDELT_API_URL,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        for art in data.get("articles", [])[:limit]:
            title = clean_html(art.get("title", ""))
            url = art.get("url", "").strip()
            if not title or not url:
                continue
            items.append(
                {
                    "id": make_id(url, title),
                    "title": title,
                    "snippet": "",
                    "og_image": art.get("socialimage", ""),
                    "published_at": parse_date(art.get("seendate", "")),
                    "source": art.get("domain", gdelt_cfg["name"]),
                    "source_tier": gdelt_cfg.get("source_tier", 2),
                    "region": gdelt_cfg["region"],
                    "category": gdelt_cfg["category"],
                    "url": url,
                }
            )
    except Exception as exc:
        print(f"[WARN] Failed GDELT '{gdelt_cfg['name']}': {exc}")
    return items


def main():
    parser = argparse.ArgumentParser(description="Fetch news metadata from RSS & GDELT.")
    parser.add_argument("--limit", type=int, default=10, help="Max items per source")
    parser.add_argument(
        "--output",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "data" / "raw_news.json"),
        help="Output JSON file path",
    )
    parser.add_argument(
        "--fetch-og",
        action="store_true",
        help="Attempt to fetch og:image from article <head> if missing in RSS",
    )
    args = parser.parse_args()

    all_items: list[dict] = []
    seen_ids: set[str] = set()

    for src in RSS_SOURCES:
        fetched = fetch_rss_source(src, limit=args.limit, fetch_og=args.fetch_og)
        for item in fetched:
            if item["id"] not in seen_ids:
                seen_ids.add(item["id"])
                all_items.append(item)

    for g_src in GDELT_QUERIES:
        fetched = fetch_gdelt_source(g_src, limit=args.limit)
        for item in fetched:
            if item["id"] not in seen_ids:
                seen_ids.add(item["id"])
                all_items.append(item)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "count": len(all_items),
                "articles": all_items,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"[OK] Saved {len(all_items)} articles to {out_path}")


if __name__ == "__main__":
    main()
