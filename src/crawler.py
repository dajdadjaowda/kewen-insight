"""Polite crawler for the public Xinhua technology-news listing.

The crawler intentionally uses only publicly accessible list/article pages,
identifies itself, waits between requests, and limits retries. It demonstrates
the course workflow: requests -> encoding detection with chardet ->
BeautifulSoup parsing -> text/CSV/JSON/binary storage.
"""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import random
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlunparse, urlparse

import chardet
import requests
from bs4 import BeautifulSoup

from src import config

LOGGER = logging.getLogger(__name__)

_ARTICLE_RE = re.compile(
    r"^https?://www\.news\.cn/tech/\d{8}/[0-9a-f]{16,}/c\.html$", re.IGNORECASE
)
_ID_RE = re.compile(r"/tech/\d{8}/([0-9a-f]+)/c\.html$", re.IGNORECASE)
_SPACE_RE = re.compile(r"\s+")


def normalize_space(value: str) -> str:
    """Collapse all runs of whitespace to one ordinary space."""

    return _SPACE_RE.sub(" ", value or "").strip()


def detect_encoding(content: bytes, declared: str | None = None) -> tuple[str, float]:
    """Detect a page's encoding with chardet and normalise Chinese aliases."""

    guess = chardet.detect(content[:30000])
    encoding = (guess.get("encoding") or declared or "utf-8").lower()
    if encoding in {"gb2312", "gbk", "gb_2312", "gb_2312-80"}:
        encoding = "gb18030"
    try:
        content.decode(encoding)
    except (LookupError, UnicodeDecodeError):
        encoding = declared or "utf-8"
    return encoding, float(guess.get("confidence") or 0.0)


def decode_html(content: bytes, declared: str | None = None) -> tuple[str, str, float]:
    """Decode bytes and return ``(html, encoding, confidence)``."""

    encoding, confidence = detect_encoding(content, declared)
    return content.decode(encoding, errors="replace"), encoding, confidence


def normalize_article_url(url: str) -> str:
    """Use HTTPS and remove URL fragments/queries from article identifiers."""

    parsed = urlparse(urljoin(config.LIST_URL, url.strip()))
    path = parsed.path or "/"
    return urlunparse(("https", "www.news.cn", path, "", "", ""))


def parse_listing(html_text: str, list_url: str = config.LIST_URL) -> list[dict[str, str]]:
    """Extract unique technology-news links from the channel landing page."""

    soup = BeautifulSoup(html_text, "lxml")
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "")
        absolute = urljoin(list_url, href)
        if not _ARTICLE_RE.match(absolute):
            continue
        url = normalize_article_url(absolute)
        title = normalize_space(anchor.get_text(" ", strip=True))
        if len(title) < 4 or url in seen:
            continue
        seen.add(url)
        items.append({"title": title, "url": url})
    return items


def _meta_content(soup: BeautifulSoup, name: str) -> str:
    tag = soup.find("meta", attrs={"name": name}) or soup.find(
        "meta", attrs={"property": name}
    )
    return normalize_space(str(tag.get("content", ""))) if tag else ""


def _article_id(url: str) -> str:
    match = _ID_RE.search(url)
    if match:
        return match.group(1).lower()
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:32]


