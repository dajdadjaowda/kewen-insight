"""Command-line entry point for crawling the public Xinhua tech channel."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from src.crawler import crawl_news


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="采集新华网科技频道公开新闻，写入 data/raw。"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="只采集列表中的前 N 篇（默认采集全部）。",
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=0.65,
        help="请求间最小等待秒数，默认 0.65。",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=1.05,
        help="请求间最大等待秒数，默认 1.05。",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        summary = crawl_news(
            limit=args.limit, min_delay=args.min_delay, max_delay=args.max_delay
        )
    except Exception as exc:
        logging.getLogger(__name__).error("Crawl aborted: %s", exc)
        return 1
    printable = {
        key: summary[key]
        for key in (
            "crawled_at",
            "candidate_count",
            "success_count",
            "failure_count",
            "elapsed_seconds",
            "article_encodings",
        )
    }
    print(json.dumps(printable, ensure_ascii=False, indent=2))
    return 0 if summary["success_count"] else 1


if __name__ == "__main__":
    sys.exit(main())
