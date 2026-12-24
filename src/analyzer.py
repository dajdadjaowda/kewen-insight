"""Cleaning, tokenisation, word-frequency and exploratory indicators."""

from __future__ import annotations

import json
import logging
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import jieba
import pandas as pd
from bs4 import BeautifulSoup

from src import config

LOGGER = logging.getLogger(__name__)

# Course concepts: HTML-tag filtering / punctuation removal / stopword filtering.
_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_CHINESE_TOKEN_RE = re.compile(r"^[\u4e00-\u9fff]{2,}$")
_LATIN_TOKEN_RE = re.compile(r"^[A-Za-z][A-Za-z0-9.+#-]*$")
_KEEP_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9+#.\-]+")
_SPACE_RE = re.compile(r"\s+")
_FOOTER_RE = re.compile(r"^【(?:纠错|责任编辑)")
_CREDIT_RE = re.compile(
    r"^(?:新华社(?:记者|发|摄影).*(?:摄|供图|摄影报道)|记者[:：]|视频[:：]|摄影[:：])"
)
_TRAILING_CREDIT_RE = re.compile(
    r"\s*新华社(?:记者|发|摄影)[^。！？\n]{0,60}(?:摄|供图|摄影报道)\s*$"
)

# Words kept together by jieba so that domain phrases are not fragmented.
CUSTOM_TERMS = [
    "人工智能",
    "生成式人工智能",
    "具身智能",
    "人形机器人",
    "大模型",
    "智能体",
    "卫星互联网",
    "商业航天",
    "低空经济",
    "未来产业",
    "量子科技",
    "算力",
    "词元",
    "智能经济",
    "现代制造业",
    "人工智能+",
    "AI短剧",
    "中试平台",
    "增材制造",
    "金属3D打印",
    "可重复使用火箭",
    "神舟二十三号",
    "嫦娥五号",
    "嫦娥六号",
    "天问二号",
    "高能同步辐射光源",
    "同步辐射",
    "脑机接口",
    "脑机接口技术",
    "深度学习",
    "充电宝",
    "灵巧手",
    "可重复使用运载火箭",
    "重复使用火箭",
    "新一代通信网",
    "通感一体",
    "6G",
    "5G-A",
    "IPv6",
    "OpenAI",
    "GPT-Ada",
    "WorkBuddy",
    "OPC",
    "iQOO16",
    "iQOO",
]

# Canonical display form for Latin tokens after case-folding.
DISPLAY_TERMS = {
    "ai": "AI",
    "ai短剧": "AI短剧",
    "5g": "5G",
    "6g": "6G",
    "5g-a": "5G-A",
    "ipv6": "IPv6",
    "ip": "IP",
    "openai": "OpenAI",
    "gpt-ada": "GPT-Ada",
    "gpt": "GPT",
    "heps": "HEPS",
    "workbuddy": "WorkBuddy",
    "opc": "OPC",
    "token": "Token",
    "iqoo16": "iQOO16",
    "iqoo": "iQOO",
    "pro+": "Pro+",
    "pro": "Pro",
    "ultra": "Ultra",
}

# Ordered rules; ties go to the category listed first. A transparent keyword
# baseline suits a small course dataset and is easy to explain in the report.
CATEGORY_RULES: list[tuple[str, list[str]]] = [
    (
        "人工智能",
        [
            "人工智能",
            "生成式",
            "大模型",
            "openai",
            "gpt",
            "ai",
            "智能体",
            "词元",
            "算力",
            "算法",
        ],
    ),
    (
        "航空航天",
        [
            "航天",
            "航空",
            "卫星",
            "火箭",
            "神舟",
            "月球",
            "月壤",
            "太空",
            "航展",
            "深空",
            "天问",
            "嫦娥",
        ],
    ),
    (
        "通信与互联网",
        ["6G", "5G", "互联网", "网民", "IPv6", "域名", "通信", "宽带", "基站", "网络"],
    ),
    (
        "机器人与智能制造",
        [
            "机器人",
            "具身智能",
            "人形",
            "智能制造",
            "3D打印",
            "增材制造",
            "掘进机",
            "中试平台",
            "自动化",
            "产线",
        ],
    ),
    (
        "消费电子",
        [
            "手机",
            "平板",
            "电竞",
            "游戏",
            "充电宝",
            "耳机",
            "旗舰",
            "影像",
            "好物",
            "红魔",
            "iQOO",
            "荣耀",
            "一加",
        ],
    ),
    (
        "产业政策与经济",
        [
            "工业和信息化部",
            "工信部",
            "政策",
            "新国标",
            "标准",
            "产业",
            "经济",
            "市场",
            "补贴",
            "监管",
            "快递",
            "物流",
            "业务量",
        ],
    ),
    (
        "前沿科研",
        ["光源", "同步辐射", "高能", "基础研究", "科研", "科学", "实验室", "大科学装置"],
    ),
]
DEFAULT_CATEGORY = "科技社会"
CATEGORY_ORDER = [name for name, _ in CATEGORY_RULES] + [DEFAULT_CATEGORY]


