"""
Lightweight Entity Extraction & Wikidata/Wikipedia Relationship Lookup.
Extracts candidate proper nouns/entities from titles & snippets, then queries
Wikidata API (with in-memory caching) to attach related entities.
"""

import re
import requests

WIKIDATA_API = "https://www.wikidata.org/w/api.php"
USER_AGENT = "NewsAggregatorBot/1.0 (+https://github.com/news-aggregator)"


def extract_candidate_entities(text: str, max_entities: int = 5) -> list[str]:
    """
    Lightweight regex-based proper noun / capitalized phrase extractor
    (avoids heavy spaCy/LLM models to keep RAM usage low on 8GB machines).
    """
    if not text:
        return []
    # Match capitalized multi-word or single-word English proper nouns
    matches = re.findall(r"\b[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,})*\b", text)
    stopwords = {
        "The", "This", "That", "These", "Those", "What", "When", "Where",
        "Who", "Why", "How", "News", "Top", "World", "Business", "Monday",
        "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    }
    seen = set()
    entities = []
    for m in matches:
        if m not in stopwords and m not in seen:
            seen.add(m)
            entities.append(m)
        if len(entities) >= max_entities:
            break
    return entities


def fetch_wikidata_related(entity_name: str, cache: dict) -> list[str]:
    """Query Wikidata search API for entity description/aliases as related terms."""
    if entity_name in cache:
        return cache[entity_name]

    related = []
    try:
        resp = requests.get(
            WIKIDATA_API,
            params={
                "action": "wbsearchentities",
                "search": entity_name,
                "language": "en",
                "format": "json",
                "limit": 2,
            },
            headers={"User-Agent": USER_AGENT},
            timeout=5,
        )
        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("search", []):
                label = item.get("label", "")
                desc = item.get("description", "")
                if label and label.lower() != entity_name.lower():
                    related.append(label)
                if desc:
                    # Extract key capitalized terms from description if any
                    related.extend(extract_candidate_entities(desc, max_entities=2))
    except Exception:
        pass

    deduped = list(dict.fromkeys(related))[:4]
    cache[entity_name] = deduped
    return deduped


def enrich_entities(articles: list[dict], lookup_wikidata: bool = True) -> list[dict]:
    """Attach `entities` and `related_entities` to each article."""
    cache: dict[str, list[str]] = {}
    for art in articles:
        text = f"{art.get('title', '')} {art.get('snippet', '')}"
        ents = extract_candidate_entities(text)
        rel_ents = []
        if lookup_wikidata:
            for ent in ents[:2]:  # Limit API calls per article
                rel_ents.extend(fetch_wikidata_related(ent, cache))
        art["entities"] = ents
        art["related_entities"] = list(dict.fromkeys(rel_ents))
    return articles
