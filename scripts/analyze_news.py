"""Command-line entry point for cleaning and analysing the crawled corpus."""

from __future__ import annotations

import json
import logging
import sys

from src.analyzer import analyze_news


def main() -> int:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
    )
    try:
        summary = analyze_news()
    except Exception as exc:
        logging.getLogger(__name__).error("Analysis failed: %s", exc)
        return 1
    printable = {
        key: summary[key]
        for key in (
            "article_count",
            "word_token_count",
            "unique_vocabulary",
            "total_chars",
            "avg_data_density",
            "date_min",
            "date_max",
            "category_counts",
        )
    }
    print(json.dumps(printable, ensure_ascii=False, indent=2))
    print("TOP WORDS:")
    for item in summary["top_words"][:20]:
        print(f"  {item['word']}: {item['count']} ({item['article_count']} 篇)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
