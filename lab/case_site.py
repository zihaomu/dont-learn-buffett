"""Static, evidence-backed reading and decision practice site."""
from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import math
import shutil
from pathlib import Path

from markdown_it import MarkdownIt

from case_data import READY, ROOT, load_content
from discovery_data import load_discovery, local_source_path
from research_data import load_research, YEAR_STATUSES
import stock_decisions as stocks

MD = MarkdownIt("commonmark", {"html": False}).enable("table")
E = html.escape
REPO = "https://github.com/zihaomu/dont-learn-buffett"
TESCO = "2014-tesco-reassessment"
REPLAY = "cases/tesco-replay.html"


def shell(title: str, body: str, prefix: str = "", script: bool = False) -> str:
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} · Don't Learn Buffett</title>
<meta name="description" content="从股东信与同期资料出发，回到决策当时，辨别可以学习的方法与不能照搬的条件。">
<link rel="stylesheet" href="{prefix}assets/site.css"></head><body>
<a class="skip" href="#main">跳到正文</a>
<header class="topbar"><a class="brand" href="{prefix}index.html"><i>DLB</i>Don't Learn Buffett</a>
<nav aria-label="主导航"><a href="{prefix}index.html#cases">案例</a><a href="{prefix}trades.html">股东信与买卖</a><a href="{prefix}research.html">决策地图</a><a href="{prefix}years.html">年份</a><a href="{prefix}sources.html">资料</a><a href="{prefix}method.html">方法</a></nav></header>
<main id="main">{body}</main>
<footer>以股东信提出问题，以历史材料检验判断。资料范围：1957—2024。<br>
<a href="{prefix}method.html">研究方法与边界</a> · <a href="{prefix}performance.html">历史收益的口径</a> · <a href="{REPO}">项目源码</a></footer>
{f'<script src="{prefix}assets/case.js" defer></script>' if script else ''}
</body></html>'''


def refs(ids: list[str]) -> str:
    return " ".join(f'<a href="#evidence-{E(i)}">{E(i)}</a>' for i in ids)


def case_cards(cases: list[dict], prefix: str = "") -> str:
    return "".join(f'''<article class="case-card"><div class="year">{c['primary_year']}</div><div>
<p class="eyebrow">{E(' / '.join(c['tags']))}</p><h3>{E(c['title'])}</h3><p>{E(c['summary'])}</p>
<span class="meta">约 {c['reading_minutes']} 分钟 · 原文已核对 · 独立试读待完成</span></div>
<div class="actions"><a class="button" href="{prefix}cases/{c['case_id']}.html">进入决策现场 →</a>
<a class="button secondary" href="{prefix}cases/{c['case_id']}-review.html">直接阅读复盘</a></div></article>''' for c in cases)


def index_page(cases: list[dict], discovery: dict | None = None, stock_data=None) -> str:
    count = len(cases)
    discovery = discovery if discovery is not None else load_discovery({c["case_id"] for c in cases})
    reading = discovery["reading"]
    stock_entry = f'''<section class="trade-entry"><div><strong>股东信里的买入与卖出</strong>
<p>从 {len(stock_data["letters"])} 封信追踪 {len(stock_data["trades"])} 条记录。按公司、交易年或信件年度查找，含后续结果。</p></div>
<a href="trades.html">查看买卖记录 →</a></section>''' if stock_data else ""
    expansion = f'''<section class="discovery-entry" aria-label="更多决策与深读"><div class="queue">
<article><p class="eyebrow">决策地图 · {len(discovery['topics'])} 项待深入选题</p><h2>还有哪些决定值得研究？</h2><p>Dexter 的换股代价、GEICO 的危机投资、USAir 的优先股……每项列出原信位置、当时的取舍和仍缺的史料。</p><a class="button" href="research.html">查看全部决策点 →</a></article>
<article><p class="eyebrow">跨案例深读 · 现可阅读</p><h2>{E(reading['title'])}</h2><p>{E(reading['summary'])}</p><a class="button secondary" href="readings/{reading['id']}.html">阅读对照文章 →</a><p class="meta">含后续结果，非事前练习。</p></article>
</div></section>'''
    return shell("回到历史现场，形成自己的判断", f'''
