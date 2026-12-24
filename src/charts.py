"""Reusable ECharts option builders and palette for the dashboard."""

from __future__ import annotations

from collections import Counter

import pandas as pd

CATEGORY_COLORS = {
    "人工智能": "#2563EB",
    "航空航天": "#0EA5E9",
    "通信与互联网": "#14B8A6",
    "机器人与智能制造": "#8B5CF6",
    "消费电子": "#F59E0B",
    "产业政策与经济": "#EF4444",
    "前沿科研": "#EC4899",
    "科技社会": "#64748B",
}

CATEGORY_EN = {
    "人工智能": "AI",
    "航空航天": "Aerospace",
    "通信与互联网": "Telecom & Internet",
    "机器人与智能制造": "Robotics & Manufacturing",
    "消费电子": "Consumer Electronics",
    "产业政策与经济": "Industry & Policy",
    "前沿科研": "Frontier Research",
    "科技社会": "Tech & Society",
}

CHART_TEXT = "#334155"
CHART_MUTED = "#64748B"
CHART_GRID = "#E2E8F0"

# Presentation-only filter: these words remain in the measurable frequency
# table, but are hidden from word-cloud art because they are discourse fillers
# or generic evaluation words rather than technology topics.
WORDCLOUD_EXCLUDE = {
    "智能",
    "第六代",
    "首次",
    "人才",
    "体系",
    "具备",
    "创作",
    "厂商",
    "只是",
    "增强",
    "处理",
    "多个",
    "大会",
    "工具",
    "当前",
    "更加",
    "目标",
    "质量",
    "一次",
    "不再",
    "不少",
    "不能",
    "传统",
    "保持",
    "全新",
    "分别",
    "分析",
    "实际",
    "容易",
    "广泛",
    "接受",
    "更好",
    "机制",
    "来说",
    "标识",
    "样品",
    "瓶颈",
    "甚至",
    "自然",
    "重大",
    "阶段",
    "一定",
    "一步",
    "不会",
    "大幅",
    "大战",
    "大规模",
    "实时",
    "展望",
}


def wordcloud_items(
    freq_items: list[tuple[str, int]], rank_limit: int = 70, limit: int = 100
) -> list[tuple[str, int]]:
    """Return a presentation-ready subset from the highest-frequency ranks.

    Restricting to the top-ranked candidates before excluding discourse fillers
    keeps the visual focused on substantively frequent technology terms; the
    quantitative frequency table itself is not modified.
    """

    return [
        (word, int(count))
        for word, count in freq_items[:rank_limit]
        if word not in WORDCLOUD_EXCLUDE
    ][:limit]


def monthly_counts(df: pd.DataFrame) -> pd.Series:
    """Return article counts by calendar month in chronological order."""

    periods = pd.to_datetime(df["published_date"]).dt.to_period("M")
    return periods.value_counts().sort_index()


def monthly_trend_options(df: pd.DataFrame) -> dict:
    """Bar + three-period moving-average line with an axis tooltip."""

    series = monthly_counts(df)
    months = [str(period) for period in series.index]
    counts = [int(value) for value in series.values]
    moving = [
        round(float(sum(counts[max(0, index - 2) : index + 1]) / len(counts[max(0, index - 2) : index + 1])), 2)
        for index in range(len(counts))
    ]
    return {
        "backgroundColor": "transparent",
        "color": ["#2563EB", "#F97316"],
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "backgroundColor": "rgba(15,23,42,0.92)",
            "borderWidth": 0,
            "textStyle": {"color": "#F8FAFC"},
            "formatter": "{b0}<br/>{a0}：{c0} 篇<br/>{a1}：{c1} 篇",
        },
        "legend": {
            "data": ["月度报道量", "3期移动平均"],
            "right": 8,
            "top": 0,
            "textStyle": {"color": CHART_MUTED},
        },
        "grid": {"left": 42, "right": 26, "top": 42, "bottom": 34, "containLabel": False},
        "xAxis": {
            "type": "category",
            "data": months,
            "axisTick": {"show": False},
            "axisLine": {"lineStyle": {"color": CHART_GRID}},
            "axisLabel": {"color": CHART_MUTED, "fontSize": 11},
        },
        "yAxis": {
            "type": "value",
            "minInterval": 1,
            "axisLabel": {"color": CHART_MUTED},
            "splitLine": {"lineStyle": {"color": CHART_GRID, "type": "dashed"}},
        },
        "series": [
            {
                "name": "月度报道量",
                "type": "bar",
                "barMaxWidth": 34,
                "data": counts,
                "itemStyle": {
                    "borderRadius": [8, 8, 2, 2],
                    "color": {
                        "type": "linear",
                        "x": 0,
                        "y": 0,
                        "x2": 0,
                        "y2": 1,
                        "colorStops": [
                            {"offset": 0, "color": "#38BDF8"},
                            {"offset": 1, "color": "#2563EB"},
                        ],
                    },
                },
                "emphasis": {"itemStyle": {"color": "#1D4ED8"}},
            },
            {
                "name": "3期移动平均",
                "type": "line",
                "smooth": True,
                "symbol": "circle",
                "symbolSize": 7,
                "lineStyle": {"width": 2.5, "color": "#F97316"},
                "itemStyle": {"color": "#F97316", "borderColor": "#FFFFFF", "borderWidth": 2},
                "data": moving,
            },
        ],
    }