def _load_stopwords(path: Path = config.STOPWORDS_PATH) -> set[str]:
    if not path.exists():
        return set()
    return {
        line.strip().casefold()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }


def strip_html_and_urls(text: str) -> str:
    """Remove any residual markup/URLs even though BeautifulSoup already ran."""

    if not text:
        return ""
    plain = _URL_RE.sub(" ", text)
    if "<" in plain and ">" in plain:
        plain = BeautifulSoup(plain, "lxml").get_text("\n")
    return plain


def remove_punctuation(text: str) -> str:
    """Keep Chinese characters, Latin letters, digits and a few tech symbols."""

    return _KEEP_RE.sub(" ", text)


def prepare_body(body: str) -> tuple[str, list[str]]:
    """Normalise paragraphs, drop duplicated headline paragraphs and footers."""

    plain = strip_html_and_urls(body or "")
    # Gallery templates sometimes join the pagination marker to a caption.
    plain = re.sub(r"pagebreak", "\n", plain, flags=re.IGNORECASE)
    raw_lines = plain.splitlines()
    paragraphs: list[str] = []
    seen_lines: set[str] = set()
    for raw_line in raw_lines:
        line = _SPACE_RE.sub(" ", raw_line).strip()
        line = _TRAILING_CREDIT_RE.sub("", line).strip()
        if (
            not line
            or _FOOTER_RE.match(line)
            or _CREDIT_RE.match(line)
            or line.casefold() == "pagebreak"
        ):
            continue
        if line.startswith("原标题：") or line.startswith("原标题:"):
            continue
        # Photo galleries repeat the same editorial paragraph under each slide;
        # keep one copy so template text does not inflate token frequencies.
        if line in seen_lines:
            continue
        seen_lines.add(line)
        paragraphs.append(line)
    return "\n".join(paragraphs), paragraphs


_JIEBA_READY = False


def initialise_jieba() -> None:
    global _JIEBA_READY
    if _JIEBA_READY:
        return
    jieba.setLogLevel(logging.WARNING)
    for term in CUSTOM_TERMS:
        jieba.add_word(term, freq=200_000)
        if term.isascii():
            jieba.add_word(term.lower(), freq=200_000)
    _JIEBA_READY = True


def tokenize(text: str, stopwords: set[str] | None = None) -> list[str]:
    """Segment cleaned text and apply length, punctuation and stopword filters."""

    initialise_jieba()
    stopwords = stopwords if stopwords is not None else _load_stopwords()
    cleaned = remove_punctuation(strip_html_and_urls(text))
    tokens: list[str] = []
    for raw in jieba.lcut(cleaned, cut_all=False):
        token = raw.strip()
        if not token:
            continue
        key = token.casefold()
        if key in stopwords:
            continue
        if _CHINESE_TOKEN_RE.fullmatch(token) or _LATIN_TOKEN_RE.fullmatch(token):
            tokens.append(DISPLAY_TERMS.get(key, token))
    return tokens


def _contains_keyword(text: str, keyword: str) -> bool:
    folded_text = text.casefold()
    folded_word = keyword.casefold()
    if folded_word.isascii():
        pattern = rf"(?<![a-z0-9]){re.escape(folded_word)}(?![a-z0-9])"
        return re.search(pattern, folded_text) is not None
    return folded_word in folded_text