<section class="hero"><div><p class="eyebrow">历史决策练习 &nbsp; / &nbsp; 公开试读版</p>
<h1>先回到当时，<br>再决定学什么。</h1>
<p class="lede">先读当年的新闻与公告，写下什么会让你改主意。等新证据出现，再翻开巴菲特的股东信。</p>
<p class="hero-links"><a href="#cases">浏览 {count} 个案例 ↓</a><a href="method.html">我们怎样核对史料</a></p></div>
<article class="dispatch">
<div class="dispatch-head"><span>两次公告之间</span><time datetime="2014-09-22">22 SEP 2014</time></div>
<h2>Tesco 更正了利润预期。<br>你愿意再等一个月吗？</h2>
<p>你已经持有这家英国零售商的股票。公司承诺下月更新调查进展，眼下还说不清影响有多大。</p>
<div class="dispatch-links"><a class="button" href="{REPLAY}">开始 Tesco 分步练习 →</a>
<a href="cases/{TESCO}-review.html">直接读复盘，含结局</a></div>
</article></section>
{stock_entry}
<section id="cases"><div class="section-head"><h2>完整案例</h2><span class="meta">不以猜中 Buffett 的选择评分</span></div>{case_cards(cases)}</section>
<p class="meta">Tesco 分步练习和完整案例共用同一段历史。原文已按标注范围核对，独立人工审阅和目标读者试读仍待完成。</p>
{expansion}
<section><div class="section-head"><h2>这次阅读会留下什么</h2></div><div class="reading-path">
<div><strong>01</strong><h3>当时能知道什么</h3><p>给每条信息标明日期，保留未知。后来披露的解释，放到后来再读。</p></div>
<div><strong>02</strong><h3>你的依据是什么</h3><p>一个选择、一项主要风险，以及会让你改变主意的新证据。</p></div>
<div><strong>03</strong><h3>换个条件，再想一次</h3><p>把特殊条款或资金条件拿掉，看看原来的判断还能成立多少。</p></div></div>
<p><a href="years.html">浏览 1957—2024 年资料索引 →</a></p></section>''')


def discovery_source_links(sources: list[dict]) -> str:
    links = []
    for source in sources:
        url = source.get("url") or f'data/discovery-primary/{Path(source["local_path"]).name}#page={source["page"]}'
        links.append(f'<li><a href="{E(url)}">{E(source["title"])}</a> · {E(source["locator"])}</li>')
    return '<ul class="source-locators">' + ''.join(links) + '</ul>'


def research_page(cases: list[dict], discovery: dict, stock_data=None) -> str:
    topics = discovery["topics"]
    reading = discovery["reading"]
    promoted = ''.join(f'''<article class="reading-feature" id="{item['id']}" data-promoted-case="{item['case_id']}"><p class="eyebrow">从选题进入完整练习</p><h2>{E(item['title'])}</h2><p>{E(item['boundary'])}</p><div class="actions"><a class="button" href="cases/{item['case_id']}.html">进入决策练习 →</a><a href="cases/{item['case_id']}-review.html">直接阅读复盘（含结果）</a></div></article>''' for item in discovery.get("promoted", []))
    groups = []
    group_names = {1: "优先展开：退出、承认错误与危机判断", 2: "继续扩展：买价、融资、治理与退出成本", 3: "后续研究：控制权、团队与自身资本配置"}
    for priority, label in group_names.items():
        selected = [t for t in topics if t["priority"] == priority]
        cards = []
        for t in selected:
            cards.append(f'''<article class="discovery-card" id="{t['id']}" data-topic-id="{t['id']}">
<p class="eyebrow">{E(t['period'])} / {E(t['theme'])}</p><h3>{E(t['title'])}</h3>
<p class="meta">原信已定位 · 待补历史材料 · 不是完整练习</p>
<p><b>已定位的记录：</b>{E(t['record'])}</p><p><b>真正的取舍：</b>{E(t['tension'])}</p>
<p><b>值得研究的学习问题：</b>{E(t['learn'])}</p>
{stocks.backlinks(stock_data, 'topic', t['id'])}
<details><summary>查看来源与研究缺口</summary>{discovery_source_links(t['sources'])}<p><b>还缺什么：</b>{E(t['gaps'])}</p></details></article>''')
        groups.append(f'<section id="priority-{priority}"><div class="section-head"><h2>{E(label)}</h2><span class="meta">{len(selected)} 项候选</span></div><div class="discovery-grid">{"".join(cards)}</div></section>')
    chains = []
    for chain in discovery["deepening"]:
        steps = ''.join(f'<li>{E(step)}</li>' for step in chain["steps"])
        chains.append(f'''<article class="discovery-card"><h3>{E(chain['title'])}</h3><ol>{steps}</ol>
<p class="meta">{E(chain['boundary'])}</p><a href="cases/{chain['case_id']}-review.html">阅读已有复盘（含结果） →</a></article>''')
    return shell("决策地图：更多问题，更深研究", f'''<header class="case-heading"><p class="eyebrow">Decision research map</p>
<h1>一笔投资，<br>往往不止一个决定。</h1><p class="lede">把买入之后的持有、追加、退出与责任也纳入研究。既寻找值得学习的判断，也检查失效的假设和不能照搬的条件。</p></header>
<div class="research-counts"><span><strong>{len(cases)}</strong> 个完整练习</span><span><strong>{len(topics)}</strong> 项待深入选题</span><span><strong>1</strong> 篇对照深读</span></div>
<p><a href="trades.html">只看股票买卖与对应股东信 →</a></p>
<aside class="notice">这不是 {len(cases) + len(topics)} 个完成案例。下方新选题仅按标注范围核对了所列材料，尚缺同期背景、反证或事前信息包。此页包含行动与后续结果；若想先练习，请从<a href="index.html#cases">完整案例</a>进入。</aside>
{promoted}<section class="reading-feature"><p class="eyebrow">现在可以继续读</p><h2>{E(reading['title'])}</h2><p>{E(reading['summary'])}</p><a class="button" href="readings/{reading['id']}.html">打开深读文章 →</a></section>
<nav class="stepnav" aria-label="地图章节"><a href="#priority-1">优先选题</a><a href="#priority-2">继续扩展</a><a href="#priority-3">后续研究</a><a href="#decision-chains">已有案例，继续深挖</a><a href="years.html#coverage">逐年筛查进度</a></nav>
{''.join(groups)}<section id="decision-chains"><div class="section-head"><h2>把已有案例拆成决策链</h2></div><p>以下是深化方向，不把一个案例拆成标题后重复计数。</p><div class="discovery-grid">{''.join(chains)}</div></section>
<p class="footnote">核读与整理：{E(discovery['updated_at'])} · Codex；独立人工审阅未完成。回顾性信件不能直接充当早年已公开信息。本地 PDF 可能为汇编或不完整副本，只使用注明段落。<a href="data/discovery.json">下载选题、出处与缺口清单</a>。</p>''')


def reading_page(discovery: dict) -> str:
    reading = discovery["reading"]
    article = (ROOT / reading["path"]).read_text()
    for source in reading["sources"]:
        if source.get("local_path"):
            article = article.replace(f'../../{source["local_path"]}', f'../data/discovery-primary/{Path(source["local_path"]).name}')
    return shell(reading["title"], f'''<header class="case-heading"><p class="eyebrow">Comparative reading / 事后对照</p><h1>{E(reading['title'])}</h1><p class="lede">{E(reading['summary'])}</p></header>
