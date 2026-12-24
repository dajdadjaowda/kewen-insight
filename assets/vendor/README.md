# Vendored browser runtimes

These unmodified JavaScript files are self-hosted so that the Pyecharts
WordCloud inside the Streamlit iframe works offline and does not depend on a
third-party CDN certificate or availability at presentation time.

| File | Source (Pyecharts 2.1.0 public asset host) | License |
| --- | --- | --- |
| `echarts.min.js` | https://assets.pyecharts.org/assets/v6/echarts.min.js | Apache-2.0 (Apache ECharts) |
| `echarts-wordcloud.min.js` | https://assets.pyecharts.org/assets/v6/echarts-wordcloud.min.js | MIT (echarts-wordcloud) |

`scripts/build_assets.py` and `app.py` replace the two CDN `<script src=...>`
tags produced by Pyecharts with the contents of these local files. The files
are used only for chart rendering in the browser; no network telemetry is added.