def parse_article(
    html_text: str, url: str, fallback_title: str = "", crawled_at: str | None = None
) -> dict[str, Any]:
    """Parse one article page.

    The page may be a normal news article or a photo report. The primary body
    is ``#detail``; paragraphs are preferred so navigation boilerplate is not
    mistaken for article content.
    """

    soup = BeautifulSoup(html_text, "lxml")
    url = normalize_article_url(url)
    title = ""
    for heading in soup.find_all("h1"):
        candidate = normalize_space(heading.get_text(" ", strip=True))
        if candidate:
            title = candidate
            break
    if not title:
        og_title = soup.find("meta", attrs={"property": "og:title"})
        title = normalize_space(str(og_title.get("content", ""))) if og_title else ""
    title = title or normalize_space(fallback_title)

    published_date = _meta_content(soup, "publishdate")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published_date):
        match = re.search(r"/tech/(\d{4})(\d{2})(\d{2})/", url)
        published_date = "-".join(match.groups()) if match else ""

    source = _meta_content(soup, "source") or config.SOURCE_NAME
    author = _meta_content(soup, "author") or source
    detail = (
        soup.select_one("#detail")
        or soup.select_one("#p-detail")
        or soup.select_one(".main-aticle")
        or soup.select_one("article")
    )

    paragraphs: list[str] = []
    images: list[str] = []
    if detail is not None:
        for paragraph in detail.find_all("p"):
            text = normalize_space(paragraph.get_text(" ", strip=True))
            if text:
                paragraphs.append(text)
        seen_images: set[str] = set()
        for image in detail.find_all("img"):
            raw_src = (
                image.get("src")
                or image.get("data-src")
                or image.get("data-original")
                or ""
            )
            if not raw_src or raw_src.startswith("data:"):
                continue
            image_url = urljoin(url, raw_src)
            if image_url not in seen_images:
                seen_images.add(image_url)
                images.append(image_url)
        # Photo reports often place captions in <div> nodes rather than <p>.
        # When paragraph text is very short, use the full detail text and
        # remove the site's correction/editor footer lines.
        if sum(len(item) for item in paragraphs) < 200:
            fallback_text = detail.get_text("\n", strip=True)
            paragraphs = [
                normalize_space(line)
                for line in fallback_text.splitlines()
                if line.strip()
                and not re.match(r"^【(?:纠错|责任编辑)", line.strip())
            ]
    body = "\n".join(paragraphs).strip()
    crawled_at = crawled_at or datetime.now(config.TZ).isoformat(timespec="seconds")
    return {
        "id": _article_id(url),
        "title": title,
        "url": url,
        "source": source,
        "channel": config.CHANNEL,
        "published_date": published_date,
        "author": author,
        "crawl_time": crawled_at,
        "body": body,
        "images": "|".join(images),
        "cover_image": images[0] if images else "",
    }