<div class="reading prose">{MD.render(article)}<p><a href="../cases/1973-washington-post-review.html">继续阅读 Washington Post 完整复盘（含结果）</a></p><p><a href="../cases/2014-tesco-reassessment.html">进入 Tesco 完整决策练习</a> · <a href="../research.html#2013-tesco-delayed-exit">查看 Tesco 的研究边界</a> · <a href="../research.html">返回决策地图</a></p></div>''', "../")


def source_copy_links(source: dict, prefix: str = "") -> str:
    links = []
    if source.get("local_path"):
        links.append(f'<a href="{prefix}data/primary/{E(Path(source["local_path"]).name)}">仓库 PDF 副本</a>')
    if source.get("alternative_url"):
        links.append(f'<a href="{E(source["alternative_url"])}">备用原件入口</a>')
    return ' · '.join(links)


def evidence_html(case: dict, sources: dict, prefix: str) -> str:
    chunks = []
    labels = {"public": "截点前公开", "reconstructed": "教学重建依据", "retrospective": "复盘资料"}
    for item in case["evidence"]:
        source = sources[item["source_id"]]
        copies = source_copy_links(source, prefix)
        local = f' · {copies}' if copies else ''
        chunks.append(f'''<details id="evidence-{E(item['evidence_id'])}"><summary><span class="id">{E(item['evidence_id'])}</span>{E(item['statement'])}</summary>
<p>{E(labels[item['availability']])} · {E(item['nature'])} · 置信度 {E(item['confidence'])}</p>
<p><a href="{E(source['url'])}">{E(source['title'])}</a>{local}<br>{E(item['locator'])}</p>
<p>文档日期：{E(source.get('document_date') or '未确认')}；公开日期：{E(source.get('public_at') or '未确认')}；访问：{E(source['accessed_at'])}</p>
<p>使用边界：{E(item['boundary'])}</p><p class="meta">来源局限：{E(source['limitations'])}</p></details>''')
    return '<div class="evidence-list">' + "".join(chunks) + '</div>'


def review_html(case: dict, sources: dict, prefix: str, standalone: bool = False, stock_data=None) -> str:
    review_note = (f"内容核对：{E(case['review']['date'])} · {E(case['review']['reviewer'])}；独立人工审阅与试读状态见上方边界说明。"
                   if case['status'] in READY else "草稿：尚无内容审核回执；独立审阅与读者试读均未完成。")
    timelines = "".join(f'<article><time>{E(o["date"])}</time><h3>{E(o["title"])}</h3><p>{E(o["text"])} {refs(o["evidence_ids"])}</p></article>' for o in case["outcomes"])
    lessons = "".join(f'''<article class="lesson"><h3>{E(l['method'])}</h3><p><b>适用条件：</b>{E(l['conditions'])}</p>
<p><b>容易误用：</b>{E(l['misuse'])}</p><p><b>重新判断的信号：</b>{E(l['invalidation'])}</p><p>{refs(l['evidence_ids'])}</p></article>''' for l in case["lessons"])
    limits = "".join(f'<li>{E(v)}</li>' for v in case["limitations"])
    rubric = "".join(f'<li>{E(v)}</li>' for v in case["transfer"]["rubric"])
    transfer = f'''<section id="transfer"><h2>换一个条件，再做一次判断</h2><p>{E(case['transfer']['prompt'])}</p>
<form id="transfer-form" data-case="{E(case['case_id'])}"><label class="field"><span>你的新判断，以及改变的理由</span><textarea name="transfer" required maxlength="3000"></textarea></label>
<div class="actions"><button class="primary" type="submit">写好后，查看复盘提示</button>
<button type="button" class="secondary" id="clear-transfer">清除这道题的回答</button></div>
<p class="meta" id="transfer-status" role="status">查看提示时将回答保存在本机浏览器。</p></form>
<div id="transfer-feedback" class="feedback" hidden><h3>对照你的理由</h3><ul>{rubric}</ul></div>
<noscript><div class="feedback"><h3>复盘提示</h3><ul>{rubric}</ul></div></noscript></section>'''
    return f'''<section id="review" {'class="reveal-heading" hidden' if not standalone else ''}>
<p class="eyebrow">After the decision · 现在展开后来</p><h2 id="review-title" tabindex="-1">行动、结果，以及判断的边界</h2>
<p id="choice-reflection" class="feedback" hidden></p><p>{E(case['actual_action']['text'])} {refs(case['actual_action']['evidence_ids'])}</p>
{stocks.backlinks(stock_data, 'case', case['case_id'], prefix)}
<div class="prose">{MD.render(case['article'])}</div><h2>把时间重新展开</h2><div class="timeline">{timelines}</div>
<h2>可以带走的方法</h2>{lessons}{transfer}<h2>证据与原文</h2><p class="meta">每条引用说明了它能证明什么，以及不能证明什么。点击展开原文出处。</p>
{evidence_html(case, sources, prefix)}<h2>这个案例还不能回答什么</h2><ul>{limits}</ul>
<p class="footnote">{review_note}</p></section>'''


def case_page(case: dict, sources: dict, standalone: bool = False, stock_data=None) -> str:
    prefix = "../"
    heading = f'''<header class="case-heading"><p class="eyebrow">Case file / {case['primary_year']} / {E(' · '.join(case['tags']))}</p>