def category_donut_options(df: pd.DataFrame) -> dict:
    """Topic-share donut with per-category colours and rich tooltip."""

    counts = df["category"].value_counts()
    data = [
        {
            "name": name,
            "value": int(count),
            "itemStyle": {"color": CATEGORY_COLORS.get(name, "#64748B")},
        }
        for name, count in counts.items()
    ]
    return {
        "backgroundColor": "transparent",
        "tooltip": {
            "trigger": "item",
            "backgroundColor": "rgba(15,23,42,0.92)",
            "borderWidth": 0,
            "textStyle": {"color": "#F8FAFC"},
            "formatter": "{b}<br/>报道量：{c} 篇<br/>占比：{d}%",
        },
        "legend": {
            "type": "scroll",
            "bottom": 0,
            "left": "center",
            "itemWidth": 10,
            "itemHeight": 10,
            "icon": "circle",
            "textStyle": {"color": CHART_MUTED, "fontSize": 11},
            "pageTextStyle": {"color": CHART_MUTED},
        },
        "series": [
            {
                "name": "主题分布",
                "type": "pie",
                "radius": ["46%", "72%"],
                "center": ["50%", "43%"],
                "avoidLabelOverlap": True,
                "padAngle": 2,
                "itemStyle": {"borderRadius": 6, "borderColor": "#FFFFFF", "borderWidth": 2},
                "label": {"show": False, "position": "center"},
                "labelLine": {"show": False},
                "emphasis": {
                    "scale": True,
                    "scaleSize": 6,
                    "label": {
                        "show": True,
                        "fontSize": 15,
                        "fontWeight": "bold",
                        "color": "#0F172A",
                        "formatter": "{b}\n{c} 篇",
                    },
                },
                "data": data,
            }
        ],
    }


def keyword_bar_options(freq_items: list[tuple[str, int]], top_n: int = 15) -> dict:
    """Horizontal ranking of filtered token frequencies."""

    items = list(freq_items[:top_n])
    ordered = list(reversed(items))
    palette = ["#2563EB", "#0EA5E9", "#14B8A6", "#8B5CF6", "#F59E0B", "#EC4899"]
    data = [
        {
            "value": int(count),
            "itemStyle": {"color": palette[(len(ordered) - 1 - index) % len(palette)]},
        }
        for index, (_, count) in enumerate(ordered)
    ]
    return {
        "backgroundColor": "transparent",
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "backgroundColor": "rgba(15,23,42,0.92)",
            "borderWidth": 0,
            "textStyle": {"color": "#F8FAFC"},
            "formatter": "{b}<br/>出现次数：{c} 次",
        },
        "grid": {"left": 112, "right": 48, "top": 10, "bottom": 18},
        "xAxis": {
            "type": "value",
            "minInterval": 1,
            "axisLabel": {"color": CHART_MUTED},
            "splitLine": {"lineStyle": {"color": CHART_GRID, "type": "dashed"}},
        },
        "yAxis": {
            "type": "category",
            "data": [word for word, _ in ordered],
            "axisTick": {"show": False},
            "axisLine": {"show": False},
            "axisLabel": {"color": CHART_TEXT, "fontSize": 12, "fontWeight": "bold"},
        },
        "series": [
            {
                "name": "词频",
                "type": "bar",
                "barMaxWidth": 18,
                "data": data,
                "itemStyle": {"borderRadius": [0, 6, 6, 0]},
                "label": {
                    "show": True,
                    "position": "right",
                    "color": CHART_MUTED,
                    "fontSize": 11,
                },
                "emphasis": {"itemStyle": {"opacity": 0.82}},
            }
        ],
    }


def filtered_token_statistics(
    df: pd.DataFrame,
) -> tuple[list[tuple[str, int]], dict[str, int]]:
    """Aggregate token counts and document frequency for the active filter."""

    counter: Counter[str] = Counter()
    document_frequency: Counter[str] = Counter()
    for raw_tokens in df["keywords"].fillna(""):
        per_article = raw_tokens.split()
        counter.update(per_article)
        document_frequency.update(set(per_article))
    return counter.most_common(), dict(document_frequency)
