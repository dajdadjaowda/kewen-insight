import json
from pathlib import Path

import pandas as pd

from src import config


def test_raw_snapshot_is_complete_and_has_provenance():
    raw = pd.read_csv(config.RAW_CSV, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    assert len(raw) == 34
    assert raw["id"].is_unique
    assert raw["url"].str.startswith("https://www.news.cn/tech/").all()
    assert (raw["title"].str.len() > 4).all()
    assert (raw["body"].str.len() > 20).all()
    assert set(raw["published_date"].str.match(r"^\d{4}-\d{2}-\d{2}$")) == {True}
    log = json.loads(config.CRAWL_LOG.read_text(encoding="utf-8"))
    assert log["success_count"] == 34 and log["failure_count"] == 0
    assert log["robots_allows_root"] is True
    html_files = list(config.RAW_HTML_DIR.glob("*.html"))
    assert len(html_files) == 35  # listing + 34 binary article snapshots


def test_processed_dataset_columns_ranges_and_cleaning():
    clean = pd.read_csv(config.CLEAN_CSV, encoding="utf-8-sig")
    assert len(clean) == 34
    required = {
        "title",
        "category",
        "summary",
        "body",
        "char_count",
        "paragraph_count",
        "sentence_count",
        "number_count",
        "data_density",
        "avg_sentence_length",
        "avg_paragraph_length",
        "keywords",
        "top_keywords",
    }
    assert required.issubset(clean.columns)
    assert clean["id"].is_unique
    assert (clean["char_count"] > 0).all()
    assert (clean["data_density"] >= 0).all()
    assert not clean["body"].str.contains("pagebreak", case=False).any()
    assert not clean["body"].str.contains("责任编辑").any()
    assert clean["category"].nunique() == 8
    assert clean.loc[clean["char_count"].idxmax(), "char_count"] == 3774
    assert clean["char_count"].sum() == 40631


def test_word_frequency_and_summary_are_consistent():
    frequency = pd.read_csv(config.WORD_FREQ_CSV, encoding="utf-8-sig")
    summary = json.loads(config.SUMMARY_JSON.read_text(encoding="utf-8"))
    assert list(frequency.columns) == ["word", "count", "article_count"]
    assert frequency["count"].is_monotonic_decreasing
    assert int(frequency.iloc[0]["count"]) == 145 and frequency.iloc[0]["word"] == "AI"
    assert int(frequency.iloc[0]["article_count"]) == 17
    assert summary["article_count"] == 34
    assert summary["top_words"][0]["word"] == frequency.iloc[0]["word"]
    assert summary["top_words"][0]["count"] == int(frequency.iloc[0]["count"])
    assert summary["total_chars"] == 40631
    assert summary["category_counts"]["人工智能"] == 10
    assert summary["pearson_correlations"]["char_count"]["sentence_count"] > 0.95
    assert summary["pearson_correlations"]["char_count"]["data_density"] < 0


def test_runtime_vendor_assets_exist_and_are_self_hosted():
    """The code repository must be runnable without local report deliverables."""
    vendor = config.ASSETS_DIR / "vendor"
    echarts = vendor / "echarts.min.js"
    wordcloud_plugin = vendor / "echarts-wordcloud.min.js"
    assert echarts.exists() and echarts.stat().st_size > 1_000_000
    assert wordcloud_plugin.exists() and wordcloud_plugin.stat().st_size > 10_000
    assert "echarts" in echarts.read_text(encoding="utf-8", errors="ignore").lower()
    # reports/, assets/images/, logs/ and .venv/ are local-only and must not be required.
    assert "reports/" in (config.ROOT / ".gitignore").read_text(encoding="utf-8")