<h1>{E(case['title'])}</h1><p class="lede">{E(case['subtitle'])}</p><span class="meta">约 {case['reading_minutes']} 分钟 · {len(case['evidence'])} 条可追溯证据</span></header>'''
    if case['status'] not in READY:
        heading = '<aside class="notice" data-draft-notice><b>草稿预览 · 未审核</b><p>仅供本地核对，不计完整练习。独立审阅与读者试读均未完成。</p></aside>' + heading
    if standalone:
        body = f'''{heading}<div class="reading"><p class="review-direct-note">你正在直接阅读复盘，下面包含实际行动与后续结果。<a href="{case['case_id']}.html">返回决策练习</a></p>{review_html(case, sources, prefix, True, stock_data)}</div>'''
        return shell(case["title"] + " · 复盘", body, prefix, True)
    if case["case_id"] == TESCO:
        heading += '<p><a href="tesco-replay.html">试试分步练习 · 等下一次公告到了，重看你的判断 →</a></p>'
    cards = []
    for info in case["information"]:
        kind = "当时公开的信息" if info["kind"] == "public" else "教学重建 · 情境资料"
        cls = "reconstruction" if info["kind"] == "reconstruction" else ""
        cards.append(f'<article class="info-card {cls}"><span class="info-kind">{kind}</span><h3>{E(info["title"])}</h3><p>{E(info["text"])}</p><span class="meta">依据 {E("、".join(info["evidence_ids"]))} · 原文在复盘层展开</span></article>')
    options = "".join(f'''<label class="option"><input type="radio" name="choice" value="{E(o['id'])}" required><span class="label">{E(o['label'])}</span></label>''' for o in case["options"])
    hints = "".join(f'''<article><h3>{E(o['label'])}</h3><p>{E(o['reason'])}</p><p class="cost">代价是{E(o['cost'])}</p></article>''' for o in case["options"])
    fields = "".join(f'<label class="field"><span>{label}</span><textarea name="{name}" required maxlength="3000" placeholder="{placeholder}"></textarea></label>' for name, label, placeholder in [
        ("reason", "支持这个选择的主要依据", "哪条信息最影响你的判断？"), ("risk", "你最担心的风险", "如果判断错了，什么最可能造成损失？"), ("change", "什么会让你改变决定", "写一个可观察的新事实或条件变化。")])
    feedback = json.dumps({o["id"]: {"label": o["label"], "reflection": o["reflection"]} for o in case["options"]}, ensure_ascii=False).replace("<", "\\u003c")
    constraints = "".join(f'<li>{E(s)}</li>' for s in case["constraints"])
    body = f'''<div data-case-id="{case['case_id']}">{heading}
<nav class="stepnav" aria-label="阅读步骤"><a href="#scene">01 · 回到现场</a><a href="#judgment">02 · 留下判断</a><span>03 · 主动展开复盘</span></nav>
<section class="reading" id="scene"><p class="eyebrow">{E(case['cutoff_label'])}</p><h2>先把自己放在这个位置</h2><p>{E(case['scene'])}</p>
<p><strong>你的角色：</strong>{E(case['role'])}</p><aside class="notice"><p>{E(case['reconstruction_notice'])}</p></aside></section>
<div class="information">{''.join(cards)}</div><div class="reading"><section class="constraint"><h3>执行条件与未知</h3><ul>{constraints}</ul></section>
<section id="judgment"><h2>轮到你来判断</h2><p>{E(case['question'])}</p>
<details class="hints"><summary>需要提示？展开比较各选项的理由与代价</summary>{hints}</details>
<form id="decision-form"><fieldset><legend>你的行动</legend>{options}</fieldset>{fields}
<div class="actions"><button class="primary" type="submit">保存我的判断</button><button class="secondary" id="clear-judgment" type="button">清除本机记录</button></div></form>
<p id="save-status" class="save-status" role="status" aria-live="polite">判断只保存在这台设备的浏览器中，不上传。</p><div id="saved-summary" class="saved-summary" hidden></div>
<div class="actions"><button class="primary" id="reveal-button" type="button" disabled>展开行动与复盘 →</button><button class="secondary" id="direct-review" type="button">跳过练习，直接阅读</button></div>
<noscript><p class="nojs">练习保存需要 JavaScript。你仍可阅读上方信息，并<a href="{case['case_id']}-review.html">进入完整静态复盘</a>。</p></noscript></section>
{review_html(case, sources, prefix, stock_data=stock_data)}</div><script type="application/json" id="option-feedback">{feedback}</script></div>'''
    return shell(case["title"], body, prefix, True)


def year_page(year: int, cases: list[dict], events: list[dict], inventory: dict, discovery: dict | None = None, research: dict | None = None, stock_data=None) -> str:
    current = [c for c in cases if int(c["decision_cutoff"][:4]) == year]
    related = [c for c in cases if year in c["years"] and c not in current]
    topics = [e for e in events if int(e["year"]) == year]
    topic_text = "".join(f'<li>{E(e["title"])}：旧选题，具体主张尚待重新复核。</li>' for e in topics)
    discovered = [t for t in [*(discovery or {}).get("topics", []), *(discovery or {}).get("promoted", [])] if year in t["years"]]
    discovery_links = ''.join(f'<li><a href="../research.html#{t["id"]}">{E(t["title"])}</a> · {"已形成案例，研究边界见地图" if t.get("case_id") else "原信已定位，尚非完整案例"}</li>' for t in discovered)
    record = inventory.get(str(year), {})
    warning = ""
    if record.get("completeness_status") == "truncated":
        warning = f'<aside class="notice">副本不完整：{E(record["completeness_note"])} <a href="{E(record["original_url"])}">查看官方完整网页</a>。</aside>'
    elif record.get("completeness_status") in {"version_conflict", "incomplete_copy"}:
        warning = f'<aside class="notice" data-version-warning="{E(record["completeness_status"])}">副本存在版本问题：{E(record["completeness_note"])} <a href="{E(record["original_url"])}">查看年报扫描对应页</a>。扫描为第三方转载，实际核读范围见下方记录。</aside>'
    scan = ""
    if research:
        row = next(r for r in research["years"] if r["year"] == year)
        readings = [r for r in research["readings"] if r["id"] in row["reading_ids"]]
        reading_items = ''.join(f'<li><a href="../data/discovery-primary/{Path(r["local_path"]).name}#page={r["pages"][0]}">{E(Path(r["local_path"]).name)} · PDF {r["pages"][0]}—{r["pages"][1]}</a>：{E(r["scope"])}<br><span class="meta">文档日期：{E(r.get("document_date") or "未确认")}；首次公开：{E(r.get("public_at") or "未确认")}。{E(r["limitations"])}</span></li>' for r in readings)
        gaps = ''.join(f'<li>{E(g)}</li>' for g in row['gaps'])
        scan = f'<section class="year-scan" data-scan-status="{row["scan_status"]}"><h2>这一年的研究到哪里了</h2><p>{E(YEAR_STATUSES[row["scan_status"]])}。当年独立截点练习 {len(current)} 篇；其他年份关联 {len(related)} 篇；相关候选 {len(row["topic_ids"])} 项；未定型线索 {len(row["unresolved_ids"])} 项。</p><p>下一步：{E(row["next_step"])}</p>{"<ul>" + reading_items + "</ul>" if readings else "<p class=\"meta\">已有案例和候选沿用其原文定位，不代表本轮已完成全年筛查。</p>"}{"<h3>资料缺口</h3><ul>" + gaps + "</ul>" if gaps else ""}<p><a href="../years.html#coverage">查看全部年份台账</a> · <a href="../data/year-research.json">下载可核对的研究记录</a></p></section>'
    return shell(f"{year} 年资料索引", f'''<p class="eyebrow">Archive / {year}</p><h1>{year} 年资料索引</h1>
