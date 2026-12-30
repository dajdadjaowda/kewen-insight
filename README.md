# 科闻洞察 · 科技新闻热点观察平台

> 软件系统开发实训课程项目　｜　主题：科技新闻　｜　数据快照：2026-12-30（基础快照 34 篇 + 补采 1 篇 = 35 篇）
>
> **🌐 公网访问：https://kewen-insight.streamlit.app**　｜　[GitHub 公开仓库](https://github.com/dajdadjaowda/kewen-insight)

把公开新闻网页串成一条可复现的数据链路：**requests 采集 → chardet / BeautifulSoup 解析 → CSV / JSON / HTML 存档 → 正则清洗与 jieba 分词 → Counter 词频与规则分类 → Streamlit + ECharts / Seaborn / Pyecharts 交互可视化**。

## 1. 项目定位

这不是静态展示页面，也不是只会“爬一下”的脚本，而是课程第 1–7 章知识串联后的完整 Web 应用：

- **有真实数据**：采集新华网科技频道公开页面，保留采集日志、原始 HTML 字节归档与出处 URL；
- **有分析链路**：编码识别、HTML 标签与正文解析、去页脚/署名/模板重复、停用词、自定义词典、分词、词频与文档频、主主题分类、篇幅与数字密度指标；
- **有完整网站**：五个标签页、筛选/搜索/滑块/排序/下拉选择/下载按钮，所有图表随筛选实时联动；新增“网址速析”，粘贴一篇新华网公开文章网址即可即时抓取正文并提取关键词；
- **有工程化**：分层源码、固定依赖版本、18 项自动化测试、真实 Chrome 冒烟测试、Git 提交历史；
- **仓库保持纯项目代码**：GitHub 仅保留源码、运行必需的数据/前端依赖、测试与说明；实训报告、答辩 PPT、截图等交付材料在本地生成并单独提交，`.gitignore` 已排除 `reports/` 与生成图片。

## 2. 数据快照

| 指标 | 数值 |
| --- | ---: |
| 数据源 | 新华网科技频道 `https://www.news.cn/tech/` |
| 采集时间 | 基础快照 2026-12-24 18:27；补采 2026-12-30 09:58（UTC+8） |
| 候选链接 / 成功解析 | 35 / 35，失败 0 |
| 发布时间范围 | 2025-02-13 ～ 2026-12-30（频道可见内容，非随机抽样） |
| 有效字符 | 41,428 |
| 词元总数 / 独立词项 | 10,112 / 4,355 |
| 平均有效字符 / 中位数 | 1,183.7 / 758.0 |
| 平均数字密度 | 2.18% |
| 主题类别 | 8 类（人工智能 10 篇、航空航天 6 篇、消费电子 5 篇等） |

**采集边界与合规：** 只访问无需登录的公开列表/正文页；先读取 robots.txt（`Allow: /`）；请求间随机等待约 0.65–1.05 秒，超时最多重试 3 次，无验证码/登录绕过。**新闻原文及图片版权归新华网和原作者所有**，本项目仅保存标题、正文文本与图片链接用于课程统计，不转载图片文件本身，不用于商业传播。

## 3. 功能全景

| 标签页 | 主要能力 | 对应课程知识点 |
| --- | --- | --- |
| 📊 总览看板 | KPI 指标卡、月度报道量柱线组合、关键词 TOP 横条、主题环图、自动洞察卡片；全部带 ECharts tooltip | `streamlit-echarts`、ECharts 配置项、提示框 |
| 🔬 统计洞察 | 篇幅 `histplot`+KDE、数字表达—篇幅 `regplot`、`pairplot` 成对关系矩阵；原生 `st.line_chart`、`st.dataframe`；Pyecharts WordCloud DARK 主题 | Seaborn 三种图、Streamlit 原生可视化与表格、Pyecharts 主题、`render()`、自托管离线渲染 |
| 📰 文章库 | 下拉选择报道、分类/日期/指标徽标、摘要、Top 关键词、清洗后正文、可排序原文链接表、CSV 下载 | 数据清洗、分词结果回看、HTML 表格与下载按钮 |
| 🧭 方法说明 | 五步流程、来源与样本边界、指标口径、分类规则、复现命令、限制与扩展 | 报告“系统设计/测试/总结”的页面化表达 |
| 🔗 网址速析 | 输入一篇新华网公开文章网址，即抓取标题/正文，显示主题、有效字符、词元数、独立词项、数字密度，并用 ECharts 条形图和表格展示 Top 关键词词频与占比；只读分析，不改变 35 篇样本 | requests、chardet、BeautifulSoup、jieba、Counter、streamlit-echarts |

交互小部件：日期范围、主题多选、全文/关键词检索、关键词显示数量滑块、文章排序下拉、报道细读下拉、CSV 下载。用“机器人”检索时样本从 35 篇变为 9 篇，KPI、词频、主题分布同步刷新。

## 4. 系统架构

