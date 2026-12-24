"""Project-wide paths and crawler settings."""

from __future__ import annotations

from datetime import timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_HTML_DIR = RAW_DIR / "html"
PROCESSED_DIR = DATA_DIR / "processed"
ASSETS_DIR = ROOT / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
FONTS_DIR = ASSETS_DIR / "fonts"
REPORTS_DIR = ROOT / "reports"

LIST_URL = "https://www.news.cn/tech/"
SOURCE_NAME = "新华网科技频道"
CHANNEL = "科技"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36 KeWenInsightCourseProject/1.0"
)
REQUEST_TIMEOUT = (8, 25)
MAX_RETRIES = 3
DEFAULT_MIN_DELAY = 0.65
DEFAULT_MAX_DELAY = 1.05

TZ = timezone(timedelta(hours=8))

RAW_CSV = RAW_DIR / "news_raw.csv"
RAW_JSON = RAW_DIR / "news_raw.json"
CRAWL_LOG = RAW_DIR / "crawl_log.json"
CLEAN_CSV = PROCESSED_DIR / "news_clean.csv"
WORD_FREQ_CSV = PROCESSED_DIR / "word_frequency.csv"
CATEGORY_CSV = PROCESSED_DIR / "category_summary.csv"
DAILY_CSV = PROCESSED_DIR / "daily_summary.csv"
SUMMARY_JSON = PROCESSED_DIR / "analysis_summary.json"
STOPWORDS_PATH = DATA_DIR / "stopwords_zh.txt"

REQUIRED_RAW_FIELDS = [
    "id",
    "title",
    "url",
    "source",
    "channel",
    "published_date",
    "author",
    "crawl_time",
    "body",
    "images",
    "cover_image",
]


def ensure_directories() -> None:
    """Create runtime directories without touching existing project files."""

    for directory in (
        RAW_DIR,
        RAW_HTML_DIR,
        PROCESSED_DIR,
        IMAGES_DIR,
        FONTS_DIR,
        REPORTS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
