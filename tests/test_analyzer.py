from src.analyzer import (
    classify_category,
    make_summary,
    measure_text,
    prepare_body,
    remove_punctuation,
    strip_html_and_urls,
    tokenize,
)


def test_cleaning_removes_markup_urls_and_punctuation():
    text = "<p>人工智能+机器人：2026年！</p> https://example.com/a?b=1"
    plain = strip_html_and_urls(text)
    assert "<p>" not in plain and "https://" not in plain
    assert "人工智能" in plain
    cleaned = remove_punctuation(plain)
    for mark in "：！，。":
        assert mark not in cleaned
    assert "人工智能" in cleaned and "2026" in cleaned


def test_prepare_body_deduplicates_template_and_drops_byline_artifacts():
    body = "\n".join(
        [
            "原标题：这是重复的标题段",
            "第一段有效正文。",
            "pagebreak",
            "第一段有效正文。",
            "图集重复的模板导语。",
            "图集重复的模板导语。",
            "新华社记者 张三 摄",
            "图片说明：这是现场画面。",
            "【纠错】",
            "【责任编辑：李四】",
        ]
    )
    cleaned, paragraphs = prepare_body(body)
    assert cleaned.count("第一段有效正文") == 1
    assert cleaned.count("图集重复的模板导语") == 1
    assert "原标题" not in cleaned
    assert "pagebreak" not in cleaned
    assert "张三" not in cleaned
    assert "责任编辑" not in cleaned
    assert "图片说明" in cleaned
    assert len(paragraphs) == 3


def test_tokenize_filters_stopwords_single_chars_and_keeps_custom_terms():
    tokens = tokenize("人工智能 的 机器人 与 AI 大模型。测试", stopwords={"的", "与", "测试"})
    assert "人工智能" in tokens
    assert "机器人" in tokens
    assert "AI" in tokens
    assert "大模型" in tokens
    assert "的" not in tokens and "与" not in tokens and "测试" not in tokens
    assert all(len(token) >= 2 for token in tokens)


def test_category_rules_are_transparent_and_predictable():
    assert classify_category("我国生成式人工智能用户规模达7.11亿人") == "人工智能"
    assert classify_category("我国成功发射卫星互联网低轨31组卫星") == "航空航天"
    assert classify_category("北京人形中试平台实现“机器人造机器人”") == "机器人与智能制造"
    assert classify_category("6G将让机器人更丝滑") == "通信与互联网"
    assert classify_category("新国标充电宝上飞机将留合理过渡期") == "消费电子"
    assert classify_category("工业和信息化部：强化标准供给") == "产业政策与经济"
    assert classify_category("这束光比太阳亮万亿倍", "国家重大科技基础设施高能同步辐射光源") == "前沿科研"
    assert classify_category("周末生活随记") == "科技社会"


def test_measure_text_returns_consistent_descriptive_metrics():
    body = "人工智能发展很快。\n2026年增长20%。"
    paragraphs = body.splitlines()
    metrics = measure_text(body, paragraphs)
    assert metrics["paragraph_count"] == 2
    assert metrics["sentence_count"] == 2
    assert metrics["number_count"] == 2
    assert metrics["char_count"] > 0
    assert metrics["data_density"] == round(2 / metrics["char_count"] * 100, 2)
    assert metrics["avg_sentence_length"] == round(metrics["char_count"] / 2, 1)
    assert metrics["avg_paragraph_length"] == round(metrics["char_count"] / 2, 1)


def test_summary_is_trimmed_with_ellipsis():
    summary = make_summary(["科技" * 100], limit=20)
    assert len(summary) == 21
    assert summary.endswith("…")
    assert make_summary(["短摘要"]) == "短摘要"