```text
app.py                       Streamlit 入口、交互控件、页面主题与结果呈现
src/
  config.py                  统一路径、来源、限速参数
  crawler.py                 requests 采集、chardet 解码、BeautifulSoup 解析、落盘
  analyzer.py                清洗、jieba、Counter、主题规则、指标、聚合表
  charts.py                  ECharts option 构造、配色、词云展示过滤
  url_analyzer.py            单篇公开文章网址校验、抓取与关键词提取
scripts/
  crawl_news.py              采集入口
  analyze_news.py            分析入口
  build_assets.py            静态词云 PNG + Pyecharts render() 离线 HTML
tests/                       pytest 自动化测试（18 项）
data/
  raw/                       news_raw.csv / news_raw.json / crawl_log.json / HTML 归档
  processed/                 news_clean.csv / word_frequency.csv / 类别·日期汇总 / JSON
  stopwords_zh.txt           通用停用词 + 新闻套话 + 本项目语料校准
assets/
  vendor/                    自托管 ECharts 与 echarts-wordcloud 运行时（网站必需）
.streamlit/config.toml       仅主题与统计关闭，不绑定云端端口
requirements.txt             已实测的运行依赖（精确版本）
requirements-dev.txt         pytest / playwright
```

以上是 GitHub 仓库跟踪的代码库结构。`reports/`、`assets/images/`、`logs/`、`.venv/` 均为本地运行或交付生成物，已写入 `.gitignore`，不在公开仓库中。`data/` 与 `assets/vendor/` 虽然包含数据或第三方脚本而非纯 `.py` 文件，但它们是网站运行、离线词云与可复现分析所必需的资源，因此保留。

## 5. 核心实现说明

### 5.1 采集与编码

- 入口列表 URL 固定在 `src/config.py`；抓取锚点后用正则限定为 `/tech/YYYYMMDD/<hex>/c.html`，去重并规范为 HTTPS；
- `chardet.detect` 检测编码，GB2312/GBK 统一映射到 GB18030；`response.content` 字节解码后用 BeautifulSoup(`lxml`) 解析；
- 正文定位 `#detail`，优先 `<p>`；图片/视频稿的段落总长不足 200 字时回退读取详情文本，保留图片说明，剔除“纠错/责任编辑”、摄影署名及 `pagebreak`；
- 原始层保存 `news_raw.csv`、`news_raw.json`、`crawl_log.json`，并把 35 篇原始 HTML 以 `wb` 写入 `data/raw/html/`，满足文本、CSV/JSON 与二进制存储练习。为保留原始快照，第 35 篇是在原 34 篇基础上于 2026-12-30 从同一公开频道补采的真实报道，出处与补采记录写入 `crawl_log.json`。

### 5.2 清洗、分词与统计口径

- **有效字符**：去除空白和标点后的中文字符、英文字母与数字数；
- **数字密度** = 数字/百分比表达次数 ÷ 有效字符 × 100%；
- **清洗**：去 URL、HTML、标点，去原标题重复段、图片来源/署名、纠错与责任编辑页脚、`pagebreak`；相同图集模板段只保留一次；
- **分词**：jieba 精确模式；自定义 40 个左右术语（如具身智能、人形机器人、脑机接口、卫星互联网、可重复使用火箭、WorkBuddy、GPT-Ada 等）；过滤单字、停用词、纯数字；拉丁缩写统一大小写并规范展示；
- **词频**：`Counter` 统计词项出现次数；同时统计文档频（覆盖多少篇）；展示性词云会再排除少量口语填充词，但统计表不修改；
- **主题**：可解释的关键词加权规则，标题命中 3 分、导语命中 1 分，取最高分；无命中归“科技社会”。这是课程级基线，不是原媒体栏目标签或严谨 ML 分类器；
- **自动摘要**：取清洗后正文首 120 字符，属于抽取式导语而非 AI 生成摘要。

### 5.3 从数据分析得到的故事

1. **AI 是样本第一议题簇**：`AI` 145 次 / 17 篇，`人工智能` 85 次 / 12 篇，`机器人` 55 次，`算力` 39 次，`大模型` 37 次；人工智能主题 10 篇，占 28.6%；
2. **词频存在“单篇放大”效应**：`脑机接口` 53 次主要来自 3 篇深度专访；`充电宝` 29 次只来自 1 篇政策报道，说明要同时看词频与覆盖篇数；
3. **篇幅长尾明显**：均值 1,183.7 字高于中位数 758.0 字；最长的智瞰 AI 专访 3,774 字，最短的图片快讯仅几十字；
4. **数字表达与篇幅中等正相关**：数字表达次数与有效字符的 Pearson r=0.572；数字密度与篇幅 r=-0.206，说明长文不一定“更数据化”，相关不等于因果；
5. **快照受频道当日结构影响**：2026-12 占 25 篇（71.4%），且频道首页还含往期推荐/专访，故结论只描述该快照。

## 6. 快速开始

本机已创建虚拟环境 `.venv`。在 PowerShell 中：

```powershell
cd 'D:\实训\软件系统开发实训'
$env:PYTHONUTF8 = '1'

# 运行已安装好的环境（推荐）
.\.venv\Scripts\python.exe -m streamlit run app.py

# 如需从头重建依赖
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

浏览器打开 `http://localhost:8501`。如果要刷新数据或重算分析：

