"""Settings for the daily briefing. Edit this file to change sources or behavior."""

# Time zone used for "today" and for the date shown on the page.
TIMEZONE = "Asia/Tokyo"

# Gemini model used to cluster and summarize. Flash models are fast, cheap and good enough.
MODEL = "gemini-3.8-flash"
# Tried in order if the main model is overloaded (503/429) or unavailable (404). Each model
# has its own capacity, and the newest ones are often the busiest, so older 3.x Flash models
# come next and the lightweight ones last. Note: Gemini 2.5 models are NOT usable on new
# keys (404 "no longer available to new users") even though the model list shows them.
# Google retires models regularly; if names start failing, check https://ai.google.dev/gemini-api/docs/models
FALLBACK_MODELS = [
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]

# Only articles newer than this are considered.
MAX_ARTICLE_AGE_HOURS = 30
# Analysis outlets post less often, so they get a longer window.
ANALYSIS_ARTICLE_AGE_HOURS = 96
# Cap per feed so one noisy source cannot dominate (and to limit cost).
MAX_ARTICLES_PER_FEED = 25
# Length of each article's feed summary sent to the model.
MAX_SUMMARY_CHARS = 220

# How many previous days of stories the model sees, to track developing stories.
HISTORY_DAYS = 5

# ua=None sends no User-Agent header at all (the Guardian blocks browser-like ones).
# kind: "wire" | "broadcaster" | "newspaper" | "analysis"
SOURCES = [
    {"name": "BBC World", "url": "https://feeds.bbci.co.uk/news/world/rss.xml", "country": "UK", "kind": "broadcaster"},
    {"name": "Guardian World", "url": "https://www.theguardian.com/world/rss", "country": "UK", "kind": "newspaper", "ua": None},
    {"name": "Al Jazeera", "url": "https://www.aljazeera.com/xml/rss/all.xml", "country": "Qatar", "kind": "broadcaster"},
    {"name": "DW", "url": "https://rss.dw.com/rdf/rss-en-world", "country": "Germany", "kind": "broadcaster"},
    {"name": "France 24", "url": "https://www.france24.com/en/rss", "country": "France", "kind": "broadcaster"},
    {"name": "NPR World", "url": "https://feeds.npr.org/1004/rss.xml", "country": "US", "kind": "broadcaster"},
    {"name": "CNA", "url": "https://www.channelnewsasia.com/rssfeeds/8395986", "country": "Singapore", "kind": "broadcaster"},
    {"name": "Nikkei Asia", "url": "https://asia.nikkei.com/rss/feed/nar", "country": "Japan", "kind": "newspaper"},
    {"name": "SCMP", "url": "https://www.scmp.com/rss/91/feed", "country": "Hong Kong/China", "kind": "newspaper"},
    {"name": "The Diplomat", "url": "https://thediplomat.com/feed/", "country": "US/Asia-Pacific", "kind": "analysis"},
    {"name": "Middle East Eye", "url": "https://www.middleeasteye.net/rss", "country": "UK/Middle East", "kind": "newspaper"},
    {"name": "Africanews", "url": "https://www.africanews.com/feed/rss", "country": "France/Africa", "kind": "broadcaster"},
    {"name": "AllAfrica", "url": "https://allafrica.com/tools/headlines/rdf/latest/headlines.rdf", "country": "Africa", "kind": "newspaper"},
    {"name": "The Hindu", "url": "https://www.thehindu.com/news/international/feeder/default.rss", "country": "India", "kind": "newspaper"},
    {"name": "Foreign Policy", "url": "https://foreignpolicy.com/feed/", "country": "US", "kind": "analysis"},
    {"name": "Crisis Group", "url": "https://www.crisisgroup.org/rss.xml", "country": "Belgium", "kind": "analysis"},
    {"name": "War on the Rocks", "url": "https://warontherocks.com/feed/", "country": "US", "kind": "analysis"},
    {"name": "Reuters", "url": "https://news.google.com/rss/search?q=site:reuters.com+world&hl=en-US&gl=US&ceid=US:en", "country": "UK", "kind": "wire", "strip_suffix": " - Reuters"},
    {"name": "AP", "url": "https://news.google.com/rss/search?q=site:apnews.com+world&hl=en-US&gl=US&ceid=US:en", "country": "US", "kind": "wire", "strip_suffix": " - AP News"},
    # Latin America (no dedicated feed existed before)
    {"name": "BBC Latin America", "url": "https://feeds.bbci.co.uk/news/world/latin_america/rss.xml", "country": "UK", "kind": "broadcaster"},
    {"name": "MercoPress", "url": "https://en.mercopress.com/rss", "country": "Uruguay", "kind": "wire"},
    {"name": "Reuters LatAm", "url": "https://news.google.com/rss/search?q=site%3Areuters.com+%28Brazil+OR+Mexico+OR+Argentina+OR+Venezuela+OR+Colombia+OR+Chile+OR+Peru+OR+Cuba+OR+Bolivia+OR+Ecuador+OR+Panama+OR+Haiti+OR+Guatemala+OR+Honduras+OR+Nicaragua+OR+Uruguay+OR+Paraguay%29+when%3A1d&hl=en-US&gl=US&ceid=US:en", "country": "UK", "kind": "wire", "strip_suffix": " - Reuters"},
]
