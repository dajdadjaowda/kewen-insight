"""Generate static artefacts used by the report and offline presentations.

Outputs
-------
assets/images/wordcloud.png
    High-resolution word cloud (course topic: word frequency visualisation).
reports/pyecharts_wordcloud.html
    Standalone Pyecharts WordCloud produced with chart.render(); ECharts
    runtime is inlined from assets/vendor so that it opens without a CDN.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import ListedColormap
from wordcloud import WordCloud

from src import config
from src.charts import WORDCLOUD_EXCLUDE


def find_chinese_font() -> Path:
    candidates: list[Path] = []
    override = os.environ.get("KE_WEN_FONT")
    if override:
        candidates.append(Path(override))
    candidates += [
        config.FONTS_DIR / "NotoSansSC-Regular.otf",
        config.FONTS_DIR / "SourceHanSansSC-Regular.otf",
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "未找到可用的中文字体。请设置环境变量 KE_WEN_FONT 指向字体文件，"
        "或将开源中文字体放入 assets/fonts/。"
    )


def build_wordcloud_png(frequency: pd.DataFrame) -> Path:
    font = find_chinese_font()
    palette = ListedColormap(
        ["#38BDF8", "#22D3EE", "#818CF8", "#F472B6", "#FBBF24", "#34D399", "#60A5FA"]
    )
    # Presentation-only filter; the measurable frequency table is unchanged.
    items = [
        (word, int(count))
        for word, count in zip(frequency["word"].head(70), frequency["count"].head(70))
        if word not in WORDCLOUD_EXCLUDE
    ]
    cloud = WordCloud(
        font_path=str(font),
        width=1600,
        height=900,
        background_color="#0B1220",
        max_words=110,
        prefer_horizontal=0.9,
        relative_scaling=0.45,
        min_font_size=12,
        max_font_size=158,
        margin=5,
        random_state=42,
        collocations=False,
        colormap=palette,
    )
    cloud.generate_from_frequencies(dict(items))
    output = config.IMAGES_DIR / "wordcloud.png"
    cloud.to_image().save(output, optimize=True)
    plt.close("all")
    print(f"Word cloud: {output} ({output.stat().st_size:,} bytes), font={font.name}")
    return output


def build_pyecharts_html(frequency: pd.DataFrame) -> Path:
    from pyecharts import options as opts
    from pyecharts.charts import WordCloud
    from pyecharts.globals import ThemeType

    pairs = [
        (str(row.word), int(row.count))
        for row in frequency.head(100).itertuples(index=False)
    ]
    chart = WordCloud(
        init_opts=opts.InitOpts(
            width="1280px",
            height="600px",
            theme=ThemeType.DARK,
            bg_color="#0B1220",
        )
    )
    chart.add(
        series_name="词频",
        data_pair=pairs,
        shape="circle",
        word_gap=10,
        word_size_range=[18, 96],
        rotate_step=45,
        textstyle_opts=opts.TextStyleOpts(
            font_family="Microsoft YaHei, PingFang SC, Noto Sans SC, sans-serif"
        ),
    )
    chart.set_global_opts(
        title_opts=opts.TitleOpts(
            title="科闻洞察 · 科技新闻高频词",
            subtitle=f"样本：新华网科技频道 {len(frequency)} 篇公开报道 · 字号代表词频",
            pos_left="center",
            title_textstyle_opts=opts.TextStyleOpts(color="#F8FAFC", font_size=24),
            subtitle_textstyle_opts=opts.TextStyleOpts(color="#94A3B8", font_size=13),
        ),
        tooltip_opts=opts.TooltipOpts(is_show=True, formatter="{b}：{c} 次"),
        legend_opts=opts.LegendOpts(is_show=False),
    )
    output = config.REPORTS_DIR / "pyecharts_wordcloud.html"
    chart.render(str(output))  # course requirement: chart.render() writes standalone HTML

    # Make the standalone file offline-friendly by embedding local runtime files.
    html = output.read_text(encoding="utf-8")
    for script_name in ("echarts.min.js", "echarts-wordcloud.min.js"):
        script_path = config.ASSETS_DIR / "vendor" / script_name
        javascript = script_path.read_text(encoding="utf-8")
        javascript = re.sub(r"</script", r"<\\/script", javascript, flags=re.IGNORECASE)
        pattern = (
            r'<script[^>]+src="https://assets\.pyecharts\.org/assets/v\d+/'
            + re.escape(script_name)
            + r'"[^>]*></script>'
        )
        html, count = re.subn(
            pattern,
            lambda _m: f'<script type="text/javascript">{javascript}</script>',
            html,
        )
        if count != 1:
            raise RuntimeError(f"Expected one Pyecharts script tag for {script_name}, got {count}")
    output.write_text(html, encoding="utf-8")
    print(f"Pyecharts HTML: {output} ({output.stat().st_size:,} bytes), offline runtime inlined")
    return output


def main() -> int:
    config.ensure_directories()
    if not config.WORD_FREQ_CSV.exists():
        print("Word frequency data missing. Run `python -m scripts.analyze_news` first.", file=sys.stderr)
        return 1
    frequency = pd.read_csv(config.WORD_FREQ_CSV, encoding="utf-8-sig")
    build_wordcloud_png(frequency)
    build_pyecharts_html(frequency)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
