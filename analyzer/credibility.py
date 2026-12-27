"""
Credibility & Ranking Engine
1. Source Tiering: Base credibility score from source_tier (1=Major, 2=Standard, 3=Minor).
2. Content Cross-Verification: Boosts credibility when multiple distinct sources
   report semantically similar news; flags isolated/outliers if needed.
3. Ranking Formula: Credibility > Source Tier > Region > Category.
"""

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

TIER_BASE_SCORE = {
    1: 80.0,  # Major international/national outlets (e.g., BBC, Reuters)
    2: 65.0,  # Standard aggregators / recognized outlets
    3: 45.0,  # Minor / unverified blogs
}

REGION_WEIGHT = {
    "TH": 30.0,
    "US": 22.0,
    "CN": 22.0,
    "EU": 20.0,
    "GLOBAL": 15.0,
}

CATEGORY_WEIGHT = {
    "politics": 20.0,
    "economy": 18.0,
    "war": 20.0,
    "general": 10.0,
    "entertainment": 5.0,
}


def compute_credibility_and_ranking(
    articles: list[dict], embeddings: np.ndarray
) -> list[dict]:
    """
    Compute credibility_score (0-100) and ranking_score for each article.
    Modifies and returns a new list of enriched article dicts sorted by ranking_score desc.
    """
    if not articles:
        return []

    sim_matrix = cosine_similarity(embeddings) if len(articles) > 1 else np.ones((1, 1))
    enriched = []

    for idx, art in enumerate(articles):
        tier = int(art.get("source_tier", 2))
        base_score = TIER_BASE_SCORE.get(tier, 55.0)

        # Cross-verification: count distinct sources with similarity >= 0.65
        corroborating_sources = set()
        for j, other in enumerate(articles):
            if idx == j:
                continue
            if sim_matrix[idx][j] >= 0.65 and other.get("source") != art.get("source"):
                corroborating_sources.add(other.get("source", ""))

        cross_boost = min(len(corroborating_sources) * 7.5, 20.0)
        credibility_score = round(min(base_score + cross_boost, 100.0), 2)

        # Ranking formula: Credibility > Source Tier > Region > Category
        tier_bonus = (4 - min(max(tier, 1), 3)) * 10.0  # Tier 1=30, Tier 2=20, Tier 3=10
        region_bonus = REGION_WEIGHT.get(art.get("region", "GLOBAL"), 10.0)
        category_bonus = CATEGORY_WEIGHT.get(art.get("category", "general"), 8.0)

        ranking_score = round(
            (credibility_score * 2.0) + tier_bonus + region_bonus + category_bonus, 2
        )

        item = dict(art)
        item["credibility_score"] = credibility_score
        item["corroborated_by"] = sorted(corroborating_sources)
        item["ranking_score"] = ranking_score
        enriched.append(item)

    enriched.sort(key=lambda x: x["ranking_score"], reverse=True)
    return enriched
