"""
Main Analyzer Pipeline
Reads data/raw_news.json, computes multilingual embeddings, credibility & ranking,
entities + Wikidata relations, and dual-mode knowledge graphs, then writes:
- data/analyzed_news.json
- data/knowledge_graph.json
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    from sklearn.feature_extraction.text import TfidfVectorizer
    HAS_SENTENCE_TRANSFORMERS = False

from credibility import compute_credibility_and_ranking
from entities import enrich_entities
from graph_builder import build_cause_effect_graph, build_topic_entity_graph

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def select_balanced_articles(articles: list[dict], limit: int) -> list[dict]:
    """Select up to `limit` articles evenly distributed across regions (round-robin)."""
    if len(articles) <= limit:
        return articles
    by_region: dict[str, list[dict]] = {}
    for art in articles:
        reg = art.get("region", "GLOBAL")
        by_region.setdefault(reg, []).append(art)

    selected: list[dict] = []
    while len(selected) < limit and any(by_region.values()):
        for reg in list(by_region.keys()):
            if by_region[reg] and len(selected) < limit:
                selected.append(by_region[reg].pop(0))
    return selected


def main():
    parser = argparse.ArgumentParser(description="Analyze collected news articles.")
    parser.add_argument(
        "--input",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "data" / "raw_news.json"),
        help="Input raw_news.json path",
    )
    parser.add_argument(
        "--out-dir",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "data"),
        help="Output directory for analyzed_news.json and knowledge_graph.json",
    )
    parser.add_argument("--limit", type=int, default=50, help="Max articles to process")
    parser.add_argument(
        "--skip-llm",
        action="store_true",
        help="Skip Gemini API Cause & Effect inference",
    )
    parser.add_argument(
        "--skip-wikidata",
        action="store_true",
        help="Skip Wikidata API entity lookup",
    )
    args = parser.parse_args()

    in_path = Path(args.input)
    if not in_path.exists():
        raise FileNotFoundError(f"Input file not found: {in_path}")

    with open(in_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    articles = select_balanced_articles(raw_data.get("articles", []), args.limit)
    if not articles:
        print("[WARN] No articles to analyze.")
        return

    texts = [f"{a.get('title', '')}. {a.get('snippet', '')}" for a in articles]
    if HAS_SENTENCE_TRANSFORMERS:
        print(f"[INFO] Loading embedding model: {MODEL_NAME} ...")
        model = SentenceTransformer(MODEL_NAME)
        embeddings = model.encode(texts, show_progress_bar=False)
    else:
        print("[WARN] sentence-transformers not available; using lightweight TF-IDF fallback.")
        vectorizer = TfidfVectorizer(max_features=384)
        embeddings = vectorizer.fit_transform(texts).toarray()

    print("[INFO] Computing credibility & ranking...")
    ranked_articles = compute_credibility_and_ranking(articles, embeddings)

    print("[INFO] Extracting entities & Wikidata relations...")
    ranked_articles = enrich_entities(
        ranked_articles, lookup_wikidata=not args.skip_wikidata
    )

    # Recompute embeddings order to match ranked_articles
    id_to_emb = {art["id"]: embeddings[i] for i, art in enumerate(articles)}
    ranked_embeddings = [id_to_emb[art["id"]] for art in ranked_articles]

    print("[INFO] Building Dual-Mode Knowledge Graph...")
    mode1_graph = build_topic_entity_graph(ranked_articles, ranked_embeddings)
    mode2_graph = build_cause_effect_graph(ranked_articles, skip_llm=args.skip_llm)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).isoformat()

    # Save analyzed_news.json (include compact embeddings for client-side semantic search)
    for idx, art in enumerate(ranked_articles):
        art["embedding"] = [round(float(x), 4) for x in ranked_embeddings[idx]]

    analyzed_path = out_dir / "analyzed_news.json"
    with open(analyzed_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "analyzed_at": now_iso,
                "count": len(ranked_articles),
                "articles": ranked_articles,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    graph_path = out_dir / "knowledge_graph.json"
    with open(graph_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "generated_at": now_iso,
                "mode1_topic_entity": mode1_graph,
                "mode2_cause_effect": mode2_graph,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"[OK] Saved {len(ranked_articles)} analyzed articles to {analyzed_path}")
    print(f"[OK] Saved knowledge graph to {graph_path}")


if __name__ == "__main__":
    main()
