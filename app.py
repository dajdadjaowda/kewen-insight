"""科闻洞察 · 科技新闻热点观察平台

Run locally:
    streamlit run app.py
"""

from __future__ import annotations

import base64
import io
import json
import re
from collections import Counter
from datetime import date
from html import escape

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st
import streamlit.components.v1 as components
from pyecharts import options as opts
from pyecharts.charts import WordCloud
from pyecharts.globals import ThemeType
from streamlit_echarts import st_echarts

from src import config
from src.charts import (
    CATEGORY_COLORS,
    CATEGORY_EN,
    category_donut_options,
    filtered_token_statistics,
    keyword_bar_options,
    monthly_counts,
    monthly_trend_options,
    wordcloud_items,
)
from src.url_analyzer import ArticleURLError, analyze_article_url

st.set_page_config(
    page_title="科闻洞察 · 科技新闻热点观察平台",
    layout="wide",
    # Desktop opens the filter panel; narrow/mobile screens start with it collapsed.
    initial_sidebar_state="auto",
)


CUSTOM_CSS = """
<style>
:root {
  --ink:#0F172A; --muted:#64748B; --line:#E2E8F0;
  --brand:#2563EB; --cyan:#0891B2; --surface:#FFFFFF;
}
.stApp {
  background:
    radial-gradient(1100px 420px at 8% -8%, rgba(37,99,235,.12), transparent 62%),
    radial-gradient(900px 380px at 98% 2%, rgba(6,182,212,.10), transparent 60%),
    #F5F8FE;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { opacity:.55; }
.block-container { max-width: 1480px; padding-top: 1.15rem; padding-bottom: 2.5rem; }
[data-testid="stSidebar"] {
  background: rgba(255,255,255,.93);
  border-right: 1px solid rgba(148,163,184,.22);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#475569; }
.side-brand {
  padding: 4px 0 14px 0; border-bottom:1px solid var(--line); margin-bottom:14px;
}
.side-brand .logo-row { display:flex; align-items:center; gap:11px; }
.side-brand .logo-mark {
  width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
  color:white; font-size:20px; font-weight:800;
  background:linear-gradient(135deg,#2563EB,#06B6D4);
  box-shadow:0 8px 20px rgba(37,99,235,.28);
}
.side-brand .logo-text { font-size:1.04rem; font-weight:800; color:#0F172A; letter-spacing:.02em; }
.side-brand .logo-sub { font-size:.72rem; color:#64748B; margin-top:2px; letter-spacing:.08em; }
.side-note {
  margin-top:16px; padding:13px 14px; border-radius:13px; background:#EFF6FF;
  border:1px solid #DBEAFE; font-size:.78rem; line-height:1.75; color:#475569;
}
.side-note b { color:#1D4ED8; }
.hero {
  position:relative; overflow:hidden; color:#F8FAFC; border-radius:26px;
  padding:34px 38px 30px 38px; margin:4px 0 16px 0;
  background:
    radial-gradient(circle at 88% 16%, rgba(34,211,238,.40), transparent 30%),
    radial-gradient(circle at 68% 110%, rgba(129,140,248,.38), transparent 38%),
    linear-gradient(120deg,#081A3A 0%,#0E2D6A 52%,#075E78 100%);
  box-shadow:0 22px 55px rgba(15,39,82,.24);
}
.hero:before {
  content:""; position:absolute; right:-70px; top:-100px; width:310px; height:310px;
  border-radius:50%; border:1px solid rgba(255,255,255,.15);
  box-shadow:0 0 0 34px rgba(255,255,255,.035), 0 0 0 72px rgba(255,255,255,.025);
}
.hero:after {
  content:""; position:absolute; right:9%; bottom:-88px; width:260px; height:260px;
  border-radius:50%; background:linear-gradient(135deg,rgba(56,189,248,.22),rgba(99,102,241,.05));
  border:1px solid rgba(255,255,255,.12);
}
.hero-content { position:relative; z-index:2; max-width:860px; }
.hero .eyebrow { font-size:.75rem; letter-spacing:.2em; font-weight:700; color:#7DD3FC; margin-bottom:12px; }
.hero h1 { font-size:3.35rem; line-height:1.06; margin:0; padding:0; color:#FFFFFF; font-weight:850; letter-spacing:-.035em; }
.hero h1 .accent { color:#38BDF8; }
.hero .tagline { font-size:1.16rem; font-weight:650; color:#E0F2FE; margin-top:11px; letter-spacing:.04em; }
.hero p { margin:12px 0 0 0; color:#C7D7EE; font-size:.94rem; line-height:1.8; max-width:720px; }
.hero .chips { display:flex; flex-wrap:wrap; gap:8px; margin-top:20px; }
.hero .chip {
  padding:5px 11px; border-radius:999px; font-size:.76rem; font-weight:600; color:#DBEAFE;
  background:rgba(255,255,255,.09); border:1px solid rgba(255,255,255,.16); backdrop-filter:blur(6px);
}
.hero-snapshot {
  position:absolute; z-index:3; right:34px; top:34px; text-align:right;
}
.hero-snapshot .snap-label { font-size:.69rem; letter-spacing:.16em; color:#7DD3FC; font-weight:700; }
.hero-snapshot .snap-date { color:#FFFFFF; font-size:1.25rem; font-weight:750; margin-top:5px; font-variant-numeric:tabular-nums; }
.hero-snapshot .snap-live { display:inline-flex; align-items:center; gap:6px; margin-top:7px; font-size:.72rem; color:#BAE6FD; }
.hero-snapshot .dot { width:7px; height:7px; border-radius:50%; background:#34D399; display:inline-block; box-shadow:0 0 0 4px rgba(52,211,153,.16); }
.kpi-card {
  position:relative; overflow:hidden; background:rgba(255,255,255,.92); border:1px solid rgba(226,232,240,.95);
  border-radius:18px; padding:18px 20px 17px 20px; min-height:128px;
  box-shadow:0 8px 26px rgba(30,64,175,.055);
}
.kpi-card:before { content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background:var(--accent,#2563EB); }
.kpi-card:after { content:""; position:absolute; right:-22px; top:-26px; width:82px; height:82px; border-radius:50%; background:var(--accent,#2563EB); opacity:.07; }
.kpi-label { color:#64748B; font-size:.79rem; font-weight:650; letter-spacing:.035em; }
.kpi-value { color:#0F172A; font-size:1.93rem; font-weight:830; letter-spacing:-.025em; line-height:1.35; margin-top:3px; font-variant-numeric:tabular-nums; }
.kpi-sub { color:#94A3B8; font-size:.74rem; margin-top:2px; }
.section-head { margin:26px 0 14px 0; }
.section-head .kicker { color:#2563EB; font-size:.70rem; font-weight:800; letter-spacing:.17em; text-transform:uppercase; }
.section-head .title { color:#0F172A; font-size:1.54rem; font-weight:820; letter-spacing:-.02em; margin-top:4px; }
.section-head .desc { color:#64748B; font-size:.88rem; margin-top:4px; line-height:1.75; }
.card-head { display:flex; align-items:baseline; justify-content:space-between; gap:12px; margin:0 0 5px 0; }
.card-title { color:#0F172A; font-size:1.02rem; font-weight:780; letter-spacing:-.01em; }
.card-hint { color:#94A3B8; font-size:.72rem; }
.insight-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; margin-top:14px; }
.insight-card {
  background:linear-gradient(145deg,rgba(255,255,255,.96),rgba(239,246,255,.72));
  border:1px solid #DBEAFE; border-radius:17px; padding:17px 19px; min-height:132px;
}
.insight-card .no { color:#93C5FD; font-size:.72rem; font-weight:800; letter-spacing:.12em; }
.insight-card .it { color:#0F172A; font-size:.98rem; font-weight:760; margin-top:5px; }
.insight-card .ib { color:#52637B; font-size:.81rem; line-height:1.8; margin-top:5px; }
.insight-card .ib b { color:#1D4ED8; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius:18px; }
div[data-testid="stVerticalBlock"] > div[style*="border"] { border-radius:18px; }
.article-hero {
  background:linear-gradient(135deg,#FFFFFF,#F0F7FF); border:1px solid #DBEAFE;
  border-radius:22px; padding:25px 28px; margin:10px 0 14px 0;
  box-shadow:0 10px 30px rgba(30,64,175,.06);
}
.article-hero .badges { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-bottom:11px; }
.badge { display:inline-block; padding:4px 10px; border-radius:999px; font-size:.73rem; font-weight:700; }
.badge-cat { color:white; }
.badge-soft { color:#475569; background:#F1F5F9; border:1px solid #E2E8F0; }
.article-hero h2 { color:#0F172A; font-size:1.66rem; line-height:1.45; font-weight:820; letter-spacing:-.02em; margin:0 0 9px 0; padding:0; }
.chart-image { display:block; width:100%; height:auto; border-radius:12px; }
.article-meta { color:#64748B; font-size:.81rem; margin-bottom:13px; }
.article-meta a { color:#2563EB; text-decoration:none; font-weight:650; margin-left:12px; }
.article-summary { color:#334155; font-size:.93rem; line-height:1.95; margin:0 0 13px 0; }
.kw-chip { display:inline-block; padding:4px 10px; margin:3px 5px 3px 0; background:#EFF6FF; color:#1D4ED8; border-radius:8px; font-size:.77rem; font-weight:650; }
.pipeline { display:flex; flex-wrap:wrap; align-items:stretch; gap:8px; margin:6px 0 16px 0; }
.pipe-step { flex:1 1 128px; min-width:120px; background:#FFFFFF; border:1px solid #DBEAFE; border-radius:15px; padding:14px 13px; }
.pipe-step .n { color:#2563EB; font-weight:800; font-size:.71rem; letter-spacing:.08em; }
.pipe-step .h { color:#0F172A; font-size:.9rem; font-weight:760; margin-top:4px; }
.pipe-step .s { color:#64748B; font-size:.72rem; line-height:1.6; margin-top:3px; }
.pipe-arrow { align-self:center; color:#60A5FA; font-weight:800; font-size:1.1rem; }
.method-card { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:17px; padding:18px 20px; height:100%; }
.method-card h4 { color:#0F172A; font-size:1rem; font-weight:780; margin:0 0 8px 0; padding:0; }
.method-card p, .method-card li { color:#52637B; font-size:.83rem; line-height:1.82; }
.method-card code { background:#EFF6FF; color:#1D4ED8; border-radius:5px; padding:1px 5px; }
.small-note { color:#64748B; font-size:.8rem; line-height:1.75; }
.stTabs [data-baseweb="tab-list"] { gap: 7px; margin-top: 5px; }
.stTabs [data-baseweb="tab"] { background: rgba(255,255,255,.65); border-radius: 11px 11px 0 0; padding: 8px 17px; }
.stTabs [aria-selected="true"] { background: #FFFFFF; }
.stDownloadButton button, .stLinkButton a { border-radius: 10px; }
@media (max-width: 900px) {
  .hero { padding:26px 24px; } .hero h1 { font-size:2.5rem; }
  .hero-snapshot { display:none; } .insight-grid { grid-template-columns:1fr; }
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


DATA_CACHE_REVISION = '2026-12-30-35-articles'


@st.cache_data(show_spinner=False)
def load_data(revision: str) -> tuple[pd.DataFrame, pd.DataFrame, dict, dict]:
    df = pd.read_csv(config.CLEAN_CSV, encoding="utf-8-sig")
    df["published_date"] = pd.to_datetime(df["published_date"], errors="coerce")
    numeric = [
        "title_length",
        "char_count",
        "paragraph_count",
        "sentence_count",
        "number_count",
        "data_density",
        "avg_sentence_length",
        "avg_paragraph_length",
    ]
    for column in numeric:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["keywords"] = df["keywords"].fillna("")
    frequency = pd.read_csv(config.WORD_FREQ_CSV, encoding="utf-8-sig")
    summary = json.loads(config.SUMMARY_JSON.read_text(encoding="utf-8"))
    crawl_log = json.loads(config.CRAWL_LOG.read_text(encoding="utf-8"))
    return df, frequency, summary, crawl_log


@st.cache_data(show_spinner=False, ttl=1800)
def inspect_article_url(url: str, top_n: int) -> dict:
    """Fetch and analyse one URL in memory; never writes to the snapshot files."""

    return analyze_article_url(url, top_n=top_n)


def section(kicker: str, title: str, description: str) -> None:
    st.markdown(
        f'<div class="section-head"><div class="kicker">{escape(kicker)}</div>'
        f'<div class="title">{escape(title)}</div>'
        f'<div class="desc">{escape(description)}</div></div>',
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str, sub: str, accent: str) -> None:
    st.markdown(
        f'<div class="kpi-card" style="--accent:{accent}">'
        f'<div class="kpi-label">{escape(label)}</div>'
        f'<div class="kpi-value">{escape(value)}</div>'
        f'<div class="kpi-sub">{escape(sub)}</div></div>',
        unsafe_allow_html=True,
    )


def short_title(title: str, limit: int = 24) -> str:
    return title if len(title) <= limit else title[:limit].rstrip("，。；： ") + "…"


def inline_png(png_bytes: bytes, alt: str) -> None:
    """Display a PNG without Streamlit's media endpoint (safe for local demo)."""

    encoded = base64.b64encode(png_bytes).decode("ascii")
    st.markdown(
        f'<img class="chart-image" src="data:image/png;base64,{encoded}" alt="{escape(alt)}">',
        unsafe_allow_html=True,
    )