<p>年份帮助定位材料。一年可能有多个决定，一项决定也可能持续多年。</p>
{stocks.year_links(stock_data, year)}
<section data-cutoff-cases="{len(current)}"><h2>当年独立截点的练习</h2>{case_cards(current, '../') if current else '<div class="notice">这一年尚无独立截点的完整练习。相关案例和研究线索另列，不用年代概述自动生成答案。</div>'}</section>
{('<section data-related-cases="' + str(len(related)) + '"><h2>其他年份的相关案例</h2><p class="meta">包含本年的背景或后续阶段，不计为本年新增练习。</p>' + case_cards(related, '../') + '</section>') if related else ''}
<div class="reading"><h2>原始资料</h2><p><a href="{REPO}/blob/main/raw_data/primary/warren_buffett_letters/{year}.pdf">{year} 年文件副本</a> · <a href="../sources.html">出处与核验状态</a></p>
{warning}
<p class="meta">文件名表示档案索引年份，不一定是公开年份；早期文件可能包含多封信。身份与日期仍按审计队列逐份核对。</p>
{scan}
{f'<h2>新挖掘的决策问题</h2><ul>{discovery_links}</ul>' if discovery_links else ''}
{f'<h2>旧版研究选题</h2><ul>{topic_text}</ul>' if topic_text else ''}<p><a href="../years.html">← 返回全部年份</a></p></div>''', "../")


def years_page(cases: list[dict], research: dict | None = None, stock_data=None) -> str:
    covered = {int(c["decision_cutoff"][:4]) for c in cases}
    links = "".join(f'<a class="{"available" if y in covered else "pending"}" href="decisions/{y}.html" aria-label="{y} 年，{"有独立截点练习" if y in covered else "资料索引，独立练习待研究"}">{y}</a>' for y in range(1957, 2025))
    coverage = ""
    if research:
        counts = research['counts']
        complete = sum(n for status, n in counts['year_statuses'].items() if status.startswith('scanned_'))
        rows = ''.join(f'<tr data-research-year="{r["year"]}"><th scope="row"><a href="decisions/{r["year"]}.html">{r["year"]}</a></th><td>{E(YEAR_STATUSES[r["scan_status"]])}</td><td>{len(r["cutoff_case_ids"])} / {len(r["related_case_ids"])}</td><td>{len(r["topic_ids"])}</td></tr>' for r in research['years'])
        coverage = f'<section id="coverage"><h2>逐年筛查台账</h2><p>{counts["cases"]} 篇完整练习 · {counts["topics"]} 项原文已定位候选 · {counts["unresolved"]} 项未定型线索。已完成约定范围年度筛查 {complete} / 68；局部核读不等于整年扫完。</p><p class="meta">候选可关联多个年份，下表不能相加得到独立候选总数。独立练习按题目截点统计，跨年背景不重复计数。</p><div class="table-scroll"><table><thead><tr><th>年份</th><th>年度筛查</th><th>独立 / 关联练习</th><th>相关候选</th></tr></thead><tbody>{rows}</tbody></table></div><p><a href="data/year-research.json">下载逐年研究记录</a></p></section>'
    letter_index = ""
    if stock_data:
        letters = "".join(f'<a href="trades.html?letter={y}">{y} 年信</a>' for y in sorted(stock_data["letters"], reverse=True))
        letter_index = f'<h2>按股东信查买卖</h2><p>以下只列已关联交易的信件，含后续结果。也可<a href="trades.html">按公司或交易年份查找</a>。</p><div class="stock-directory">{letters}</div>'
    return shell("年份与研究进度", f'<p class="eyebrow">Research archive</p><h1>年份是入口，决策才是主线。</h1><p>深绿色年份有独立截点的练习；其他年份提供关联案例、候选或资料入口。没有证据的年份保持空白。</p><div class="year-grid">{links}</div>{letter_index}{coverage}<p><a href="performance.html">查看历史收益的口径 →</a></p>')


def sources_page(cases: list[dict], sources: dict, inventory: list[dict], stock_data=None) -> str:
    used = {e["source_id"] for c in cases for e in c["evidence"]}
    def trades_for(source):
        year = Path(source.get("local_path") or "").stem
        if stock_data and source["type"] == "shareholder_letter" and year in stock_data["letters"]:
            return f'<p><a href="trades.html?letter={year}">查看 {year} 年信提到的股票买卖 →</a></p>'
        return ""
    truncated = [r for r in inventory if r.get('completeness_status') == 'truncated']
    truncated_links = '、'.join(
        f'<a data-truncated-source="{E(r["document_id"])}" href="decisions/{int(r["filename_year"])}.html">{E(r["document_id"])}</a>'
        for r in truncated
    )
    completeness_notice = (
        f'<p>已确认 {truncated_links} 的本地副本存在截断。原件保留用于追溯，相关年份页提供官方完整网页；不将这些副本标为完整信件。</p>'
        if truncated else ''
    )
    version_issues = [r for r in inventory if r.get('completeness_status') in {'version_conflict', 'incomplete_copy'}]
    if version_issues:
        issue_items = ''.join(
            f'<li><a data-version-source="{E(r["document_id"])}" href="decisions/{int(r["filename_year"])}.html">{E(r["document_id"])}</a>：{E(r["completeness_note"])}</li>'
            for r in version_issues
        )
        completeness_notice += f'<aside class="notice"><h2>已知转录差异与漏句</h2><p>署名和末页齐全也不保证正文没有遗漏。以下副本保留原字节，年份页提供对照原页：</p><ul>{issue_items}</ul></aside>'
    items = "".join(f'''<article id="source-{E(s['source_id'])}"><span class="meta">{E(s['type'])} · {E(s['author'])}</span>
