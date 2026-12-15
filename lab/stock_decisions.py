"""Link reported stock decisions to letters without inferring trades from position changes."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

from case_data import ROOT, require, unique_map

DATA = ROOT / "content/research/stock-decisions.json"
OFFICIAL = "https://www.berkshirehathaway.com/letters/"
SIDES = {"买入": "in", "增持": "in", "收购": "in",
         "减持": "out", "卖出": "out", "退出": "out", "换出": "out"}
PERSONAL = {"巴菲特自述", "巴菲特个人账户"}
ACTORS = PERSONAL | {"伯克希尔", "伯克希尔一般账户"}


def years(trade):
    return range(trade["year"], trade.get("through", trade["year"]) + 1)


def period(trade):
    span = years(trade)
    return trade.get("period") or (f"{span[0]}—{span[-1]} 年" if len(span) > 1 else f"{span[0]} 年")


def validate(data, inventory, case_ids, topic_ids):
    date.fromisoformat(data["checked"])
    companies, letters = data["companies"], data["letters"]
    trades = unique_map(data["trades"], "id")
    require(set(companies) == {v["company"] for v in trades.values()}, "stock company mismatch")
    require(set(letters) == {str(ref[0]) for v in trades.values() for ref in v["refs"]}, "unused or unknown letter")
    for year, (signed, source) in letters.items():
        require(year in inventory and re.fullmatch(year + r"(?:\.html|(?:pdf|ltr)\.pdf)", source),
                f"{year}: invalid stock letter")
        date.fromisoformat(signed + ("-01" if len(signed) == 7 else ""))
        record = inventory[year]
        require(not record["document_date"] or record["document_date"] == signed, f"{year}: letter date mismatch")
        if source.endswith(".pdf"):
            path = ROOT / record["local_path"]
            require(hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"], f"{year}: changed PDF")
    for key, company in companies.items():
        require(re.fullmatch("[a-z0-9-]+", key) and all(company.get(k) for k in ("name", "lesson", "question")),
                f"{key}: invalid stock company")
        require(not company.get("case") or company["case"] in case_ids, f"{key}: unreviewed case")
        require(not company.get("topic") or company["topic"] in topic_ids, f"{key}: invalid stock topic")
    for key, trade in trades.items():
        require(re.fullmatch("[a-z0-9-]+", key) and trade["action"] in SIDES, f"{key}: invalid stock action")
        require(all(trade.get(k) for k in ("actor", "fact", "limit", "refs")), f"{key}: incomplete stock record")
        require(trade["actor"] in ACTORS, f"{key}: invalid attribution")
        require(not trade.get("topic") or trade["topic"] in topic_ids, f"{key}: invalid stock topic")
        require(not trade.get("related") or trade["related"] in trades, f"{key}: invalid related trade")
        require(1951 <= trade["year"] <= trade.get("through", trade["year"]) <= 2024, f"{key}: invalid period")
        for year, page, phrase in trade["refs"]:
            signed, name = letters[str(year)]
            require(years(trade)[-1] <= int(signed[:4]), f"{key}: trade later than letter")
            require(phrase.strip() and (page is not None or name.endswith(".html")), f"{key}: missing locator")
            if page is not None:
                require(1 <= page <= inventory[str(year)]["pdf_pages"], f"{key}: invalid page")
            else:
                require(inventory[str(year)]["completeness_status"] == "truncated", f"{key}: verify missing text")
        for label, url in trade.get("links", []):
            require(label and url.startswith("https://"), f"{key}: invalid context link")


def read(inventory, ready, discovery):
    data = json.loads(DATA.read_text())
    validate(data, inventory, {c["case_id"] for c in ready}, {t["id"] for t in discovery["topics"]})
    return data


def stock_link(company, data, prefix=""):
    return f'<a href="{prefix}trades.html#{company}">{escape(data["companies"][company]["name"])} · 查看历次买卖</a>'


def backlinks(data, field, value, prefix=""):
    if not data:
        return ""
    ids = {t["company"] for t in data["trades"] if t.get(field) == value}
    links = [stock_link(k, data, prefix) for k, c in data["companies"].items() if c.get(field) == value or k in ids]
    return f'<p class="stock-return">{" · ".join(links)}</p>' if links else ""


def year_links(data, year):
    if not data:
        return ""
    mentioned = [t for t in data["trades"] if any(r[0] == year for r in t["refs"])]
    occurred = [t for t in data["trades"] if year in years(t)]
    if not (mentioned or occurred):
        return ""
    def group(rows, label, param):
        if not rows:
            return ""
        entries = []
        for t in rows:
            name = data["companies"][t["company"]]["name"]
            refs = "、".join(f"{y} 年信" for y in dict.fromkeys(r[0] for r in t["refs"]))
            entries.append(f'<li><a href="../trades.html#{t["id"]}">{escape(name)} · {t["action"]}</a>　'
                           f'{escape(period(t))} · 见 {refs}</li>')
        return f'<h3><a href="../trades.html?{param}={year}">{label} →</a></h3><ul>{"".join(entries)}</ul>'
    return f'''<details class="year-trades"><summary>股东信与股票买卖 · 本年信关联 {len(mentioned)} 条，本年发生 {len(occurred)} 条（含结果）</summary>
<p class="meta">同一条记录可能同时出现在两栏。跨年买入按区间关联，未拆成逐年交易。</p>
{group(mentioned, f'{year} 年信关联的买卖', 'letter')}
{group(occurred, f'发生在 {year} 年的买卖', 'year')}</details>'''


def letter_link(data, ref, files):
    year, page, phrase = ref
    signed, source = data["letters"][str(year)]
    url = OFFICIAL + source
    if page:
        path, truncated = files[year]
        primary = f'<a data-letter="{year}" href="{path}#page={page}" target="_blank" rel="noopener">{year} 年信 · PDF 第 {page} 页 ↗</a>'
        if source.endswith(".pdf"):
            url += f"#page={page}"
        else:
            url += "#:~:text=" + quote(phrase)
        extra = f'<a class="meta" href="{url}" target="_blank" rel="noopener">官网{"全文 · 本地副本缺页" if truncated else "原文"} ↗</a>'
    else:
        primary = f'<a href="{url}#:~:text={quote(phrase)}" target="_blank" rel="noopener">{year} 年信 · 官网段落 ↗</a>'
        extra = '<span class="meta">本地副本缺此段</span>'
    return f'''<div class="letter-ref">{primary} {extra}
<div class="meta">落款 {signed} · 查找 <span lang="en">{escape(phrase)}</span></div>
<a class="meta" href="trades.html?letter={year}">按这封信查看</a> · <a class="meta" href="decisions/{year}.html">年份资料</a></div>'''


def trade_row(t, data, by_id, files):
    references = "".join(letter_link(data, r, files) for r in t["refs"])
    links = [f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(name)} ↗</a>' for name, url in t.get("links", [])]
    if t.get("related"):
        other = by_id[t["related"]]
        name = data["companies"][other["company"]]["name"]
        links.append(f'<a href="trades.html#{other["id"]}">关联交易 · {escape(name)} {other["action"]} →</a>')
    if t.get("topic"):
        links.append(f'<a href="research.html#{t["topic"]}">研究问题与资料缺口 →</a>')
    refs = " ".join(dict.fromkeys(str(ref[0]) for ref in t["refs"]))
    span = " ".join(map(str, years(t)))
    actor = "伯克希尔 · 巴菲特自述" if t["actor"] == "巴菲特自述" else t["actor"]
    return f'''<article id="{t['id']}" class="stock-row" data-years="{span}" data-letters="{refs}" data-side="{SIDES[t["action"]]}" data-who="{'buffett' if t['actor'] in PERSONAL else 'company'}">
<div class="stock-date"><a class="stock-context" href="trades.html#{t['company']}">{escape(data["companies"][t["company"]]["name"])} ↑</a>
<a class="stock-period" href="trades.html#{t['id']}">{escape(period(t))}</a>
<b>{t["action"]}</b><span>{escape(actor)}</span></div>
<div><p class="stock-fact">{escape(t["fact"])}</p><p class="stock-limit">{escape(t["limit"])}</p>
{f'<p class="stock-related">{" · ".join(links)}</p>' if links else ''}</div>
<div>{references}</div></article>'''


def page_body(data, files):
    companies = data["companies"]
    trades = data["trades"]
    by_id = {t["id"]: t for t in trades}
    groups, directory = [], []
    for key, company in companies.items():
        rows = [t for t in trades if t["company"] == key]
        labels = "".join(trade_row(t, data, by_id, files) for t in rows)
        name = escape(company["name"])
        directory.append(f'<a href="trades.html#{key}">{name}</a>')
        links = [f'<a href="trades.html#{key}">看这家公司的全部记录（{len(rows)}）</a>']
        if company.get("topic"):
            links.append(f'<a href="research.html#{company["topic"]}">研究问题与资料缺口</a>')
        if company.get("case"):
            case = company["case"]
            links.extend([f'<a href="cases/{case}.html">进入决策练习</a>',
                          f'<a href="cases/{case}-review.html">读完整复盘</a>'])
        if key == 'tesco':
            links.append('<a href="cases/tesco-replay.html">用两次公告重新判断</a>')
        groups.append(f'''<section class="stock-company" id="{key}" data-name="{name} {escape(company.get('aliases',''))}">
<h2>{name}</h2><p class="stock-question">{escape(company["question"])}</p>
{labels}<div class="stock-take"><b>复盘时想一想</b>　{escape(company["lesson"])}</div>
<p class="stock-links">{" · ".join(links)} · <a href="#stock-search">回到筛选 ↑</a></p></section>''')
    options = lambda values: "".join(f'<option value="{y}">{y} 年</option>' for y in sorted(values, reverse=True))
    return f'''<header class="stock-head"><p class="eyebrow">股东信里的股票买卖 · 事后复盘</p>
<h1>从一封信，读到一笔交易。</h1>
<p>{len(data['letters'])} 封信，{len(companies)} 组投资，{len(trades)} 条买卖记录。选一封信逐条对照，或沿着一家公司跨年追踪。</p>
<p class="meta">精选记录，含后续结果。一条记录可能包含多次成交，信件落款与交易时间分列。<a href="index.html#cases">先做练习，避开结局 →</a></p></header>
<div id="stock-search">
<noscript>当前显示全部记录。启用 JavaScript 后可按年份和动作筛选。</noscript>
<form id="stock-filter" hidden>
<label>公司<input name="q" type="search" placeholder="如 苹果、Tesco、石油" maxlength="60"></label>
<label>交易发生年<select name="year"><option value="">所有年份</option>{options({y for t in trades for y in years(t)})}</select></label>
<label>股东信年度<select name="letter"><option value="">所有信件</option>{options(data['letters'])}</select></label>
<label>动作<select name="side"><option value="">全部动作</option><option value="in">买入、增持或收购</option><option value="out">减持、卖出或换出</option></select></label>
<button type="reset" class="secondary">清空筛选</button>
<label class="stock-who"><input type="checkbox" name="who" value="buffett">只看巴菲特明确自述的买卖</label></form>
<details class="stock-note"><summary>怎样区分巴菲特本人和伯克希尔的交易？</summary>
<p>“巴菲特自述”指他在信中明确用第一人称讲述自己为伯克希尔做的买卖。早年的个人账户单列。筛选会保留这两类。其他记录只标明公司或账户，不能由此断定谁下的决定。</p>
<p>巴菲特在<a href="{files[2012][0]}#page=14" target="_blank" rel="noopener">2012 年信第 14 页</a>解释，从该年起，持仓表也会列出由 Todd Combs 或 Ted Weschler 管理且达到披露门槛的投资。</p></details>
<div class="stock-bar"><span id="stock-count" role="status"></span>
<details><summary>按公司跳转</summary><div class="stock-directory">{''.join(directory)}</div></details></div>
<p class="stock-examples">试试　<a href="trades.html?letter=2008">2008 年信中的买卖</a>　<a href="trades.html#geico">巴菲特个人与公司账户</a>　<a href="trades.html#petrochina">中石油的买与卖</a></p>
</div>
<div id="stock-list">{''.join(groups)}</div>
<dialog id="stock-reader" aria-labelledby="reader-title">
<header><h2 id="reader-title">对照原信</h2><form method="dialog"><button class="secondary">关闭</button></form></header>
<div class="reader-body"><div class="reader-notes">
<label>这封信关联的记录<select id="reader-choice"></select></label>
<p id="reader-actor" class="meta"></p><p id="reader-fact"></p><p id="reader-limit" class="stock-limit"></p>
<p>原文查找　<strong id="reader-phrase" lang="en"></strong></p>
<a id="reader-pdf" target="_blank" rel="noopener"></a></div>
<iframe title="股东信 PDF 原页"></iframe></div></dialog>
<p class="footnote">截至 {data["checked"]}，仅核读所引段落和表格，独立人工审阅待完成。原信中的“我们”按伯克希尔记载，明确第一人称的个人行动另标。1951、1952 年的个人交易来自后来的回忆。落款不代表首次公开日期。<a href="data/stock-decisions.json">下载记录</a> · <a href="method.html">研究方法</a></p>
<script src="assets/trades.js" defer></script>'''