def _chart_theme() -> None:
    sns.set_theme(
        style="whitegrid",
        rc={
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "axes.edgecolor": "#CBD5E1",
            "grid.color": "#E2E8F0",
            "text.color": "#0F172A",
            "axes.labelcolor": "#334155",
            "xtick.color": "#64748B",
            "ytick.color": "#64748B",
            "font.family": "DejaVu Sans",
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
        },
    )


def _fig_bytes(fig: plt.Figure) -> bytes:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    return buffer.getvalue()


@st.cache_data(show_spinner=False)
def histogram_png(frame: pd.DataFrame) -> bytes:
    _chart_theme()
    fig, ax = plt.subplots(figsize=(7.4, 4.45))
    sns.histplot(
        data=frame,
        x="char_count",
        bins="auto",
        kde=len(frame) >= 5,
        color="#3B82F6",
        alpha=0.55,
        edgecolor="white",
        linewidth=1.2,
        ax=ax,
    )
    median = float(frame["char_count"].median())
    ax.axvline(median, color="#F97316", linestyle="--", linewidth=2.0)
    ax.text(
        median,
        ax.get_ylim()[1] * 0.93,
        f"  Median {median:,.0f}",
        color="#C2410C",
        fontsize=9,
        fontweight="bold",
        va="top",
    )
    ax.set_title("Distribution of article length", loc="left", pad=14)
    ax.set_xlabel("Effective characters per article")
    ax.set_ylabel("Number of articles")
    sns.despine(ax=ax)
    fig.tight_layout()
    return _fig_bytes(fig)