<h3><a href="{E(s['url'])}">{E(s['title'])}</a></h3><p>文档日期：{E(s.get('document_date') or '未确认')} · 公开日期：{E(s.get('public_at') or '未确认')} · 获取：{E(s['accessed_at'])}</p>
{f'<p>{source_copy_links(s)}</p>' if source_copy_links(s) else ''}
{trades_for(s)}<p>{E(s['read_scope'])}</p><p class="meta">{E(s['limitations'])}</p></article>''' for sid, s in sources.items() if sid in used)
    return shell("资料与证据", f'''<div class="reading"><p class="eyebrow">Sources & evidence</p><h1>每个判断，都应当能追到出处。</h1>
<p>股东信是研究的起点。公司公告用于核对交易，政策文件说明当时规则，同期报道帮助检视不同解释。不同网站转载同一公告，只算一条来源链。</p>
<p><a href="trades.html">按股东信、公司和交易年份查买卖原文 →</a></p>
<aside class="notice">当前档案有 {len(inventory)} 份信件 PDF。文件存在不代表已经逐条核验；作者、落款、公开日期和原始版本仍在逐份审计。</aside>
{completeness_notice}
<p><a href="data/letter_inventory.json">下载逐份档案元数据与核验状态</a> · <a href="{REPO}/tree/main/raw_data/primary/warren_buffett_letters">原始 PDF 档案</a></p>
<h2>案例使用的来源</h2><div class="source-index">{items}</div><h2>如何定位一个主张</h2><p>在案例复盘中点击 E 编号，展开具体段落、PDF 页码、事实性质及使用边界。文档日期未知时保留未知，不以文件名填补。</p></div>''')


def performance_page(rows: list[dict], early_report: dict) -> str:
    later = [r for r in rows if int(r["year"]) >= 1965]
    series = [(1964, 1.0, 1.0)]
    brk = sp = 1.0
    for row in later:
        brk *= 1 + float(row["buffett_return_pct"]) / 100
        sp *= 1 + float(row["sp500_total_return_from_berkshire_pct"]) / 100
        series.append((int(row["year"]), brk, sp))
    width, height = 1000, 390
    def x(year): return 68 + (year - 1964) / 60 * 880
    def y(value): return 330 - math.log10(value) / 5 * 290
    paths = []
    for col, color in ((1, "#244e43"), (2, "#9a4b32")):
        points = " ".join(f"{x(r[0]):.2f},{y(r[col]):.2f}" for r in series)
        paths.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.5"/>')
    axes = "".join(f'<line x1="68" x2="948" y1="{y(v)}" y2="{y(v)}" stroke="#d8dcd2"/><text x="12" y="{y(v)+4}">{v:,}×</text>' for v in [1, 10, 100, 1000, 10000, 100000])
    axes += "".join(f'<text x="{x(yr)}" y="357" text-anchor="middle">{yr}</text>' for yr in [1964, 1980, 2000, 2024])
    body_rows = "".join(f'<tr><th scope="row">{r["year"]}</th><td>{float(r["buffett_return_pct"]):.1f}%</td><td>{float(r["sp500_total_return_from_berkshire_pct"]):.1f}%</td></tr>' for r in later)
    early_rows = "".join(f'<tr><th scope="row">{r["year"]}</th><td>{r["partnership_before_allocation_pct"]:.1f}%</td><td>{r["limited_partner_result_pct"]:.1f}%</td><td>{r["dow_with_dividends_pct"]:.1f}%</td></tr>' for r in early_report["rows"])
    early_notes = "".join(f'<li>{E(note)}</li>' for note in early_report["notes"])
    return shell("历史收益与比较口径", f'''<p class="eyebrow">Historical outcomes / 1965—2024</p><h1>结果是复盘的一部分。</h1>