def classify_category(title: str, summary: str = "") -> str:
    """Assign one primary topic by weighted keyword matching on title/lead."""

    # Title hits count more than lead hits, so a headline mention normally wins.
    scores: list[tuple[float, int, str]] = []
    for index, (category, keywords) in enumerate(CATEGORY_RULES):
        score = 0.0
        for keyword in keywords:
            if _contains_keyword(title, keyword):
                score += 3.0
            if _contains_keyword(summary, keyword):
                score += 1.0
        scores.append((score, -index, category))
    best = max(scores)
    return best[2] if best[0] > 0 else DEFAULT_CATEGORY


def make_summary(paragraphs: list[str], limit: int = 120) -> str:
    text = _SPACE_RE.sub(" ", " ".join(paragraphs)).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip("，。；、：: ") + "…"


def measure_text(body: str, paragraphs: list[str]) -> dict[str, Any]:
    """Compute transparent descriptive indicators used in the dashboard."""

    compact = re.sub(r"\s+", "", body)
    char_count = len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", compact))
    sentence_parts = [
        part.strip()
        for part in re.split(r"[。！？!?]+", body)
        if len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", part)) >= 2
    ]
    sentence_count = max(1, len(sentence_parts))
    paragraph_count = max(1, len(paragraphs))
    number_count = len(re.findall(r"\d+(?:\.\d+)?%?", body))
    avg_sentence_length = round(char_count / sentence_count, 1)
    avg_paragraph_length = round(char_count / paragraph_count, 1)
    data_density = round(number_count / max(char_count, 1) * 100, 2)
    return {
        "char_count": char_count,
        "paragraph_count": paragraph_count,
        "sentence_count": sentence_count,
        "number_count": number_count,
        "data_density": data_density,
        "avg_sentence_length": avg_sentence_length,
        "avg_paragraph_length": avg_paragraph_length,
    }