@st.cache_data(show_spinner=False)
def regression_png(frame: pd.DataFrame) -> bytes:
    _chart_theme()
    fig, ax = plt.subplots(figsize=(7.4, 4.45))
    r = float(frame["number_count"].corr(frame["char_count"]))
    sns.regplot(
        data=frame,
        x="number_count",
        y="char_count",
        ax=ax,
        color="#2563EB",
        scatter_kws={"alpha": 0.7, "s": 48, "edgecolor": "white"},
        line_kws={"color": "#F97316", "linewidth": 2.4},
        truncate=False,
    )
    ax.set_title(f"Numeric mentions vs. article length  (r = {r:.2f})", loc="left", pad=14)
    ax.set_xlabel("Number of numeric / percentage mentions")
    ax.set_ylabel("Effective characters")
    sns.despine(ax=ax)
    fig.tight_layout()
    return _fig_bytes(fig)


@st.cache_data(show_spinner=False)
def pairplot_png(frame: pd.DataFrame) -> bytes:
    _chart_theme()
    working = frame.copy()
    working["Topic"] = working["category"].map(CATEGORY_EN).fillna("Other")
    columns = ["char_count", "paragraph_count", "avg_paragraph_length", "data_density"]
    labels = ["Article length", "Paragraphs", "Avg paragraph length", "Data density (%)"]
    renamed = working[columns + ["Topic"]].rename(columns=dict(zip(columns, labels)))
    palette = {
        CATEGORY_EN.get(name, "Other"): color for name, color in CATEGORY_COLORS.items()
    }
    grid = sns.pairplot(
        renamed,
        vars=labels,
        hue="Topic",
        palette=palette,
        diag_kind="hist",
        corner=True,
        height=2.05,
        aspect=1.03,
        plot_kws={"s": 36, "alpha": 0.72, "edgecolor": "white"},
    )
    if grid._legend is not None:
        grid._legend.set_title("Topic")
        for text in grid._legend.texts:
            text.set_fontsize(8)
    grid.fig.suptitle("Pairwise relationships between article indicators", y=1.02, fontsize=15, fontweight="bold")
    return _fig_bytes(grid.fig)


def make_pyecharts_wordcloud(freq_items: list[tuple[str, int]]):
    """Return a standalone HTML embeddable Pyecharts WordCloud (DARK theme)."""

    pairs = wordcloud_items(freq_items, rank_limit=70, limit=100)
    chart = WordCloud(
        init_opts=opts.InitOpts(
            width="100%",
            height="520px",
            theme=ThemeType.DARK,
            bg_color="#0B1220",
        )
    )
    chart.add(
        series_name="词频",
        data_pair=pairs,
        shape="circle",
        word_gap=8,
        word_size_range=[16, 78],
        rotate_step=45,
        textstyle_opts=opts.TextStyleOpts(
            font_family="Microsoft YaHei, PingFang SC, Noto Sans SC, sans-serif"
        ),
    )
    chart.set_global_opts(
        title_opts=opts.TitleOpts(
            title="词云实验 · 高频词",
            subtitle="字号代表词频 · 悬停查看具体次数",
            pos_left="center",
            title_textstyle_opts=opts.TextStyleOpts(color="#F8FAFC", font_size=20),
            subtitle_textstyle_opts=opts.TextStyleOpts(color="#94A3B8", font_size=12),
        ),
        tooltip_opts=opts.TooltipOpts(is_show=True, formatter="{b}：{c} 次"),
        legend_opts=opts.LegendOpts(is_show=False),
    )
    return chart


