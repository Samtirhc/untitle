"""
Configuration for news sources (RSS Feeds and Free APIs).
Covers Thailand, major powers (US, China, Europe), and key categories
(politics, economy, war/conflict, general) without scraping full article bodies.
"""

RSS_SOURCES = [
    {
        "name": "Google News TH - Top",
        "url": "https://news.google.com/rss?hl=th&gl=TH&ceid=TH:th",
        "region": "TH",
        "category": "general",
        "source_tier": 2,
    },
    {
        "name": "Google News TH - Business",
        "url": "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=th&gl=TH&ceid=TH:th",
        "region": "TH",
        "category": "economy",
        "source_tier": 2,
    },
    {
        "name": "Google News US - World",
        "url": "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en",
        "region": "US",
        "category": "politics",
        "source_tier": 2,
    },
    {
        "name": "BBC News - World",
        "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
        "region": "EU",
        "category": "politics",
        "source_tier": 1,
    },
    {
        "name": "BBC News - Business",
        "url": "https://feeds.bbci.co.uk/news/business/rss.xml",
        "region": "EU",
        "category": "economy",
        "source_tier": 1,
    },
]

GDELT_API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
GDELT_QUERIES = [
    {
        "name": "GDELT - Global Economy & Geopolitics",
        "query": "(economy OR trade OR conflict OR election) sourcelang:english",
        "region": "GLOBAL",
        "category": "economy",
        "source_tier": 2,
    }
]

REQUEST_TIMEOUT = 15
USER_AGENT = "NewsAggregatorBot/1.0 (+https://github.com/news-aggregator)"