```powershell
.\.venv\Scripts\python.exe -m scripts.crawl_news
.\.venv\Scripts\python.exe -m scripts.analyze_news
.\.venv\Scripts\python.exe -m scripts.build_assets
```

### 测试

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

本次结果：**18 passed**。`tests/test_outputs.py` 的 35 篇、41,428 字符等断言用于固定 2026-12-30 快照；`tests/test_url_analyzer.py` 验证网址白名单、关键词词频排序与空正文错误。界面冒烟测试使用本机 Chrome + Playwright：真实打开页面并点击标签页、检索“机器人”、移动滑块、验证空结果提示，页面异常数为 0，ECharts canvas、Seaborn PNG、Pyecharts iframe canvas 与原生 DataFrame 均可见。网址速析的实测文章：`https://www.news.cn/tech/20261230/3b32e78d9d714fab80114fb75ccbc221/c.html`，提取到 213 个词元、132 个独立词项，Top 关键词为“等离子体”“材料”等。

> 版本兼容经验：在 2026-12 环境中，最新 Streamlit 1.69 与 streamlit-echarts 0.7.0 的组件清单/资源接口组合运行时出现兼容问题；故项目固定为 **Streamlit 1.58.0 + streamlit-echarts 0.7.0 + Pillow 11.3.0**，并实际通过 Chrome 渲染验证。自托管 ECharts 运行时用于避免演示现场的 CDN/证书波动。`distplot()` 在 Seaborn 0.13.2 已弃用，项目以 `histplot()` 完成等价直方图教学。

## 7. Streamlit Community Cloud 公网部署（已完成）

**公网访问：https://kewen-insight.streamlit.app**  
**GitHub 仓库：https://github.com/dajdadjaowda/kewen-insight**

实际部署记录（2026-12-28）：

1. 在 GitHub 账号下创建 Public 仓库 `kewen-insight`，已将本地 `main` 分支的完整提交推送；
2. 登录 [Streamlit Community Cloud](https://share.streamlit.io/)，完成邮箱验证与 GitHub OAuth 授权；
3. 选择 **Create app → Deploy a public app from GitHub**：Repository `dajdadjaowda/kewen-insight`，Branch `main`，Main file path `app.py`，Python version 选择 **3.12**；App URL 设置为 `kewen-insight.streamlit.app`；
4. Streamlit Cloud 按 `requirements.txt` 创建独立 Linux 环境并成功运行；首次打开使用无登录 Cookie 的全新 Chrome 会话进行公网访问验证，页面完整加载，底部统计图正常绘制；
5. 公网链接已写入 README；报告与答辩 PPT 单独提交。GitHub 仓库只保留源码、运行必需数据/前端运行时、测试与说明，不包含 `.venv`、报告、PPT、截图、日志、账号令牌或 `secrets.toml`。

复现或迁移到自己的账号时：Fork/新建 Public 仓库并推送代码 → Streamlit Cloud 创建公开 app（branch `main`、main file `app.py`、Python 3.12）→ 平台自动分配 `https://<app-name>.streamlit.app`。Yunamo 自定义域名是可选增强，本项目未使用，也不影响公网访问。

**验证范围：** 本地与公网均可访问；云端为免费社区托管，长时间无人访问后可能自动休眠，首次重新打开需等待唤醒。公网自定义域名未配置，直接使用平台提供的 HTTPS 地址。

## 8. 已知限制与扩展方向

- 数据是单频道 35 篇快照（原 34 篇基础快照 + 1 篇补采），不能代表全部科技新闻；
- 频道列表中包含品牌软文/产品体验稿，可能抬高 `WorkBuddy`、`游戏`、`影像` 等词频；报告已如实披露，不将其解读为行业总体；
- 规则主题分类没有语义模型，一篇文章仅归一个主类；可扩展多标签、Embedding 聚类或大模型辅助标注；
- 词频受长专访/图集影响，故同时提供文档频与数字密度；未来可加入 TF-IDF、关键词共现网络、命名实体识别、情绪/立场分析；
- 可加入定时增量采集、正文去重、数据版本化与监控；运行时仍需遵守来源站 robots、版权与频率要求，不规避反爬访问控制。

## 9. 交付文件说明

以下教学交付物只保留在本地 `reports/` 等目录并单独提交，**不纳入 GitHub 代码仓库**：

- `reports/科技新闻热点观察平台_实训报告.docx` / `.pdf`
- `reports/科闻洞察_项目答辩.pptx`
- `reports/screenshots/`（本次真实运行截图）
- `reports/pyecharts_wordcloud.html`（离线词云）
- 本地生成的 `assets/images/wordcloud.png`、`reports/assets/architecture.png`

GitHub 仓库保留的网站运行数据：`data/processed/news_clean.csv`、`word_frequency.csv`、`analysis_summary.json`、分类/日期汇总与 `data/raw` 原始采集数据。

数据与新闻原文版权归原权利人；项目代码、分析脚本、报告与演示文稿为本课程项目成果。