def analyze_news() -> dict[str, Any]:
    """Transform raw records into cleaned article data and aggregate tables."""

    config.ensure_directories()
    if not config.RAW_CSV.exists():
        raise FileNotFoundError("Raw data is missing. Run `python -m scripts.crawl_news` first.")
    raw = pd.read_csv(config.RAW_CSV, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    if raw.empty:
        raise ValueError("Raw data is empty.")

    stopwords = _load_stopwords()
    records: list[dict[str, Any]] = []
    token_counter: Counter[str] = Counter()
    document_frequency: Counter[str] = Counter()
    for _, row in raw.iterrows():
        body, paragraphs = prepare_body(row["body"])
        title = _SPACE_RE.sub(" ", row["title"]).strip()
        summary = make_summary(paragraphs)
        tokens = tokenize(body, stopwords)
        per_article = Counter(tokens)
        token_counter.update(tokens)
        document_frequency.update(per_article.keys())
        top_keywords = [
            word
            for word, _ in sorted(per_article.items(), key=lambda pair: (-pair[1], pair[0]))[:6]
        ]
        metrics = measure_text(body, paragraphs)
        category = classify_category(title, summary)
        if metrics["char_count"] < 250:
            content_type = "简讯/图片视频"
        else:
            content_type = "图文报道"
        records.append(
            {
                "id": row["id"],
                "title": title,
                "url": row["url"],
                "source": row.get("source", config.SOURCE_NAME),
                "channel": row.get("channel", config.CHANNEL),
                "published_date": row["published_date"],
                "category": category,
                "content_type": content_type,
                "summary": summary,
                "body": body,
                "title_length": len(title),
                **metrics,
                "keywords": " ".join(tokens),
                "top_keywords": " / ".join(top_keywords),
                "cover_image": row.get("cover_image", ""),
                "crawl_time": row["crawl_time"],
            }
        )

    clean = pd.DataFrame.from_records(records)
    clean["published_date"] = pd.to_datetime(clean["published_date"], errors="coerce")
    clean = clean.sort_values(["published_date", "id"], ascending=[False, True]).reset_index(drop=True)
    clean["published_date"] = clean["published_date"].dt.strftime("%Y-%m-%d")
    fields = [
        "id",
        "title",
        "url",
        "source",
        "channel",
        "published_date",
        "category",
        "content_type",
        "summary",
        "body",
        "title_length",
        "char_count",
        "paragraph_count",
        "sentence_count",
        "number_count",
        "data_density",
        "avg_sentence_length",
        "avg_paragraph_length",
        "keywords",
        "top_keywords",
        "cover_image",
        "crawl_time",
    ]
    clean = clean[fields]
    clean.to_csv(config.CLEAN_CSV, index=False, encoding="utf-8-sig")

    frequency = pd.DataFrame(
        [
            {"word": word, "count": count, "article_count": document_frequency[word]}
            for word, count in token_counter.items()
        ],
        columns=["word", "count", "article_count"],
    ).sort_values(["count", "word"], ascending=[False, True])
    frequency.to_csv(config.WORD_FREQ_CSV, index=False, encoding="utf-8-sig")

    category_summary = (
        clean.groupby("category", as_index=False)
        .agg(
            article_count=("id", "count"),
            avg_chars=("char_count", "mean"),
            avg_data_density=("data_density", "mean"),
            total_chars=("char_count", "sum"),
        )
        .sort_values(["article_count", "category"], ascending=[False, True])
    )
    category_summary["share_pct"] = (
        category_summary["article_count"] / len(clean) * 100
    ).round(1)
    category_summary["avg_chars"] = category_summary["avg_chars"].round(1)
    category_summary["avg_data_density"] = category_summary["avg_data_density"].round(2)
    category_summary.to_csv(config.CATEGORY_CSV, index=False, encoding="utf-8-sig")

    clean_dates = pd.to_datetime(clean["published_date"])
    daily = (
        clean.assign(_date=clean_dates)
        .groupby("_date", as_index=False)
        .agg(article_count=("id", "count"), avg_chars=("char_count", "mean"))
        .rename(columns={"_date": "date"})
    )
    daily["date"] = daily["date"].dt.strftime("%Y-%m-%d")
    daily["avg_chars"] = daily["avg_chars"].round(1)
    daily.to_csv(config.DAILY_CSV, index=False, encoding="utf-8-sig")

    numeric_columns = [
        "title_length",
        "char_count",
        "paragraph_count",
        "sentence_count",
        "number_count",
        "data_density",
        "avg_sentence_length",
        "avg_paragraph_length",
    ]
    correlation = clean[numeric_columns].corr().round(3)
    type_counts = clean["content_type"].value_counts().to_dict()
    summary_payload: dict[str, Any] = {
        "generated_at": datetime.now(config.TZ).isoformat(timespec="seconds"),
        "article_count": int(len(clean)),
        "word_token_count": int(sum(token_counter.values())),
        "unique_vocabulary": int(len(token_counter)),
        "total_chars": int(clean["char_count"].sum()),
        "avg_chars": round(float(clean["char_count"].mean()), 1),
        "median_chars": round(float(clean["char_count"].median()), 1),
        "avg_data_density": round(float(clean["data_density"].mean()), 2),
        "date_min": str(clean["published_date"].min()),
        "date_max": str(clean["published_date"].max()),
        "category_counts": category_summary.set_index("category")["article_count"].astype(int).to_dict(),
        "content_type_counts": {str(k): int(v) for k, v in type_counts.items()},
        "top_words": [
            {
                "word": row.word,
                "count": int(row.count),
                "article_count": int(row.article_count),
            }
            for row in frequency.head(30).itertuples()
        ],
        "pearson_correlations": {
            col: {idx: float(value) for idx, value in correlation[col].items()}
            for col in correlation.columns
        },
        "category_order": CATEGORY_ORDER,
        "source": config.SOURCE_NAME,
        "source_url": config.LIST_URL,
        "notes": [
            "字符数为去除空白与标点后的中英文、数字有效字符数。",
            "数据密度=数字/百分比表达次数 ÷ 有效字符数 × 100%。",
            "分类为依据标题与导语关键词的透明规则，不代表原媒体栏目标签。",
        ],
    }
    config.SUMMARY_JSON.write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOGGER.info(
        "Analysis done: %s articles, %s tokens, vocabulary=%s",
        len(clean),
        sum(token_counter.values()),
        len(token_counter),
    )
    return summary_payload
