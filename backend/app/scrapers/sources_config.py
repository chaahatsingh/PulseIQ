"""Which searches each scraper runs, and which topic/category results belong to.

Categories match the modules in PROJECT_BLUEPRINT.md. Edit freely: new topics
are created automatically the first time they appear.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchQuery:
    query: str
    topic: str
    category: str


BLUESKY_SEARCHES: list[SearchQuery] = [
    SearchQuery("stock market", "Stock Market", "finance"),
    SearchQuery("federal reserve interest rates", "Interest Rates", "finance"),
    SearchQuery("bitcoin", "Crypto", "finance"),
    SearchQuery("election", "Elections", "politics"),
    SearchQuery("artificial intelligence", "AI", "technology"),
    SearchQuery("startup funding", "Startups", "technology"),
    SearchQuery("layoffs", "Layoffs", "jobs"),
    SearchQuery("hiring software engineer", "Tech Hiring", "jobs"),
    SearchQuery("premier league", "Football", "sports"),
    SearchQuery("box office", "Movies", "entertainment"),
    SearchQuery("ransomware", "Ransomware", "cybersecurity"),
    SearchQuery("data breach", "Data Breaches", "cybersecurity"),
]

# Posts per search (Bluesky allows up to 100).
BLUESKY_POSTS_PER_SEARCH = 25

# Only English for now: the v0.3 sentiment models will be English-only.
BLUESKY_LANGUAGE = "en"


@dataclass(frozen=True)
class FeedSource:
    key: str  # short unique name, used to build source_post_id
    url: str
    topic: str
    category: str


RSS_FEEDS: list[FeedSource] = [
    FeedSource("cnbc", "https://www.cnbc.com/id/100003114/device/rss/rss.html", "Markets & Economy", "finance"),
    FeedSource("marketwatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories", "Markets & Economy", "finance"),
    FeedSource("bbc-politics", "https://feeds.bbci.co.uk/news/politics/rss.xml", "Politics News", "politics"),
    FeedSource("npr-politics", "https://feeds.npr.org/1014/rss.xml", "Politics News", "politics"),
    FeedSource("techcrunch", "https://techcrunch.com/feed/", "Tech News", "technology"),
    FeedSource("the-verge", "https://www.theverge.com/rss/index.xml", "Tech News", "technology"),
    FeedSource("ars-technica", "https://feeds.arstechnica.com/arstechnica/index", "Tech News", "technology"),
    FeedSource("weworkremotely", "https://weworkremotely.com/remote-jobs.rss", "Remote Job Listings", "jobs"),
    FeedSource("remotive", "https://remotive.com/remote-jobs/feed", "Remote Job Listings", "jobs"),
    FeedSource("bbc-sport", "https://feeds.bbci.co.uk/sport/rss.xml", "Sports News", "sports"),
    FeedSource("espn", "https://www.espn.com/espn/rss/news", "Sports News", "sports"),
    FeedSource("bbc-entertainment", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml", "Entertainment News", "entertainment"),
    FeedSource("variety", "https://variety.com/feed/", "Entertainment News", "entertainment"),
    FeedSource("krebs", "https://krebsonsecurity.com/feed/", "Security News", "cybersecurity"),
    FeedSource("bleepingcomputer", "https://www.bleepingcomputer.com/feed/", "Security News", "cybersecurity"),
    FeedSource("the-hacker-news", "https://feeds.feedburner.com/TheHackersNews", "Security News", "cybersecurity"),
]

# Cap per feed so a huge feed (e.g. 100 job listings) doesn't dominate a run.
RSS_MAX_ENTRIES_PER_FEED = 30
