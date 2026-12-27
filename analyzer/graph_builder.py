"""
Dual-Mode Knowledge Graph Builder
- Mode 1: Topic & Entity Clustering (Vector Similarity + Shared Entities)
- Mode 2: Cause & Effect Inference (Free Gemini API with graceful fallback)
"""

import json
import os
import numpy as np
import requests
from sklearn.metrics.pairwise import cosine_similarity

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.0-flash:generateContent"
)


def build_topic_entity_graph(
    articles: list[dict], embeddings: np.ndarray, sim_threshold: float = 0.50
) -> dict:
    """
    Mode 1: Connect articles that share high semantic similarity or common entities.
    """
    nodes = [
        {
            "id": art["id"],
            "label": art["title"][:80],
            "category": art.get("category", "general"),
            "region": art.get("region", "GLOBAL"),
            "credibility_score": art.get("credibility_score", 60.0),
        }
        for art in articles
    ]

    edges = []
    if len(articles) < 2:
        return {"nodes": nodes, "edges": edges}

    sim_matrix = cosine_similarity(embeddings)
    for i in range(len(articles)):
        ents_i = set(articles[i].get("entities", []))
        for j in range(i + 1, len(articles)):
            sim = float(sim_matrix[i][j])
            ents_j = set(articles[j].get("entities", []))
            shared_ents = sorted(ents_i.intersection(ents_j))

            if sim >= sim_threshold or shared_ents:
                reason = (
                    f"Shared entities: {', '.join(shared_ents)}"
                    if shared_ents
                    else f"Semantic similarity ({sim:.2f})"
                )
                edges.append(
                    {
                        "source": articles[i]["id"],
                        "target": articles[j]["id"],
                        "weight": round(max(sim, 0.6 if shared_ents else sim), 3),
                        "reason": reason,
                    }
                )

    return {"nodes": nodes, "edges": edges}


def build_cause_effect_graph(
    articles: list[dict], skip_llm: bool = False, max_articles: int = 12
) -> dict:
    """
    Mode 2: Use Free Gemini API to infer Cause -> Effect links between top articles.
    Falls back to empty edges with a status note if GEMINI_API_KEY is not set.
    """
    top_articles = articles[:max_articles]
    nodes = [
        {
            "id": art["id"],
            "label": art["title"][:80],
            "category": art.get("category", "general"),
            "region": art.get("region", "GLOBAL"),
        }
        for art in top_articles
    ]

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if skip_llm or not api_key or len(top_articles) < 2:
        return {
            "nodes": nodes,
            "edges": [],
            "status": "skipped_no_api_key" if not api_key else "skipped_by_flag",
        }

    headlines_text = "\n".join(
        f"- [{art['id']}] {art['title']}" for art in top_articles
    )
    prompt = (
        "Analyze these news headlines and identify clear Cause -> Effect relationships "
        "where event A directly influences or causes event B.\n"
        "Return ONLY a JSON array of objects with keys: "
        '"source" (id of cause), "target" (id of effect), "reason" (short explanation).\n'
        "If no clear causal link exists, return [].\n\n"
        f"Headlines:\n{headlines_text}"
    )

    edges = []
    status = "ok"
    try:
        resp = requests.post(
            f"{GEMINI_API_URL}?key={api_key}",
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        raw_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "[]")
        )
        # Strip markdown code fences if present
        cleaned = raw_text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(cleaned)
        valid_ids = {a["id"] for a in top_articles}
        for edge in parsed:
            if (
                isinstance(edge, dict)
                and edge.get("source") in valid_ids
                and edge.get("target") in valid_ids
                and edge["source"] != edge["target"]
            ):
                edges.append(
                    {
                        "source": edge["source"],
                        "target": edge["target"],
                        "reason": str(edge.get("reason", ""))[:160],
                    }
                )
    except Exception as exc:
        status = f"llm_error: {exc}"

    return {"nodes": nodes, "edges": edges, "status": status}
