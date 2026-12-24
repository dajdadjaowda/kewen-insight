from src.crawler import (
    decode_html,
    detect_encoding,
    normalize_article_url,
    parse_article,
    parse_listing,
)


def test_parse_listing_filters_normalises_and_deduplicates():
    article = "https://www.news.cn/tech/20261224/fe2c0aa5ba7e488daa7989017e25e1aa/c.html"
    html = f"""
    <html><body>
      <a href="{article}">  一条   重要的科技新闻  </a>
      <a href="{article}#comments">重复链接不会再次收录</a>
      <a href="https://www.news.cn/tech/20261224/short.html">短</a>
      <a href="https://example.com/tech/20261224/fe2c0aa5ba7e488daa7989017e25e1aa/c.html">外站</a>
      <a href="http://www.news.cn/tech/20261223/2cdf1c983e48426dab11d5e14329a39a/c.html">OpenAI向合作伙伴开放新模型</a>
    </body></html>
    """
    items = parse_listing(html)
    assert len(items) == 2
    assert items[0]["title"] == "一条 重要的科技新闻"
    assert items[0]["url"] == article
    assert items[1]["url"].startswith("https://www.news.cn/")


def test_detect_encoding_utf8_and_gb18030():
    text = "科技新闻热点观察：人工智能与机器人。"
    utf8, confidence = detect_encoding(text.encode("utf-8"))
    assert utf8 == "utf-8" and confidence > 0.5
    gb_encoded = text.encode("gb18030")
    decoded, gb_name, _ = decode_html(gb_encoded)
    assert decoded == text
    assert gb_name in {"gb18030", "gbk", "gb2312"}


def test_parse_article_extracts_metadata_body_and_images():
    html = """
    <html><head>
      <meta name="publishdate" content="2026-12-24">
      <meta name="source" content="新华网">
    </head><body>
      <h1> 测试科技新闻标题 </h1>
      <div id="detail">
        <p>第一段：人工智能技术正在加速发展。</p>
        <p>第二段：2026年，机器人产业迎来新进展。</p>
        <img src="cover.jpg">
      </div>
    </body></html>
    """
    url = "https://www.news.cn/tech/20261224/fe2c0aa5ba7e488daa7989017e25e1aa/c.html"
    record = parse_article(html, url, crawled_at="2026-12-24T18:00:00+08:00")
    assert record["title"] == "测试科技新闻标题"
    assert record["published_date"] == "2026-12-24"
    assert record["source"] == "新华网"
    assert "人工智能技术正在加速发展" in record["body"]
    assert "机器人产业迎来新进展" in record["body"]
    assert record["cover_image"].endswith(
        "/tech/20261224/fe2c0aa5ba7e488daa7989017e25e1aa/cover.jpg"
    )
    assert record["id"] == "fe2c0aa5ba7e488daa7989017e25e1aa"
    assert record["crawl_time"] == "2026-12-24T18:00:00+08:00"


def test_photo_report_falls_back_to_captions_and_drops_footer():
    html = """
    <html><head><meta name="publishdate" content="2026-12-24"></head><body>
      <h1>月球样品亮相航展</h1>
      <div id="detail">
        <p>短导语。</p>
        <div>图片说明：月球正背面月壤同框亮相。</div>
        <div>【纠错】【责任编辑：测试编辑】</div>
      </div>
    </body></html>
    """
    record = parse_article(
        html,
        "https://www.news.cn/tech/20261224/2cdf1c983e48426dab11d5e14329a39a/c.html",
    )
    assert "月球正背面月壤同框亮相" in record["body"]
    assert "责任编辑" not in record["body"]
    assert "纠错" not in record["body"]


def test_normalize_article_url_uses_https_and_drops_query():
    raw = "http://www.news.cn/tech/20261224/fe2c0aa5ba7e488daa7989017e25e1aa/c.html?x=1#top"
    assert normalize_article_url(raw) == (
        "https://www.news.cn/tech/20261224/fe2c0aa5ba7e488daa7989017e25e1aa/c.html"
    )