class NewsCrawler:
    """Stateful, rate-limited HTTP client with small retry budget."""

    def __init__(
        self,
        min_delay: float = config.DEFAULT_MIN_DELAY,
        max_delay: float = config.DEFAULT_MAX_DELAY,
        timeout: tuple[int, int] = config.REQUEST_TIMEOUT,
        max_retries: int = config.MAX_RETRIES,
        user_agent: str = config.USER_AGENT,
    ) -> None:
        self.min_delay = max(0.0, min_delay)
        self.max_delay = max(self.min_delay, max_delay)
        self.timeout = timeout
        self.max_retries = max(1, max_retries)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6",
                "Connection": "keep-alive",
            }
        )
        self.rng = random.Random(20261224)
        self.last_request_at: float | None = None

    def _polite_wait(self) -> None:
        delay = self.rng.uniform(self.min_delay, self.max_delay)
        if self.last_request_at is not None:
            elapsed = time.monotonic() - self.last_request_at
            if elapsed < delay:
                time.sleep(delay - elapsed)

    def get(self, url: str) -> requests.Response:
        """GET a URL with bounded retries and polite spacing."""

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            self._polite_wait()
            try:
                response = self.session.get(url, timeout=self.timeout)
                self.last_request_at = time.monotonic()
                if response.status_code == 429 or 500 <= response.status_code < 600:
                    raise requests.HTTPError(
                        f"temporary HTTP {response.status_code}", response=response
                    )
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last_error = exc
                self.last_request_at = time.monotonic()
                if attempt == self.max_retries:
                    break
                backoff = min(8.0, 1.5 * (2 ** (attempt - 1)))
                LOGGER.warning(
                    "GET failed (%s/%s) %s: %s; retrying in %.1fs",
                    attempt,
                    self.max_retries,
                    url,
                    exc,
                    backoff,
                )
                time.sleep(backoff)
        raise RuntimeError(f"Unable to fetch {url}: {last_error}") from last_error


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def crawl_news(
    limit: int | None = None,
    min_delay: float = config.DEFAULT_MIN_DELAY,
    max_delay: float = config.DEFAULT_MAX_DELAY,
    save_html: bool = True,
) -> dict[str, Any]:
    """Run the full crawl and persist raw data plus a provenance log."""

    started = time.monotonic()
    config.ensure_directories()
    crawler = NewsCrawler(min_delay=min_delay, max_delay=max_delay)

    robots_url = "https://www.news.cn/robots.txt"
    robots_text = ""
    robots_status: int | None = None
    try:
        robots_response = crawler.get(robots_url)
        robots_status = robots_response.status_code
        robots_text = robots_response.content.decode("utf-8-sig", errors="replace")
    except Exception as exc:  # pragma: no cover - depends on live network
        LOGGER.warning("Could not read robots.txt: %s", exc)
    robots_allows_root = bool(re.search(r"(?im)^\s*allow:\s*/\s*$", robots_text))

    listing_response = crawler.get(config.LIST_URL)
    listing_html, listing_encoding, listing_confidence = decode_html(
        listing_response.content, listing_response.encoding
    )
    if save_html:
        (config.RAW_HTML_DIR / "listing.html").write_bytes(listing_response.content)
    candidates = parse_listing(listing_html, config.LIST_URL)
    if limit is not None:
        candidates = candidates[: max(0, limit)]
    if not candidates:
        raise RuntimeError("No article links were found; the source layout may have changed.")

    LOGGER.info(
        "Listing parsed: %s candidates, encoding=%s (%.2f)",
        len(candidates),
        listing_encoding,
        listing_confidence,
    )
    records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    encoding_counts: dict[str, int] = {}
    for index, item in enumerate(candidates, start=1):
        try:
            response = crawler.get(item["url"])
            html_text, encoding, confidence = decode_html(
                response.content, response.encoding
            )
            encoding_counts[encoding] = encoding_counts.get(encoding, 0) + 1
            record = parse_article(
                html_text, item["url"], fallback_title=item["title"]
            )
            if not record["title"] or not record["body"]:
                raise ValueError("empty title or body after parsing")
            if save_html:
                (config.RAW_HTML_DIR / f"{record['id']}.html").write_bytes(
                    response.content
                )
            records.append(record)
            LOGGER.info(
                "[%02d/%02d] %s | %s chars | %s",
                index,
                len(candidates),
                encoding,
                len(record["body"]),
                record["title"][:48],
            )
        except Exception as exc:
            LOGGER.error("[%02d/%02d] FAILED %s: %s", index, len(candidates), item["url"], exc)
            failures.append({"url": item["url"], "title": item["title"], "error": str(exc)})

    if not records:
        raise RuntimeError("Every article request failed; no raw dataset was written.")

    with config.RAW_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=config.REQUIRED_RAW_FIELDS, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(records)
    _write_json(config.RAW_JSON, records)

    finished_at = datetime.now(config.TZ)
    summary: dict[str, Any] = {
        "project": "科闻洞察 · 科技新闻热点观察平台",
        "source_name": config.SOURCE_NAME,
        "list_url": config.LIST_URL,
        "robots_url": robots_url,
        "robots_http_status": robots_status,
        "robots_allows_root": robots_allows_root,
        "crawled_at": finished_at.isoformat(timespec="seconds"),
        "candidate_count": len(candidates),
        "success_count": len(records),
        "failure_count": len(failures),
        "failures": failures,
        "request_delay_seconds": [crawler.min_delay, crawler.max_delay],
        "request_timeout_seconds": list(crawler.timeout),
        "max_retries": crawler.max_retries,
        "listing_encoding": listing_encoding,
        "listing_chardet_confidence": round(listing_confidence, 3),
        "article_encodings": encoding_counts,
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "storage": {
            "csv": "data/raw/news_raw.csv",
            "json": "data/raw/news_raw.json",
            "binary_html_archive": "data/raw/html/*.html",
        },
        "notice": (
            "仅采集新华网科技频道公开可见的标题、正文与图片链接；"
            "不绕过登录、验证码或访问控制，数据版权归原媒体所有。"
        ),
    }
    _write_json(config.CRAWL_LOG, summary)
    return summary