<p class="lede">先说明比较的是什么，再看曲线。这里的整体业绩不用于证明某项交易当时一定正确。</p>
<div class="notice">两条线均按原表起点归一为 1（图中标为 1964 基期）。Berkshire 使用每股市值变化，S&amp;P 500 使用含股息总回报；纵轴为对数倍数。原表有早期非自然年区间，见下方说明。</div>
<svg class="performance" viewBox="0 0 {width} {height}" role="img" aria-labelledby="chart-title chart-desc"><title id="chart-title">1965—2024 年同起点累计表现</title><desc id="chart-desc">Berkshire 期末约 {brk:,.2f} 倍；S&amp;P 500 含股息约 {sp:,.2f} 倍。完整年度数值见下表。</desc>{axes}{''.join(paths)}</svg>
<p><span style="color:#244e43">● Berkshire 每股市值：{brk:,.2f}×</span>　<span style="color:#9a4b32">● S&amp;P 500 含股息：{sp:,.2f}×</span></p>
<p class="meta">来自仓库已保存的 <a href="https://www.berkshirehathaway.com/2024ar/2024ar.pdf#page=18">2024 年年报</a>，PDF 第 18—19 页／印刷页 14—15。原表注释：1965、1966 为截至 9 月 30 日的年度，1967 为截至 12 月 31 日的 15 个月，其余为自然年。使用已四舍五入的逐期回报连乘，可能与官方累计表有细小差异。名义美元口径，未调整读者个人费用与税收。</p>
<details><summary>展开 1965—2024 年逐年数据</summary><div class="table-scroll"><table><thead><tr><th>年份</th><th>Berkshire 每股市值</th><th>S&amp;P 500 含股息</th></tr></thead><tbody>{body_rows}</tbody></table></div></details>
<div class="reading"><h2>早期合伙企业，单独看</h2><p>1957—1964 年将分配前、有限合伙人结果和信中含股息的 Dow 基准分列。它们与后来 Berkshire 每股市值属于不同主体和口径，不把两段拼成一款可连续购买的投资产品。</p>
<div class="table-scroll"><table><thead><tr><th>年份</th><th>合伙企业分配前</th><th>有限合伙人结果</th><th>Dow 含股息</th></tr></thead><tbody>{early_rows}</tbody></table></div>
<p class="meta">来源：<a href="data/primary/1964.pdf#page=1">1965 年 1 月 18 日合伙人信</a>，PDF 第 1 页／汇编印刷页 67。文件名为 1964，实际含次年多封信；首次公开日未确认。本轮核对表格和脚注，不声称完成底层资产审计。</p><ul>{early_notes}</ul>
<p><a href="data/partnership-returns.json">下载早期三列表、出处与口径说明</a>。</p>
<h2>这些数字不能代替什么</h2><p>年度跌幅不是期间最大回撤；整体股价变化不是单笔交易收益；价格指数不含股息，不能与总回报不加说明地比较。这里不计算缺少每日同口径数据的最大回撤。</p>
<p><a href="data/returns.csv">下载原始加工表及所有口径字段</a>。表中保留的旧拼接序列只供追溯，不用作本页同口径比较。</p></div>''')


def build_site(destination: Path, draft_case_id: str | None = None) -> dict:
    cases, sources = load_content()
    ready = [c for c in cases if c["status"] in READY]
    drafts = []
    if draft_case_id:
        drafts = [c for c in cases if c['case_id'] == draft_case_id and c['status'] not in READY]
        if len(drafts) != 1:
            raise ValueError('draft preview requires an existing non-ready case')
    # Draft-only sources and their local files do not enter a normal build.
    used = {e['source_id'] for c in [*ready, *drafts] for e in c['evidence']}
    sources = {sid: s for sid, s in sources.items() if sid in used}
    ready.sort(key=lambda c: (c["primary_year"], c["case_id"]), reverse=True)
    discovery = load_discovery({c["case_id"] for c in ready})
    research = load_research(cases, discovery)
    with (ROOT / "raw_data/processed/returns.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    early_report = json.loads((ROOT / "content/partnership-returns.json").read_text())
    early_source = (ROOT / early_report["source"]["local_path"]).resolve()
    if not early_source.is_relative_to(ROOT) or hashlib.sha256(early_source.read_bytes()).hexdigest() != early_report["source"]["sha256"]:
        raise ValueError("Early return source changed; rerun the source review")
    if [r["year"] for r in early_report["rows"]] != list(range(1957, 1965)):
        raise ValueError("Early returns must cover 1957–1964 once, in order")
    for row in early_report["rows"]:
        legacy = next(r for r in rows if int(r["year"]) == row["year"])
        if row["partnership_before_allocation_pct"] != float(legacy["buffett_return_pct"]):
            raise ValueError(f"Inconsistent partnership value for {row['year']}")
    events = json.loads((ROOT / "raw_data/processed/events.json").read_text())
    inventory = {r["document_id"]: r for r in json.loads((ROOT / "raw_data/processed/letter_inventory.json").read_text())}
    destination.mkdir(parents=True, exist_ok=True)
    def write(relative: str, text: str) -> None:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    write("assets/site.css", (ROOT / "content/site.css").read_text())
    write("assets/case.js", (ROOT / "content/case.js").read_text())
    write(".nojekyll", "")
    if TESCO not in {case["case_id"] for case in ready}:
        raise ValueError("The featured replay requires the reviewed Tesco case")
    write(REPLAY, (ROOT / "content/tesco-replay.html").read_text())
    stock_data = stocks.read(inventory, ready, discovery)
    index = index_page(ready, discovery, stock_data)
    if drafts:
        notice = f'<aside class="notice" data-draft-entry><b>本地草稿审阅区，不计入下方完整练习</b><p><a href="cases/{drafts[0]["case_id"]}.html">打开草稿练习：{E(drafts[0]["title"])}</a> · <a href="cases/{drafts[0]["case_id"]}-review.html">直接读草稿复盘（含结果）</a></p></aside>'
        index = index.replace('<main id="main">', '<main id="main">' + notice, 1)
    write("index.html", index)
    write("research.html", research_page(ready, discovery, stock_data))
    write(f"readings/{discovery['reading']['id']}.html", reading_page(discovery))
    write("years.html", years_page(ready, research, stock_data))
    write("sources.html", sources_page(ready, sources, list(inventory.values()), stock_data))
    write("performance.html", performance_page(rows, early_report))
    method = (ROOT / "doc/research-method.md").read_text()
    write("method.html", shell("研究方法", '<div class="reading prose">' + MD.render(method) + '</div>'))
    for case in [*ready, *drafts]:
        write(f"cases/{case['case_id']}.html", case_page(case, sources, stock_data=stock_data))
        write(f"cases/{case['case_id']}-review.html", case_page(case, sources, True, stock_data))
    for year in range(1957, 2025):
        write(f"decisions/{year}.html", year_page(year, ready, events, inventory, discovery, research, stock_data))
    for event in events:
        write(f"events/{event['slug']}.html", year_page(int(event["year"]), ready, events, inventory, discovery, research, stock_data))
    (destination / "data/primary").mkdir(parents=True, exist_ok=True)
    for relative in ("returns.csv", "letter_inventory.json"):
        shutil.copy2(ROOT / "raw_data/processed" / relative, destination / "data" / relative)
    for source in sources.values():
        if source.get("local_path"):
            shutil.copy2(ROOT / source["local_path"], destination / "data/primary" / Path(source["local_path"]).name)
    shutil.copy2(early_source, destination / "data/primary/1964.pdf")
    (destination / "data/discovery-primary").mkdir(parents=True, exist_ok=True)
    for item in [*discovery["topics"], discovery["reading"]]:
        for source in item["sources"]:
            if source.get("local_path"):
                path = local_source_path(source["local_path"])
                shutil.copy2(path, destination / "data/discovery-primary" / path.name)
    write("data/discovery.json", json.dumps(discovery, ensure_ascii=False, indent=2) + "\n")
    for reading in research['readings']:
        path = local_source_path(reading['local_path'])
        shutil.copy2(path, destination / 'data/discovery-primary' / path.name)
    write("data/year-research.json", json.dumps(research, ensure_ascii=False, indent=2) + "\n")
    files = {}
    for year in {r[0] for t in stock_data["trades"] for r in t["refs"] if r[1]}:
        src = ROOT / inventory[str(year)]["local_path"]
        target = next((destination / "data" / folder / src.name for folder in ("primary", "discovery-primary")
                       if (destination / "data" / folder / src.name).exists()), None)
        if not target:
            target = destination / "data/letters" / src.name
            target.parent.mkdir(exist_ok=True)
            shutil.copy2(src, target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != inventory[str(year)]["sha256"]:
            raise ValueError(f"{year}: wrong stock letter copy")
        files[year] = (target.relative_to(destination).as_posix(),
                       inventory[str(year)]["completeness_status"] == "truncated")
    write("trades.html", shell("股东信与股票买卖", stocks.page_body(stock_data, files)))
    write("assets/trades.js", (ROOT / "content/trades.js").read_text())
    write("data/stock-decisions.json", stocks.DATA.read_text())
    write("data/partnership-returns.json", json.dumps(early_report, ensure_ascii=False, indent=2) + "\n")
    # Full case data is an auditable export, not a confidentiality boundary for the exercise.
    write("data/cases.json", json.dumps(ready, ensure_ascii=False, indent=2) + "\n")
    if drafts:
        write("data/draft-cases.json", json.dumps(drafts, ensure_ascii=False, indent=2) + "\n")
    write("data/sources.json", json.dumps(sources, ensure_ascii=False, indent=2) + "\n")
    # Keep old download URLs reachable without reviving unsupported annual narratives.
    write("data/decisions.json", json.dumps({
        "status": "retired", "schema_version": 2, "replacement": "cases.json",
        "reason": "旧年度决策结构停止使用；新文件只包含完成本轮证据核对的案例，不兼容旧数组结构。",
    }, ensure_ascii=False, indent=2) + "\n")
    write("data/source_manifest.json", json.dumps({
        "schema_version": 2, "scope": "1957—2024 档案与首版案例",
        "sources": "sources.json", "letter_inventory": "letter_inventory.json",
        "cases": "cases.json", "partnership_returns": "partnership-returns.json",
        "note": "旧清单结构已退休；原有下载与加工记录保留在仓库 raw_data 中。",
    }, ensure_ascii=False, indent=2) + "\n")
    legacy_events = io.StringIO(newline="")
    writer = csv.DictWriter(legacy_events, fieldnames=["year", "slug", "status", "url"], lineterminator="\n")
    writer.writeheader()
    for event in events:
        writer.writerow({"year": event["year"], "slug": event["slug"], "status": "legacy_topic_index", "url": f"../events/{event['slug']}.html"})
    write("data/events.csv", legacy_events.getvalue())
    return {"cases": len(ready), "research_topics": len(discovery["topics"]), "readings": 1,
            "html_pages": len(list(destination.rglob('*.html')))}
