"""On-demand keyword analysis for one public Xinhua article URL.

This module does not write to the 35-article snapshot. It fetches one public
article in memory, reuses the same parser/cleaner/tokenizer as the dataset,
and returns descriptive metrics and top keyword counts for display in the app.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any
from urllib.parse import urlsplit

from . import config
from .analyzer import (
    _load_stopwords,
    classify_category,
    make_summary,
    measure_text,
    prepare_body,
    tokenize,
)
from .charts import wordcloud_items
from .crawler import NewsCrawler, decode_html, normalize_article_url, parse_article


class ArticleURLError(ValueError):
    """A user-facing error for an invalid or unreadable article URL."""


def validate_article_url(raw_url: str) -> str:
    """Validate and normalise a public Xinhua URL before any network request.

    The allow-list prevents the cloud app from being used as a proxy for
    intranet/private hosts. Only public news.cn pages are accepted.
    """

    value = (raw_url or "").strip()
    if not value:
        raise ArticleURLError("请粘贴一篇新华网公开文章的网址。")
    if len(value) > 2000 or any(ch.isspace() for ch in value):
        raise ArticleURLError("网址格式不正确，请粘贴完整的单条文章链接。")
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", value):
        value = "https://" + value
    parsed = urlsplit(value)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password:
        raise ArticleURLError("仅支持 http/https 的新华网公开文章链接。")
    if host not in {"news.cn", "www.news.cn"} and not host.endswith(".news.cn"):
        raise ArticleURLError("目前支持新华网公开文章网址（域名 news.cn / www.news.cn）。")
    if not parsed.path or parsed.path == "/":
        raise ArticleURLError("请在网址中包含具体文章的路径。")
    return normalize_article_url(value)


def analyze_parsed_article(record: dict[str, Any], top_n: int = 20) -> dict[str, Any]:
    """Extract top keywords from an already parsed article record (pure function)."""

    if not record.get("title") or not record.get("body"):
        raise ArticleURLError("该页面没有解析出可用标题或正文，请换一篇新华网文章。")
    cleaned_body, paragraphs = prepare_body(str(record["body"]))
    tokens = tokenize(cleaned_body, _load_stopwords())
    if not tokens:
        raise ArticleURLError("该文章正文较短或缺少可分词内容，无法提取关键词。")
    counts = Counter(tokens)
    # Use the same display-filler filter as the dashboard word cloud, but keep
    # the extractive categories independent from the 35-article aggregate.
    keyword_pairs = wordcloud_items(counts.most_common(120), rank_limit=120, limit=max(1, top_n))
    total = len(tokens)
    keywords = [
        {"keyword": word, "count": int(count), "share": round(count / total * 100, 1)}
        for word, count in keyword_pairs
    ]
    summary = make_summary(paragraphs)
    metrics = measure_text(cleaned_body, paragraphs)
    return {
        "title": str(record["title"]),
        "url": str(record.get("url", "")),
        "published_date": str(record.get("published_date", "")),
        "author": str(record.get("author", "")),
        "summary": summary,
        "category": classify_category(str(record["title"]), summary),
        "keywords": keywords,
        "token_count": total,
        "unique_vocabulary": len(counts),
        **metrics,
    }


def analyze_article_url(raw_url: str, top_n: int = 20, timeout_seconds: int = 45) -> dict[str, Any]:
    """Fetch one public Xinhua article and extract its top keywords.

    The call is read-only and never persists fetched pages or changes the
    committed dataset. Raises ArticleURLError with a friendly Chinese message.
    """

    url = validate_article_url(raw_url)
    crawler = NewsCrawler(timeout=(8, timeout_seconds))
    try:
        response = crawler.get(url)
    except Exception as exc:
        raise ArticleURLError("暂时无法读取这篇报道，请检查网络或稍后重试。") from exc
    html_text, _encoding, _confidence = decode_html(response.content, response.headers.get("content-type"))
    record = parse_article(html_text, url, fallback_title="")
    result = analyze_parsed_article(record, top_n=top_n)
    # Attach the canonical URL actually fetched (normalised by validate_article_url).
    result["url"] = url
    return result