def render_pyecharts_offline(chart) -> str:
    """Inline the ECharts runtime so the chart works offline and without a CDN."""

    rendered = chart.render_embed()
    for script_name in ("echarts.min.js", "echarts-wordcloud.min.js"):
        script_path = config.ASSETS_DIR / "vendor" / script_name
        if not script_path.exists():
            raise FileNotFoundError(
                f"Missing local ECharts runtime: {script_path}. "
                "Run scripts/build_assets.py or restore assets/vendor."
            )
        javascript = script_path.read_text(encoding="utf-8")
        javascript = re.sub(r"</script", r"<\\/script", javascript, flags=re.IGNORECASE)
        pattern = (
            r'<script[^>]+src="https://assets\.pyecharts\.org/assets/v\d+/'
            + re.escape(script_name)
            + r'"[^>]*></script>'
        )
        rendered, replaced = re.subn(
            pattern,
            lambda _match: f"<script type=\"text/javascript\">{javascript}</script>",
            rendered,
        )
        if replaced != 1:
            raise RuntimeError(f"Could not localise Pyecharts runtime: {script_name}")
    return rendered


clean, global_frequency, overview, crawl_log = load_data("2026-12-30-35-articles")
all_category_counts = clean["category"].value_counts()
all_categories = all_category_counts.index.tolist()
min_date = clean["published_date"].min().date()
max_date = clean["published_date"].max().date()
snapshot = pd.Timestamp(crawl_log["crawled_at"]).strftime("%Y.%m.%d")


