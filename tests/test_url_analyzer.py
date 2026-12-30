"""Tests for the on-demand public article URL keyword extractor."""

import json

import pytest

from src import config
from src.url_analyzer import ArticleURLError, analyze_parsed_article, validate_article_url


def test_url_validation_accepts_only_public_xinhua_articles():
    path = "/tech/20261230/3b32e78d9d714fab80114fb75ccbc221/c.html"
    expected = "https://www.news.cn" + path
    assert validate_article_url("https://www.news.cn" + path) == expected
    assert validate_article_url("news.cn" + path) == expected
    assert validate_article_url("http://www.news.cn" + path + "?share=1#top") == expected
    for bad in (
        "",
        "https://example.com/article",
        "http://127.0.0.1/private",
        "https://www.news.cn.evil.example/article",
        "https://user:pass@www.news.cn/article",
        "https://www.news.cn/",
    ):
        with pytest.raises(ArticleURLError):
            validate_article_url(bad)


def test_url_keyword_extraction_reuses_cleaning_and_returns_ranked_terms():
    raw = json.loads(config.RAW_JSON.read_text(encoding="utf-8"))
    record = next(item for item in raw if item["id"] == "3b32e78d9d714fab80114fb75ccbc221")
    result = analyze_parsed_article(record, top_n=15)
    assert result["title"] == record["title"]
    assert result["category"] == "前沿科研"
    assert result["char_count"] == 797
    assert result["token_count"] == 213
    assert result["unique_vocabulary"] == 132
    assert len(result["keywords"]) == 15
    counts = [item["count"] for item in result["keywords"]]
    assert counts == sorted(counts, reverse=True)
    assert result["keywords"][0]["keyword"] in {"等离子体", "材料"}
    assert result["keywords"][0]["count"] == 9
    assert all(0 < item["share"] <= 100 for item in result["keywords"])


def test_url_keyword_extraction_rejects_empty_article_body():
    with pytest.raises(ArticleURLError):
        analyze_parsed_article({"title": "标题", "body": ""})