with st.sidebar:
    st.markdown(
        '<div class="side-brand"><div class="logo-row"><div class="logo-mark">科</div>'
        '<div><div class="logo-text">科闻洞察</div>'
        '<div class="logo-sub">NEWS × DATA × INSIGHT</div></div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("##### 🎛️ 筛选工作台")
    selected_dates = st.date_input(
        "发布日期范围",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        help="数据为新华网科技频道当前公开列表的快照，包含部分较早的推荐/专访文章。",
    )
    selected_categories = st.multiselect(
        "主题类别",
        options=all_categories,
        default=all_categories,
        format_func=lambda name: f"{name} · {int(all_category_counts[name])} 篇",
    )
    search_query = st.text_input(
        "检索标题、正文或关键词",
        placeholder="例如：机器人 / 脑机接口 / 6G",
        help="不区分英文大小写，输入关键词后所有图表会同步更新。",
    )
    top_n = st.slider("关键词排行显示数量", min_value=10, max_value=25, value=15, step=1)
    sort_label = st.selectbox(
        "文章库排序", ["最新发布", "篇幅最长", "数据密度最高"], index=0
    )
    st.markdown(
        '<div class="side-note"><b>数据来源</b>　新华网科技频道公开报道<br>'
        f'<b>数据快照</b>　{snapshot}<br>'
        '<b>采集原则</b>　公开页面 · 礼貌间隔 · 不绕过访问控制<br>'
        '原文版权归新华网及原作者所有，本项目仅作课程学习与统计分析。</div>',
        unsafe_allow_html=True,
    )


st.markdown(
    f"""
    <div class="hero">
      <div class="hero-content">
        <div class="eyebrow">KE WEN INSIGHT　/　TECH NEWS OBSERVATORY</div>
        <h1>科闻洞察<span class="accent">.</span></h1>
        <div class="tagline">科技新闻热点观察平台</div>
        <p>从公开报道中捕捉技术脉搏：把网页采集、文本清洗、中文分词与交互可视化串成一条可复现的数据链路。</p>
        <div class="chips">
          <span class="chip">真实爬取</span><span class="chip">jieba 分词</span>
          <span class="chip">ECharts 交互</span><span class="chip">Seaborn 统计</span>
          <span class="chip">Pyecharts 主题图表</span>
        </div>
      </div>
      <div class="hero-snapshot">
        <div class="snap-label">DATA SNAPSHOT</div>
        <div class="snap-date">{snapshot}</div>
        <div class="snap-live"><span class="dot"></span>数据快照已载入</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# Normalise widgets and build the active sample.
if isinstance(selected_dates, (tuple, list)):
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
    elif len(selected_dates) == 1:
        start_date = end_date = selected_dates[0]
    else:
        start_date, end_date = min_date, max_date
else:
    start_date = end_date = selected_dates
assert isinstance(start_date, date) and isinstance(end_date, date)

filtered = clean.copy()
filtered = filtered[
    (filtered["published_date"].dt.date >= start_date)
    & (filtered["published_date"].dt.date <= end_date)
]
if selected_categories:
    filtered = filtered[filtered["category"].isin(selected_categories)]
else:
    filtered = filtered.iloc[0:0]
query = search_query.strip().casefold()
if query:
    haystack = (
        filtered["title"].fillna("")
        + " "
        + filtered["summary"].fillna("")
        + " "
        + filtered["body"].fillna("")
        + " "
        + filtered["keywords"].fillna("")
    ).str.casefold()
    filtered = filtered[haystack.str.contains(query, regex=False)]

sort_mapping = {
    "最新发布": ("published_date", False),
    "篇幅最长": ("char_count", False),
    "数据密度最高": ("data_density", False),
}
sort_column, ascending = sort_mapping[sort_label]
filtered = filtered.sort_values(sort_column, ascending=ascending).reset_index(drop=True)

if filtered.empty:
    st.markdown(
        '<div style="background:#FFF7ED;border:1px solid #FED7AA;border-radius:18px;'
        'padding:30px 34px;margin-top:18px;"><div style="font-size:1.2rem;font-weight:800;'
        'color:#9A3412;">没有匹配的报道</div><div style="color:#9A3412;opacity:.8;'
        'margin-top:7px;">请放宽日期范围、至少选择一个主题类别，或尝试更短的关键词。</div></div>',
        unsafe_allow_html=True,
    )
    st.stop()

chart_tokens, chart_document_frequency = filtered_token_statistics(filtered)
total_chars = int(filtered["char_count"].sum())
avg_density = float(filtered["data_density"].mean())
active_topics = int(filtered["category"].nunique())
top_word, top_word_count = chart_tokens[0]
peak_month = monthly_counts(filtered).idxmax()
peak_month_count = int(monthly_counts(filtered).max())
longest_row = filtered.loc[filtered["char_count"].idxmax()]
shortest_row = filtered.loc[filtered["char_count"].idxmin()]
high_density_row = filtered.loc[filtered["data_density"].idxmax()]

kpi_columns = st.columns(4, gap="medium")
with kpi_columns[0]:
    metric_card("样本报道", f"{len(filtered):,} 篇", f"全量快照 {len(clean)} 篇 · 当前筛选视图", "#2563EB")
with kpi_columns[1]:
    metric_card("有效字符", f"{total_chars / 10000:.2f} 万", "去除空白与标点后的正文规模", "#0891B2")
with kpi_columns[2]:
    metric_card("平均数据密度", f"{avg_density:.2f}%", "每 100 个有效字符的数字/百分比表达", "#8B5CF6")
with kpi_columns[3]:
    metric_card("覆盖主题", f"{active_topics} 类", f"当前样本最重要主题：{filtered['category'].value_counts().idxmax()}", "#F59E0B")

tab_overview, tab_insight, tab_library, tab_url, tab_method = st.tabs(
    ["　📊 总览看板　", "　🔬 统计洞察　", "　📰 文章库　", "　🔗 网址速析　", "　🧭 方法说明　"]
)


with tab_overview:
    section(
        "01 / OVERVIEW",
        "一眼看懂样本的议题结构与报道节奏",
        "所有图表由左侧筛选条件驱动。将鼠标悬停在图形上可查看 tooltip 明细；英文科技词在统计前统一大小写并保留规范展示形式。",
    )
    with st.container(border=True):
        st.markdown(
            '<div class="card-head"><div class="card-title">📆 月度报道量与大势</div>'
            '<div class="card-hint">streamlit-echarts · 柱线组合 · tooltip: axis</div></div>',
            unsafe_allow_html=True,
        )
        st_echarts(
            options=monthly_trend_options(filtered),
            height="360px",
            key="kw_monthly_trend",
        )
    keyword_col, donut_col = st.columns([1.32, 1], gap="medium")
    with keyword_col:
        with st.container(border=True):
            st.markdown(
                '<div class="card-head"><div class="card-title">🔑 高频关键词 TOP 榜</div>'
                f'<div class="card-hint">当前显示前 {top_n} 个 · tooltip: axis</div></div>',
                unsafe_allow_html=True,
            )
            st_echarts(
                options=keyword_bar_options(chart_tokens, top_n=top_n),
                height="452px",
                key="kw_frequency_rank",
            )
    with donut_col:
        with st.container(border=True):
            st.markdown(
                '<div class="card-head"><div class="card-title">🧩 主题结构占比</div>'
                '<div class="card-hint">规则分类 · tooltip: item</div></div>',
                unsafe_allow_html=True,
            )
            st_echarts(
                options=category_donut_options(filtered),
                height="452px",
                key="kw_topic_donut",
            )
    st.markdown(
        f"""
        <div class="insight-grid">
          <div class="insight-card"><div class="no">FINDING 01 · 议题焦点</div>
            <div class="it">{escape(' · '.join(word for word, _ in chart_tokens[:3]))}</div>
            <div class="ib"><b>{escape(top_word)}</b>在当前样本出现 <b>{top_word_count}</b> 次，覆盖 <b>{chart_document_frequency.get(top_word, 0)}</b> 篇报道；人工智能相关词汇构成最显性的议题簇。</div></div>
          <div class="insight-card"><div class="no">FINDING 02 · 篇幅结构</div>
            <div class="it">均值与中位数明显分离</div>
            <div class="ib">当前平均有效字符 <b>{float(filtered['char_count'].mean()):,.0f}</b>，中位数仅 <b>{float(filtered['char_count'].median()):,.0f}</b>。最长的是《{escape(short_title(longest_row['title'], 22))}》（{int(longest_row['char_count']):,} 字）。</div></div>
          <div class="insight-card"><div class="no">FINDING 03 · 报道节奏</div>
            <div class="it">{escape(str(peak_month))} 为样本峰值月</div>
            <div class="ib">该月收录 <b>{peak_month_count}</b> 篇，占当前样本 <b>{peak_month_count / len(filtered) * 100:.1f}%</b>。快照越靠近采集日越密集，展示的是频道页当时的可见内容，而非全年随机抽样。</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


with tab_insight:
    section(
        "02 / STATISTICAL LENS",
        "用统计图看篇幅、数字密度与词频结构",
        "Seaborn 负责分布、回归与成对关系；Streamlit 原生组件负责动态曲线与数据表；Pyecharts 以 DARK 主题呈现可交互词云。",
    )
    if len(filtered) < 3:
        st.info("当前筛选结果少于 3 篇，请扩大样本后再查看统计关系。", icon="ℹ️")
    else:
        plot_left, plot_right = st.columns(2, gap="medium")
        with plot_left:
            with st.container(border=True):
                st.markdown(
                    '<div class="card-head"><div class="card-title">📏 文章篇幅分布</div>'
                    '<div class="card-hint">Seaborn histplot + KDE · 橙色虚线为中位数</div></div>',
                    unsafe_allow_html=True,
                )
                inline_png(histogram_png(filtered), "文章篇幅分布直方图")
                st.caption(
                    f"长尾明显：均值 {float(filtered['char_count'].mean()):,.0f} 字 > 中位数 {float(filtered['char_count'].median()):,.0f} 字，少数深度专访/长图集拉高了平均值。"
                )
        with plot_right:
            with st.container(border=True):
                st.markdown(
                    '<div class="card-head"><div class="card-title">📈 数字表达与篇幅</div>'
                    '<div class="card-hint">Seaborn regplot · 回归线带 95% 置信带</div></div>',
                    unsafe_allow_html=True,
                )
                inline_png(regression_png(filtered), "数字表达与篇幅的回归图")
                r_value = float(filtered["number_count"].corr(filtered["char_count"]))
                strength = "中等正向" if r_value >= 0.4 else "较弱"
                st.caption(
                    f"Pearson r = {r_value:.2f}（{strength}相关）：篇幅越长，报道通常引用更多数字，但并非线性决定；相关不等于因果。"
                )
        native_col, table_col = st.columns([1.12, 1], gap="medium")
        with native_col:
            with st.container(border=True):
                st.markdown(
                    '<div class="card-head"><div class="card-title">📶 累计报道曲线</div>'
                    '<div class="card-hint">Streamlit 原生 st.line_chart</div></div>',
                    unsafe_allow_html=True,
                )
                daily = (
                    filtered.assign(day=filtered["published_date"].dt.normalize())
                    .groupby("day")
                    .size()
                    .rename("当日报道量")
                    .reset_index()
                )
                daily["累计报道量"] = daily["当日报道量"].cumsum()
                st.line_chart(
                    daily.set_index("day")[["累计报道量"]],
                    color="#2563EB",
                    height=300,
                )
                st.caption("阶梯式上升对应新的报道发布日；点击图表可缩放/导出，移动端可横向拖动。")
        with table_col:
            with st.container(border=True):
                st.markdown(
                    '<div class="card-head"><div class="card-title">🧾 主题统计明细</div>'
                    '<div class="card-hint">Streamlit 原生 st.dataframe</div></div>',
                    unsafe_allow_html=True,
                )
                summary_table = (
                    filtered.groupby("category", as_index=False)
                    .agg(
                        报道数=("id", "count"),
                        平均字数=("char_count", "mean"),
                        平均数字密度=("data_density", "mean"),
                    )
                    .sort_values("报道数", ascending=False)
                )
                summary_table["占比"] = summary_table["报道数"] / len(filtered)
                summary_table["平均字数"] = summary_table["平均字数"].round(0)
                summary_table["平均数字密度"] = summary_table["平均数字密度"].round(2)
                st.dataframe(
                    summary_table,
                    hide_index=True,
                    width="stretch",
                    height=300,
                    column_config={
                        "占比": st.column_config.ProgressColumn(
                            "占比", format="%.1f%%", min_value=0.0, max_value=1.0
                        ),
                        "平均字数": st.column_config.NumberColumn("平均字数", format="%d"),
                        "平均数字密度": st.column_config.NumberColumn(
                            "平均数字密度（%）", format="%.2f"
                        ),
                    },
                )
                st.caption("表头可点击排序，可直接复制或下载当前视图。")
        st.markdown("####")
        with st.expander("🧬 多指标成对关系矩阵 · Seaborn pairplot", expanded=len(filtered) >= 8):
            if len(filtered) >= 8:
                inline_png(pairplot_png(filtered), "文章指标成对关系矩阵")
                st.caption(
                    "对角线为单指标分布，下三角为两两散点；颜色代表主题。可观察篇幅、段落数、平均段长、数字密度之间的整体联动与离群样本。"
                )
            else:
                st.info("成对关系矩阵至少需要 8 篇报道，请扩大筛选范围。")
    section(
        "PYECHARTS / THEME LAB",
        "词云实验：让高频词一眼可见",
        "使用 Pyecharts 的 WordCloud 组件、DARK 主题与自定义 tooltip。字号映射词频，颜色来自主题调色板；悬停词项即可读取次数。",
    )
    dark_chart = make_pyecharts_wordcloud(chart_tokens)
    components.html(render_pyecharts_offline(dark_chart), height=590, scrolling=False)
    st.caption("渲染方式：Pyecharts render_embed() 嵌入 Streamlit，ECharts 运行时已自托管内嵌；scripts/build_assets.py 还会调用 render() 生成独立 HTML 与静态词云 PNG。")


with tab_library:
    section(
        "03 / ARTICLE LIBRARY",
        "回到原文：浏览、检索并下载当前样本",
        "下方表格可排序、可点击原文链接。选择任意一篇，可查看系统为它计算的主题、摘要、关键词与篇幅指标。",
    )
    title_lookup = filtered.set_index("id")["title"].to_dict()
    selected_id = st.selectbox(
        "🔎 选择一篇报道进行细读",
        options=filtered["id"].tolist(),
        format_func=lambda item: title_lookup[item],
        key="article_detail_select",
    )
    article = filtered.loc[filtered["id"] == selected_id].iloc[0]
    cat_color = CATEGORY_COLORS.get(article["category"], "#64748B")
    keyword_html = "".join(
        f'<span class="kw-chip">{escape(word)}</span>'
        for word in str(article["top_keywords"]).split(" / ")
        if word.strip()
    )
    st.markdown(
        f"""
        <div class="article-hero">
          <div class="badges">
            <span class="badge badge-cat" style="background:{cat_color};">{escape(article['category'])}</span>
            <span class="badge badge-soft">{escape(article['published_date'].strftime('%Y-%m-%d'))}</span>
            <span class="badge badge-soft">{escape(article['content_type'])}</span>
            <span class="badge badge-soft">{int(article['char_count']):,} 有效字符</span>
            <span class="badge badge-soft">数字密度 {float(article['data_density']):.2f}%</span>
          </div>
          <h2>{escape(article['title'])}</h2>
          <div class="article-meta">来源：{escape(str(article['source']))}　·　频道：{escape(str(article['channel']))}　·　采集时间：{escape(str(article['crawl_time']))}
            <a href="{escape(str(article['url']))}" target="_blank" rel="noopener noreferrer">阅读原文 ↗</a></div>
          <p class="article-summary">{escape(str(article['summary']))}</p>
          <div>{keyword_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("📄 查看清洗后的正文（已去除版权页脚、图片署名与模板重复段）"):
        paragraphs = str(article["body"]).splitlines()
        st.markdown("\n\n".join(escape(part) for part in paragraphs))
    section(
        "FILTERED DATASET",
        f"当前筛选结果 · {len(filtered)} 篇",
        "点击列标题可以排序；主题、字数、数据密度与正文关键词均由处理流程自动生成。",
    )
    display_columns = {
        "title": "标题",
        "category": "主题",
        "published_date": "发布日期",
        "char_count": "有效字符",
        "data_density": "数字密度(%)",
        "content_type": "体裁",
        "url": "原文链接",
    }
    table_view = filtered[list(display_columns)].rename(columns=display_columns).copy()
    table_view["发布日期"] = table_view["发布日期"].dt.strftime("%Y-%m-%d")
    st.dataframe(
        table_view,
        hide_index=True,
        width="stretch",
        height=530,
        column_config={
            "原文链接": st.column_config.LinkColumn("原文链接", display_text="打开 ↗"),
            "有效字符": st.column_config.NumberColumn("有效字符", format="%d"),
            "数字密度(%)": st.column_config.NumberColumn("数字密度(%)", format="%.2f"),
            "标题": st.column_config.TextColumn("标题", width="large"),
        },
    )
    download_frame = filtered.drop(columns=["body", "keywords"], errors="ignore")
    st.download_button(
        "⬇️ 下载当前筛选结果（CSV，UTF-8-BOM）",
        data=download_frame.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"科闻洞察_筛选结果_{start_date}_{end_date}.csv",
        mime="text/csv",
        use_container_width=False,
    )


with tab_method:
    section(
        "04 / METHOD & PROVENANCE",
        "从一条新闻链接到一张交互图表",
        "项目不是手工整理的数据集：采集、清洗、统计、可视化、测试与报告均可由脚本和页面复现。",
    )
    st.markdown(
        """
        <div class="pipeline">
          <div class="pipe-step"><div class="n">STEP 01</div><div class="h">网络采集</div><div class="s">requests 会话<br>robots 检查 · 限速重试</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="n">STEP 02</div><div class="h">解析解码</div><div class="s">chardet 识别编码<br>BeautifulSoup 解析正文</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="n">STEP 03</div><div class="h">落盘归档</div><div class="s">CSV · JSON<br>HTML 字节归档</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="n">STEP 04</div><div class="h">文本分析</div><div class="s">正则清洗 · jieba<br>停用词 · Counter</div></div>
          <div class="pipe-arrow">→</div>
          <div class="pipe-step"><div class="n">STEP 05</div><div class="h">交互洞察</div><div class="s">Streamlit + ECharts<br>Seaborn · Pyecharts</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    methods_left, methods_right = st.columns(2, gap="medium")
    with methods_left:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="method-card"><h4>🗂️ 数据来源与样本边界</h4>
                <p>数据源为 <b>{escape(overview['source'])}</b>（<a href="{escape(overview['source_url'])}" target="_blank" rel="noopener">公开频道首页</a>）。
                快照采集于 {escape(str(pd.Timestamp(crawl_log['crawled_at']).strftime('%Y-%m-%d %H:%M')))}，
                列表页共发现 {crawl_log['candidate_count']} 个候选链接，成功解析 <b>{crawl_log['success_count']} 篇</b>，失败 {crawl_log['failure_count']} 篇。
                发布时间跨度为 {escape(overview['date_min'])} 至 {escape(overview['date_max'])}：频道首页除近期稿件外也展示往期专访与推荐内容，因此这不是随机抽样，也不能外推到新华网全部报道。</p>
                <p>采集前读取 robots.txt（HTTP {crawl_log['robots_http_status']}，<code>Allow: /</code>）；请求间隔约 {crawl_log['request_delay_seconds'][0]}–{crawl_log['request_delay_seconds'][1]} 秒，超时重试上限 {crawl_log['max_retries']} 次。未绕过登录、验证码或付费墙。</p></div>
                """,
                unsafe_allow_html=True,
            )
        with st.container(border=True):
            st.markdown(
                """
                <div class="method-card"><h4>🧹 清洗与指标口径</h4>
                <p><b>正文抽取：</b>定位 #detail，优先读取段落；图片/视频稿件在段落过短时回退到详情全文，保留图片说明。</p>
                <p><b>去噪：</b>移除“原标题”重复行、责任编辑/纠错页脚、摄影署名、pagebreak 标记；同一图集中重复的模板段落仅保留一次。</p>
                <p><b>有效字符：</b>去除空白和标点后的中文字符、英文字母与数字数量。<b>数字密度</b> = 数字或百分比表达出现次数 ÷ 有效字符 × 100%。<b>分词</b>：jieba 精确模式，过滤单字、纯数字与停用词，自定义科技术语词典。</p></div>
                """,
                unsafe_allow_html=True,
            )
    with methods_right:
        with st.container(border=True):
            st.markdown(
                """
                <div class="method-card"><h4>🧪 主题分类与可视化映射</h4>
                <p><b>主题分类</b>为可解释的关键词加权规则：标题命中计 3 分、导语命中计 1 分，取最高分主题；无命中归入“科技社会”。它不等同于原媒体栏目标签，适合课程中快速探索，但不应当作严谨的新闻学分类器。</p>
                <p><b>图表映射：</b>streamlit-echarts 绘制月度趋势、关键词排行、主题环图并显示 tooltip；Seaborn 的 histplot 对应课程中的分布直方图（distplot 已弃用）、regplot 与 pairplot 展示统计关系；Streamlit 原生的 st.line_chart、st.dataframe 与筛选小部件负责交互；Pyecharts 用 WordCloud + DARK 主题展示词云。</p></div>
                """,
                unsafe_allow_html=True,
            )
        with st.container(border=True):
            st.markdown(
                """
                <div class="method-card"><h4>✅ 测试与复现</h4>
                <p>自动化测试覆盖：列表解析、编码识别、正文抽取、HTML/标点/停用词清洗、主题规则、指标计算、产物完整性。应用在真实 Chrome 中完成首个页面、四个标签页及交互筛选冒烟测试。</p>
                <p>本地复现：<br><code>pip install -r requirements.txt</code><br><code>python -m scripts.crawl_news</code><br><code>python -m scripts.analyze_news</code><br><code>python -m streamlit run app.py</code></p></div>
                """,
                unsafe_allow_html=True,
            )
    st.markdown(
        f"""
        <div class="insight-grid">
          <div class="insight-card"><div class="no">DATASET</div><div class="it">{overview['article_count']} 篇 · {overview['total_chars']:,} 有效字符</div><div class="ib">词元总数 <b>{overview['word_token_count']:,}</b>，独立词项 <b>{overview['unique_vocabulary']:,}</b>；处理结果同时保存为 CSV 与汇总 JSON。</div></div>
          <div class="insight-card"><div class="no">LIMITATION</div><div class="it">关键词规则仍有边界</div><div class="ib">“AI”等缩写的边界匹配、多主题稿件只归一个主类、词频受单篇长访谈放大——因此页面同时保留覆盖篇数、篇幅与主题表供交叉判断。</div></div>
          <div class="insight-card"><div class="no">NEXT</div><div class="it">从课程作品到生产系统</div><div class="ib">可扩展定时增量采集、正文相似新闻去重、更细的命名实体识别、Snowball/语料库停用词、接入大模型摘要与云端定时任务，但需继续遵守来源网站条款。</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


with tab_url:
    section(
        "05 / URL LENS",
        "输入文章网址，现场提取关键词",
        "只读分析：粘贴一篇新华网公开文章，系统即时抓取标题和正文，复用 jieba 分词与停用词规则提取关键词；不会写入或改变当前 35 篇样本数据。",
    )
    with st.container(border=True):
        st.markdown(
            '<div class="card-head"><div class="card-title">🔗 单篇文章速析</div>'
            '<div class="card-hint">支持 www.news.cn / news.cn 公开文章网址</div></div>',
            unsafe_allow_html=True,
        )
        with st.form("url_keyword_form", clear_on_submit=False):
            article_url = st.text_input(
                "文章网址",
                placeholder="https://www.news.cn/tech/20261230/.../c.html",
                help="仅支持新华网公开文章页面；示例可复制当前文章库中的任意原文链接。",
                key="url_keyword_url",
            )
            top_n_url = st.slider(
                "关键词显示数量", min_value=5, max_value=30, value=15, step=1, key="url_keyword_top_n"
            )
            submitted_url = st.form_submit_button("🔍 抓取正文并提取关键词", type="primary")
        if submitted_url:
            if not article_url.strip():
                st.warning("请先粘贴一篇新华网公开文章的网址。")
            else:
                with st.spinner("正在读取公开文章、清洗正文并分词提取关键词……"):
                    try:
                        discovered = inspect_article_url(article_url.strip(), top_n_url)
                    except ArticleURLError as exc:
                        st.session_state.pop("url_analysis_result", None)
                        st.error(str(exc))
                    except Exception:
                        st.session_state.pop("url_analysis_result", None)
                        st.error("这篇文章暂时无法解析，请确认它是新华网公开文章链接，或稍后重试。")
                    else:
                        st.session_state["url_analysis_result"] = discovered
                        st.success(f"关键词提取完成：共识别 {len(discovered['keywords'])} 个关键词；本次分析不写入快照。")

    discovered = st.session_state.get("url_analysis_result")
    if discovered:
        st.markdown(
            f"""
            <div class="article-hero">
              <div class="badges">
                <span class="badge badge-cat" style="background:{CATEGORY_COLORS.get(discovered['category'], '#64748B')};">{escape(discovered['category'])}</span>
                <span class="badge badge-soft">{escape(discovered['published_date'] or '发布日期未识别')}</span>
                <span class="badge badge-soft">{escape(discovered['author'] or '作者未识别')}</span>
              </div>
              <h2>{escape(discovered['title'])}</h2>
              <div class="article-meta"><a href="{escape(discovered['url'])}" target="_blank" rel="noopener noreferrer">查看原文 ↗</a></div>
              <p class="article-summary">{escape(discovered['summary'])}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        kpi_url = st.columns(4, gap="medium")
        with kpi_url[0]:
            metric_card("有效字符", f"{int(discovered['char_count']):,}", "清洗后正文规模", "#2563EB")
        with kpi_url[1]:
            metric_card("分词词元", f"{int(discovered['token_count']):,}", "jieba 分词并过滤停用词", "#0891B2")
        with kpi_url[2]:
            metric_card("独立词项", f"{int(discovered['unique_vocabulary']):,}", "本篇文章的不重复词汇", "#8B5CF6")
        with kpi_url[3]:
            metric_card("数字密度", f"{float(discovered['data_density']):.2f}%", "数字表达 ÷ 有效字符", "#F59E0B")
        st.caption(
            f"清洗后正文 {int(discovered['paragraph_count'])} 段、{int(discovered['sentence_count'])} 句；"
            f"数字表达出现 {int(discovered['number_count'])} 次。关键词使用与全站一致的停用词、自定义术语与展示过滤规则。"
        )
        keyword_pairs = [(item["keyword"], int(item["count"])) for item in discovered["keywords"]]
        chart_url_col, table_url_col = st.columns([1.45, 1], gap="medium")
        with chart_url_col:
            with st.container(border=True):
                st.markdown(
                    '<div class="card-head"><div class="card-title">📊 本篇高频关键词</div>'
                    '<div class="card-hint">streamlit-echarts · 词频（悬停查看）</div></div>',
                    unsafe_allow_html=True,
                )
                st_echarts(
                    options=keyword_bar_options(keyword_pairs, top_n=len(keyword_pairs)),
                    height="460px",
                    key="url_keyword_bar",
                )
        with table_url_col:
            with st.container(border=True):
                st.markdown(
                    '<div class="card-head"><div class="card-title">🧾 关键词明细</div>'
                    '<div class="card-hint">词频 / 占全篇词元比例</div></div>',
                    unsafe_allow_html=True,
                )
                keyword_table = pd.DataFrame(
                    [
                        {"关键词": item["keyword"], "出现次数": int(item["count"]), "占比": float(item["share"])}
                        for item in discovered["keywords"]
                    ]
                )
                st.dataframe(
                    keyword_table,
                    hide_index=True,
                    width="stretch",
                    height=460,
                    column_config={"占比": st.column_config.ProgressColumn("占比（%）", format="%.1f%%", min_value=0.0, max_value=100.0)},
                )
        st.caption("说明：这是针对单篇文章的抽取式词频结果，主题标签仍由透明规则给出；分析结果只保存在当前会话中，不写入35篇样本与词频总表。")


st.markdown(
    '<div style="text-align:center;color:#94A3B8;font-size:.76rem;padding:28px 0 4px 0;">'
    '科闻洞察 · 软件系统开发实训项目　|　数据仅用于教学统计，原文版权归新华网及原作者所有</div>',
    unsafe_allow_html=True,
)
