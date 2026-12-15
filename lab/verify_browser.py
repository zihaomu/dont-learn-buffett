#!/usr/bin/env python3
"""Exercise the local learning flow in Chromium; optionally save QA screenshots."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def check_tesco_replay(page, base):
    page.goto(base + '/index.html')
    page.get_by_role("link", name="开始 Tesco 分步练习").click()
    expect(page.locator('nav [aria-current]')).to_have_text('01 判断')
    assert "2.63 亿" not in page.locator("body").inner_text()
    page.locator('[name="action"]').select_option(index=1)
    page.locator('[name="basis"]').fill("等核查，承担继续损失的代价。")
    page.locator('[name="condition"]').fill("如果不明确受影响的期间就减仓。")
    page.locator('form:visible button').click()
    page.locator('#premise').select_option('brand')
    expect(page.locator('#question')).to_contain_text('品牌')
    page.locator('#premise').select_option('schedule')
    expect(page.locator('#question')).to_contain_text('公告准时')
    page.locator('#model summary').click()
    packet = page.locator('#packet').input_value()
    assert '受影响的期间' in packet and '2.5 亿' in packet
    assert all(v not in packet for v in ('2.63 亿', '2015', '全年利润指引', 'Buffett', '外部模型'))
    page.locator('[name="reply"]').fill('最多等到更新，再核对。')
    page.locator('form:visible button').click()
    page.reload()
    expect(page.locator('nav [aria-current]')).to_have_text('03 更新')
    assert '2.63 亿' in page.locator("body").inner_text()
    assert '写信时已退出' not in page.locator("body").inner_text()
    page.locator('[name="met"]').select_option(index=2)
    page.locator('[name="update"]').fill('有期间拆分，但仍缺全年指引。')
    page.locator('form:visible button').click()
    page.locator('[name="transfer"]').fill('改为先安排付款。')
    page.locator('form:visible button').click()
    page.reload()
    for text in ('受影响的期间', '公告准时', '最多等到更新', '仍缺全年指引', '改为先安排付款', '写信时已退出'):
        expect(page.locator('section:visible')).to_contain_text(text)
    page.once('dialog', lambda dialog: dialog.accept())
    page.locator('#reset').click()
    page.reload()
    expect(page.locator('[name="basis"]')).to_have_value('')
    expect(page.locator('nav [aria-current]')).to_have_text('01 判断')


def check_stock_links(page, base):
    page.goto(base + '/index.html')
    page.locator('.trade-entry a').click()
    data = page.request.get(base + '/data/stock-decisions.json').json()
    visible = page.locator('.stock-row:visible')
    expect(visible).to_have_count(len(data['trades']))
    page.locator('[name="letter"]').select_option('2008')
    expect(page.locator('#conoco-buy')).to_be_visible()
    expect(page.locator('#conoco-funding')).to_be_visible()
    if page.evaluate('navigator.pdfViewerEnabled !== false'):
        page.locator('#conoco-buy .compare-letter').click()
        expect(page.locator('#reader-fact')).to_contain_text('大量买入')
        expect(page.locator('#stock-reader iframe')).to_have_attribute('src', re.compile(r'2008.pdf#page=15'))
        page.locator('#reader-choice').select_option(label='高盛 · Goldman Sachs · 2008 年 9 月公布 买入 · 第 15 页')
        expect(page.locator('#reader-fact')).to_contain_text('优先股')
        page.locator('#stock-reader button').click()
        expect(page.locator('#stock-reader')).to_be_hidden()
    page.locator('[name="who"]').check()
    page.locator('[name="side"]').select_option('out')
    page.reload()
    expect(page.locator('#conoco-buy')).to_be_hidden()
    expect(page.locator('#conoco-funding')).to_be_visible()
    expect(page.locator('#goldman-buy')).to_be_hidden()
    page.locator('#conoco-funding a[href="trades.html#goldman-buy"]').click()
    expect(page.locator('#goldman-buy .stock-context')).to_contain_text('高盛')
    expect(visible).to_have_count(len(data['trades']))
    page.locator('[name="q"]').fill('中石油')
    page.locator('[name="year"]').select_option('2003')
    expect(visible).to_have_count(1)
    expect(page.locator('#petrochina-buy')).to_be_visible()
    page.locator('[name="letter"]').select_option('2008')
    expect(page.locator('#stock-count')).to_contain_text('没有')
    page.locator('#stock-filter [type=reset]').click()
    expect(visible).to_have_count(len(data['trades']))
    page.goto(base + '/decisions/1988.html')
    page.locator('.year-trades summary').click()
    page.locator('.year-trades a[href="../trades.html?letter=1988"]').click()
    expect(page.locator('#rjr-exit')).to_contain_text('1989 年 2 月')
    page.locator('[name="year"]').select_option('1988')
    expect(page.locator('#rjr-exit')).to_be_hidden()
    page.locator('.stock-bar summary').click()
    page.locator('.stock-directory a[href="trades.html#geico"]').click()
    expect(page.locator('#geico-1951')).to_contain_text('巴菲特个人账户')
    expect(page.locator('#geico-1951 .letter-ref a').first).to_have_attribute('href', re.compile(r'1995.html#:~:text='))
    page.goto(base + '/cases/2014-tesco-reassessment.html')
    expect(page.locator('.stock-return')).to_be_hidden()
    page.goto(base + '/cases/2014-tesco-reassessment-review.html')
    page.locator('.stock-return a').click()
    expect(page.locator('#tesco .stock-row')).to_have_count(3)
    expect(page.locator('#tesco-2013 .letter-ref')).to_have_count(2)
    if page.evaluate('navigator.pdfViewerEnabled !== false'):
        page.locator('#tesco-2014 .compare-letter').click()
        old_frame = page.locator('#stock-reader iframe').element_handle()
        expect(page.locator('#stock-reader iframe')).to_have_attribute('src', re.compile('2014.pdf#page=17&'))
        page.locator('#reader-choice').select_option(label='IBM · 国际商业机器 · 2014 年 增持 · 第 5 页')
        expect(page.locator('#stock-reader iframe')).to_have_attribute('src', re.compile('2014.pdf#page=5&'))
        assert not old_frame.evaluate('node => node.isConnected'), 'PDF viewer could remain on the previous page'
        page.locator('#stock-reader button').click()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--executable", type=Path, default=Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    args = parser.parse_args()
    base = args.url.rstrip("/")
    errors = []
    b2_sources = {
        '1970-tax-exempt-bond-selection': '1970.pdf#page=1',
        '1971-home-auto-acquisition': '1971.pdf#page=2',
        '1972-insurance-underwriting-discipline': '1972.pdf#page=2',
        '1973-berkshire-long-term-financing': '1972.pdf#page=4',
    }
    b2_later_sources = {
        '1974-home-auto-exit-repair': 'data/discovery-primary/1974.pdf#page=3',
        '1975-waumbec-acquisition': 'data/discovery-primary/1975.pdf#page=1',
        '1976-kw-products-acquisition': 'https://theoraclesclassroom.com/wp-content/uploads/2019/09/1975-Berkshire-AR.pdf#page=8',
        '1976-kaiser-distribution-investment': 'data/discovery-primary/1976.pdf#page=4',
        '1977-capital-cities-noncontrol': 'data/discovery-primary/1977.pdf#page=5',
        '1977-cypress-independent-operations': 'data/discovery-primary/1977.pdf#page=3',
        '1978-drc-merger': 'data/discovery-primary/1978.pdf#page=1',
        '1979-surety-reinsurance-entry': 'data/discovery-primary/1979.pdf#page=6',
        '1980-geico-additional-investment': 'data/discovery-primary/1980.pdf#page=7',
        '1980-iowa-underwriting-exit': 'data/discovery-primary/1980.pdf#page=11',
        '1980-rockford-bank-disposition': 'https://www.berkshirehathaway.com/letters/1980.html',
    }
    with sync_playwright() as p:
        launch = {"headless": True}
        if args.executable.is_file():
            launch["executable_path"] = str(args.executable)
        browser = p.chromium.launch(**launch)
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "/index.html")
        response = page.request.get(base + "/data/cases.json")
        assert response.ok, "missing case export"
        cases = response.json()
        assert cases, "no readable cases"
        expect(page.get_by_role("heading", name=re.compile("先回到当时"))).to_be_visible()
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(args.screenshots / "home-desktop.png"), full_page=True)
        check_tesco_replay(page, base)
        check_stock_links(page, base)
        page.goto(base + "/index.html")
        page.get_by_role("navigation", name="主导航").get_by_role("link", name="决策地图").click()
        discovery_response = page.request.get(base + "/data/discovery.json")
        assert discovery_response.ok, "missing research export"
        discovery = discovery_response.json()
        expect(page.locator("[data-topic-id]")).to_have_count(len(discovery["topics"]))
        expect(page.locator("[data-promoted-case]")).to_have_count(len(discovery.get("promoted", [])))
        page.locator('[data-promoted-case="2014-tesco-reassessment"] a.button').click()
        expect(page.locator("#review")).to_be_hidden()
        assert "4.44 亿美元" not in page.locator("body").inner_text()
        assert "投资损失" not in page.locator("body").inner_text(), "Tesco result hinted before choice"
        page.goto(base + "/research.html")
        expect(page.locator(".notice")).to_contain_text(f"这不是 {len(cases) + len(discovery['topics'])} 个完成案例")
        page.get_by_role('link', name='逐年筛查进度').click()
        expect(page.locator('[data-research-year]')).to_have_count(68)
        page.goto(base + '/decisions/2013.html')
        expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
        related_2013 = [c for c in cases if 2013 in c['years'] and not c['decision_cutoff'].startswith('2013')]
        expect(page.locator(f'[data-related-cases="{len(related_2013)}"]')).to_be_visible()
        expect(page.locator('[data-related-cases] a[href="../cases/2014-tesco-reassessment.html"]')).to_be_visible()
        page.goto(base + '/decisions/1961.html')
        expect(page.locator('.year-scan')).to_contain_text('1961-07-22')
        expect(page.locator('.year-scan')).to_contain_text('重复')
        page.goto(base + '/sources.html')
        page.locator('[data-truncated-source="1993"]').click()
        expect(page.locator('aside.notice')).to_contain_text('副本不完整')
        expect(page.locator('aside.notice')).to_contain_text('Kirby')
        expect(page.locator('aside.notice a')).to_have_attribute('href', 'https://www.berkshirehathaway.com/letters/1993.html')
        expect(page.locator('.year-scan')).to_contain_text('1994-03-01')
        expect(page.locator('.year-scan')).to_contain_text('首次公开：未确认')
        expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
        for year, identifiers in {
            1961: ('1961-dempster-control',),
            1962: ('1962-dempster-management-change', '1962-texas-national-workout'),
            1963: ('1963-dempster-operating-sale', '1962-texas-national-workout'),
            1965: ('1965-berkshire-control', '1965-concentration-ground-rule'),
            1966: ('1966-partnership-new-partner-limit', '1966-hochschild-kohn-purchase'),
        }.items():
            page.goto(base + f'/decisions/{year}.html')
            expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
            for identifier in identifiers:
                expect(page.locator(f'a[href="../research.html#{identifier}"]')).to_be_visible()
        page.goto(base + '/decisions/1964.html')
        expect(page.locator('.year-scan')).to_contain_text('1964-07-08')
        expect(page.locator('a[href="../research.html#1962-texas-national-workout"]')).to_have_count(0)
        for year, letter_date, duplicate in (
            (1965, '1965-11-01', '1965-h1.pdf'),
            (1966, '1966-01-20', '1966-h1.pdf'),
            (1967, '1967-07-12', '1967-h1.pdf'),
        ):
            page.goto(base + f'/decisions/{year}.html')
            expect(page.locator('.year-scan')).to_contain_text(letter_date)
            expect(page.locator('.year-scan')).to_contain_text('重复')
            expect(page.locator(f'.year-scan a[href="../data/discovery-primary/{duplicate}#page=1"]')).to_be_visible()
            if year != 1966:
                for identifier in ('1966-partnership-new-partner-limit', '1966-hochschild-kohn-purchase'):
                    expect(page.locator(f'a[href="../research.html#{identifier}"]')).to_have_count(0)
        page.goto(base + '/research.html')
        for identifier, source in {
            '1961-dempster-control': '1961.pdf#page=5',
            '1962-dempster-management-change': '1962.pdf#page=6',
            '1963-dempster-operating-sale': '1962.pdf#page=18',
            '1962-texas-national-workout': '1963.pdf#page=8',
            '1965-berkshire-control': '1964.pdf#page=14',
            '1965-concentration-ground-rule': '1964.pdf#page=17',
            '1966-partnership-new-partner-limit': '1965.pdf#page=4',
            '1966-hochschild-kohn-purchase': '1965.pdf#page=13',
            '1967-national-indemnity-purchase': '1967.pdf#page=3',
            '1967-drc-debenture-refinancing': '1967.pdf#page=7',
            '1993-dexter-stock-payment': 'usitc-footwear-1993.pdf#page=74',
            **b2_sources,
        }.items():
            card = page.locator(f'[data-topic-id="{identifier}"]')
            card.locator('summary').focus()
            page.keyboard.press('Enter')
            expect(card.locator('details')).to_have_attribute('open', '')
            expect(card.locator(f'a[href="data/discovery-primary/{source}"]')).to_be_visible()
            assert identifier not in {c['case_id'] for c in cases}, 'candidate promoted without review'
        debt = page.locator('[data-topic-id="1967-drc-debenture-refinancing"]')
        expect(debt).to_contain_text('最初拟议')
        expect(debt).to_contain_text('不能用 1969 财务倒推')
        expect(debt.locator('a[href*="1969-Diversified-Retailing.pdf#page=9"]')).to_be_visible()
        expect(page.locator('[data-topic-id="1967-national-indemnity-purchase"]')).to_contain_text('不称为 Buffett 亲笔股东信')
        dexter = page.locator('[data-topic-id="1993-dexter-stock-payment"]')
        expect(dexter).to_contain_text('最初承诺日期')
        expect(dexter).to_contain_text('卖方对现金不感兴趣')
        expect(dexter.locator('a[href="https://www.berkshirehathaway.com/letters/1993.html"]')).to_be_visible()
        expect(dexter).to_contain_text('暂缓成篇')
        expect(dexter).to_contain_text('两页日期不同')
        expect(dexter).to_contain_text('首次公开时间未知')
        for source in ('wc115_brc_08_ptd.pdf#page=17', 'petitions?page=1479', 'Federal_Register_1993-11-30-'):
            expect(dexter.locator(f'a[href*="{source}"]')).to_be_visible()
        expect(dexter).to_contain_text('PMN 94-0010')
        geico = page.locator('[data-topic-id="1976-geico-rescue"]')
        geico.locator('summary').focus()
        page.keyboard.press('Enter')
        expect(geico.locator('details')).to_have_attribute('open', '')
        geico_sources = next(t for t in discovery['topics'] if t['id'] == '1976-geico-rescue')['sources']
        for source in geico_sources:
            expect(geico.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        for boundary in ('尚非完整案例', '私人信首次公开时间未知', '原页目检受限', '不是事前材料'):
            expect(geico).to_contain_text(boundary)
        for boundary in ('馆藏目录不是招股书正文', '不是秋季最新财务', '申报日期记载不同'):
            expect(geico).to_contain_text(boundary)
        sees = page.locator('[data-topic-id="1972-sees-purchase"]')
        sees.locator('summary').focus()
        page.keyboard.press('Enter')
        expect(sees.locator('details')).to_have_attribute('open', '')
        sees_sources = next(t for t in discovery['topics'] if t['id'] == '1972-sees-purchase')['sources']
        for source in sees_sources:
            if source.get('url'):
                expect(sees.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        for boundary in ('尚非完整案例', '未取得合同正文', '1972-05-30', '不等于一月单笔付款', '不是 See’s 独立财报'):
            expect(sees).to_contain_text(boundary)
        usair = page.locator('[data-topic-id="1989-usair-preferred"]')
        usair.locator('summary').focus()
        page.keyboard.press('Enter')
        expect(usair.locator('details')).to_have_attribute('open', '')
        usair_sources = next(t for t in discovery['topics'] if t['id'] == '1989-usair-preferred')['sources']
        for source in usair_sources:
            expect(usair.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        usair_boundaries = ('不是完整练习', '不是保本承诺', '不冒充 1989 事前信息', '1990-03-02',
                            '暂缓承诺前互动写作', '不是 1989 最新财务', '合同目录不是合同正文',
                            '公众发布 1989-08-01', '不是成交现金流', '差异未解释')
        for boundary in usair_boundaries:
            expect(usair).to_contain_text(boundary)
        expect(usair).not_to_contain_text('坏生意')
        bnsf = page.locator('[data-topic-id="2009-bnsf-cash-and-stock"]')
        bnsf.locator('summary').focus()
        page.keyboard.press('Enter')
        expect(bnsf.locator('details')).to_have_attribute('open', '')
        bnsf_sources = next(t for t in discovery['topics'] if t['id'] == '2009-bnsf-cash-and-stock')['sources']
        for source in bnsf_sources:
            if source.get('url'):
                expect(bnsf.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        bnsf_boundaries = ('已通过限定场景', '尚非完整案例', '事后公开原件重建',
                           '四套内部预测未提供给 Berkshire', '11-06 才发布',
                           '不是单次现金付款', '分母不同', '独立审阅与试读')
        for boundary in bnsf_boundaries:
            expect(bnsf).to_contain_text(boundary)
        assert '2009-bnsf-cash-and-stock' not in {c['case_id'] for c in cases}
        for identifier in b2_sources:
            card = page.locator(f'[data-topic-id="{identifier}"]')
            topic = next(t for t in discovery['topics'] if t['id'] == identifier)
            for source in topic['sources']:
                if source.get('url'):
                    expect(card.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        for identifier, href in b2_later_sources.items():
            card = page.locator(f'[data-topic-id="{identifier}"]')
            if card.locator('details').get_attribute('open') is None:
                card.locator('summary').focus()
                page.keyboard.press('Enter')
            expect(card.locator('details')).to_have_attribute('open', '')
            expect(card.locator(f'a[href="{href}"]')).to_be_visible()
            expect(card).to_contain_text('不是完整练习')
            topic = next(t for t in discovery['topics'] if t['id'] == identifier)
            for source in topic['sources']:
                if source.get('url'):
                    expect(card.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        for year in (2009, 2010):
            page.goto(base + f'/decisions/{year}.html')
            expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
            expect(page.locator('a[href="../research.html#2009-bnsf-cash-and-stock"]')).to_be_visible()
        for year, identifiers in {
            1970: ('1970-tax-exempt-bond-selection',),
            1971: ('1971-home-auto-acquisition',),
            1972: ('1971-home-auto-acquisition', '1972-insurance-underwriting-discipline'),
            1973: ('1971-home-auto-acquisition', '1972-insurance-underwriting-discipline', '1973-berkshire-long-term-financing'),
            1974: ('1974-home-auto-exit-repair', '1972-insurance-underwriting-discipline'),
            1975: ('1974-home-auto-exit-repair', '1975-waumbec-acquisition'),
            1976: ('1976-kw-products-acquisition', '1976-kaiser-distribution-investment'),
            1977: ('1977-capital-cities-noncontrol', '1977-cypress-independent-operations'),
            1978: ('1978-drc-merger', '1977-cypress-independent-operations'),
            1979: ('1979-surety-reinsurance-entry', '1975-waumbec-acquisition'),
            1980: ('1980-geico-additional-investment', '1980-iowa-underwriting-exit',
                   '1980-rockford-bank-disposition', '1973-berkshire-long-term-financing'),
        }.items():
            page.goto(base + f'/decisions/{year}.html')
            expect(page.locator('.year-scan')).to_have_attribute('data-scan-status', 'partial')
            expect(page.locator('.year-scan')).to_contain_text('首次公开：未确认')
            for identifier in identifiers:
                expect(page.locator(f'a[href="../research.html#{identifier}"]')).to_be_visible()
            if year < 1973:
                expect(page.locator('a[href="../research.html#1973-berkshire-long-term-financing"]')).to_have_count(0)
        page.goto(base + '/decisions/1975.html')
        expect(page.locator('a[href="../research.html#1976-kw-products-acquisition"]')).to_have_count(0)
        expect(page.locator('.year-scan')).to_contain_text('文档日期：未确认；首次公开：未确认')
        page.goto(base + '/decisions/1976.html')
        expect(page.locator('.year-scan')).to_contain_text('1977-03-21')
        page.goto(base + '/decisions/1977.html')
        expect(page.locator('a[href="../research.html#1978-drc-merger"]')).to_have_count(0)
        page.goto(base + '/sources.html')
        page.locator('[data-truncated-source="1980"]').click()
        expect(page.locator('aside.notice')).to_contain_text('银行处置')
        expect(page.locator('aside.notice')).to_contain_text('融资')
        expect(page.locator('aside.notice a')).to_have_attribute('href', 'https://www.berkshirehathaway.com/letters/1980.html')
        expect(page.locator('.year-scan')).to_contain_text('1981-02-27')
        expect(page.locator('.year-scan')).to_contain_text('首次公开：未确认')
        for year, status, boundary in ((1972, 'version_conflict', '50%'), (1973, 'incomplete_copy', '漏掉'),
                                       (1974, 'incomplete_copy', '漏掉'), (1975, 'incomplete_copy', '重复')):
            page.goto(base + '/sources.html')
            page.locator(f'[data-version-source="{year}"]').click()
            warning = page.locator(f'[data-version-warning="{status}"]')
            expect(warning).to_be_visible()
            expect(warning).to_contain_text(boundary)
            expect(warning.get_by_role('link')).to_have_attribute('href', re.compile(r'Berkshire-AR\.pdf#page='))
        page.goto(base + '/decisions/1972.html')
        expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
        expect(page.locator('.year-scan')).to_contain_text('See’s 原合同及独立财务缺口仍在')
        expect(page.locator('a[href="../research.html#1972-sees-purchase"]')).to_be_visible()
        page.goto(base + '/decisions/1976.html')
        expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
        expect(page.locator('.year-scan')).to_contain_text('决策前准备金与法定资本')
        expect(page.locator('a[href="../research.html#1976-geico-rescue"]')).to_be_visible()
        page.goto(base + '/decisions/1970.html')
        expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
        expect(page.locator('[data-related-cases] a[href="../cases/1969-partnership-wind-down.html"]')).to_be_visible()
        page.goto(base + '/decisions/1967.html')
        for identifier in ('1967-national-indemnity-purchase', '1967-drc-debenture-refinancing'):
            expect(page.locator(f'a[href="../research.html#{identifier}"]')).to_be_visible()
        expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
        page.goto(base + '/decisions/1968.html')
        expect(page.locator('.year-scan')).to_contain_text('1968-07-11')
        expect(page.locator('.year-scan')).to_contain_text('重复')
        expect(page.locator('.year-scan')).to_contain_text('首份 DRC 年报')
        expect(page.locator('a[href="../data/discovery-primary/1968-h1.pdf#page=1"]')).to_be_visible()
        expect(page.locator('a[href="../research.html#1967-drc-debenture-refinancing"]')).to_have_count(0)
        page.goto(base + '/sources.html')
        page.locator('[data-truncated-source="1991"]').click()
        expect(page.locator('aside.notice')).to_contain_text('cost')
        expect(page.locator('aside.notice a')).to_have_attribute('href', 'https://www.berkshirehathaway.com/letters/1991.html')
        expect(page.locator('.year-scan')).to_contain_text('1992-02-28')
        expect(page.locator('.year-scan')).to_contain_text('首次公开：未确认')
        expect(page.locator('[data-cutoff-cases="1"] a[href="../cases/1991-salomon-intervention.html"]')).to_be_visible()
        for year in (1987, 1992):
            page.goto(base + f'/decisions/{year}.html')
            expect(page.locator('[data-cutoff-cases="0"]')).to_be_visible()
            expect(page.locator('[data-related-cases] a[href="../cases/1991-salomon-intervention.html"]')).to_be_visible()
        page.goto(base + '/research.html')
        expect(page.locator('[data-topic-id="1991-salomon-intervention"]')).to_have_count(0)
        page.locator('[data-promoted-case="1991-salomon-intervention"] a.button').click()
        expect(page.locator('#review')).to_be_hidden()
        expect(page.locator('.info-card.reconstruction')).to_have_count(5)
        expect(page.locator('.information')).to_contain_text('不证明 Buffett 在何时知情')
        for future in ('2.9 亿美元', '1992-05-20', '当选 Salomon Inc 临时董事长', '8 月 16 日', '接任安排', '和解'):
            assert future not in page.locator('body').inner_text(), f'Salomon future visible: {future}'
        if args.screenshots:
            page.screenshot(path=str(args.screenshots / 'salomon-exercise-desktop.png'))
        page.get_by_role('button', name='跳过练习，直接阅读').click()
        expect(page.locator('.evidence-list details')).to_have_count(15)
        page.locator('#review a[href="#evidence-E15"]').first.focus()
        page.keyboard.press('Enter')
        expect(page.locator('#evidence-E15')).to_have_attribute('open', '')
        expect(page.locator('#evidence-E15')).to_contain_text('不能把公司高层泛指自动套到 Buffett')
        page.goto(base + '/cases/1969-partnership-wind-down.html')
        expect(page.locator('#review')).to_be_hidden()
        for future in ('64%', 'Blue Chip', '自动现金机制无法稳妥落实'):
            assert future not in page.locator('body').inner_text(), f'winddown future visible: {future}'
        page.get_by_role('button', name='跳过练习，直接阅读').click()
        expect(page.locator('.evidence-list details')).to_have_count(15)
        page.locator('#review a[href="#evidence-E15"]').first.click()
        expect(page.locator('#evidence-E15')).to_have_attribute('open', '')
        page.goto(base + '/research.html')
        first_source = page.locator("[data-topic-id]").first.locator("summary")
        first_source.focus()
        page.keyboard.press("Enter")
        expect(page.locator("[data-topic-id]").first.locator("details")).to_have_attribute("open", "")
        if args.screenshots:
            page.screenshot(path=str(args.screenshots / "research-desktop.png"), full_page=True)
        page.get_by_role("link", name="打开深读文章").click()
        expect(page.get_by_role("heading", level=1)).to_have_text("下跌时的耐心，什么时候变成拖延？")
        expect(page.locator(".prose table")).to_be_visible()
        if args.screenshots:
            page.screenshot(path=str(args.screenshots / "reading-desktop.png"), full_page=True)
        case_url = base + "/cases/2008-goldman-capital.html"
        page.goto(case_url)
        expect(page.locator("#review")).to_be_hidden()
        expect(page.locator("#reveal-button")).to_be_disabled()
        assert "55 亿美元" not in page.locator("body").inner_text(), "future result visible before choice"
        if args.screenshots:
            page.screenshot(path=str(args.screenshots / "case-desktop.png"), full_page=True)
        page.locator('input[value="investigate"]').check()
        page.locator('[name="reason"]').fill("季度平均值不能代替当前可用现金，我需要更新的资料。")
        page.locator('[name="risk"]').fill("等待可能失去条款，但错误承诺会影响自身支付能力。")
        page.locator('[name="change"]').fill("取得可核查的融资和短期义务资料后，重新判断。")
        page.get_by_role("button", name="保存我的判断").click()
        expect(page.locator("#reveal-button")).to_be_enabled()
        expect(page.locator("#review")).to_be_hidden()
        page.reload()
        expect(page.locator("#saved-summary")).to_contain_text("先补充信息，再决定")
        expect(page.locator("#review")).to_be_hidden()
        page.locator("#reveal-button").click()
        expect(page.locator("#review")).to_be_visible()
        expect(page.locator("#choice-reflection")).to_contain_text("有条件的等待")
        page.locator('#review a[href="#evidence-E07"]').first.click()
        expect(page.locator("#evidence-E07")).to_have_attribute("open", "")
        page.locator('[name="transfer"]').fill("普通股没有相同权利，支出日期明确后需要另作现金安排。")
        page.get_by_role("button", name="写好后，查看复盘提示").click()
        expect(page.locator("#transfer-feedback")).to_be_visible()
        page.reload()
        expect(page.locator('#review')).to_be_hidden()
        page.locator("#reveal-button").click()
        expect(page.locator('[name="transfer"]')).to_have_value("普通股没有相同权利，支出日期明确后需要另作现金安排。")
        page.get_by_role("button", name="清除本机记录").click()
        expect(page.locator("#review")).to_be_hidden()
        page.reload()
        expect(page.locator("#saved-summary")).to_be_hidden()
        page.get_by_role("button", name="跳过练习，直接阅读").click()
        expect(page.locator("#review")).to_be_visible()
        expect(page.locator('[name="transfer"]')).to_have_value('')
        page.goto(base + "/cases/2008-goldman-capital-review.html")
        page.locator('[name="transfer"]').fill("变化的是资金期限与证券权利，不变的是需要核对风险。")
        page.get_by_role("button", name="写好后，查看复盘提示").click()
        expect(page.locator("#transfer-feedback")).to_be_visible()
        # Every current case and every option must have a complete, correctly mapped flow.
        for case in cases:
            route = base + f"/cases/{case['case_id']}.html"
            for option in case["options"]:
                page.goto(route)
                page.get_by_role("button", name="清除本机记录").click()
                initial = page.locator("body").inner_text()
                expect(page.locator('.hints article').first).to_be_hidden()
                assert case["actual_action"]["text"] not in initial, "actual action visible before review"
                for outcome in case["outcomes"]:
                    assert outcome["text"] not in initial, "future outcome visible before review"
                page.locator(f'input[value="{option["id"]}"]').check()
                for field in ("reason", "risk", "change"):
                    page.locator(f'[name="{field}"]').fill(f"{case['case_id']} / {option['id']} / {field}：测试填写与保存。")
                page.get_by_role("button", name="保存我的判断").click()
                page.reload()
                expect(page.locator("#saved-summary")).to_contain_text(option["label"])
                expect(page.locator("#review")).to_be_hidden()
                page.locator("#reveal-button").click()
                expect(page.locator("#choice-reflection")).to_have_text(option["reflection"])
                expect(page.locator("#review")).to_contain_text(case["actual_action"]["text"])
            # Start at the document and use Tab/Space/Enter through the full decision form.
            page.get_by_role("button", name="清除本机记录").click()
            page.goto(route)
            for _ in range(40):
                page.keyboard.press("Tab")
                if page.evaluate("document.activeElement.matches('input[type=radio]')"):
                    break
            else:
                raise AssertionError(f"keyboard cannot reach choices: {case['case_id']}")
            page.keyboard.press("Space")
            for field in ("reason", "risk", "change"):
                page.keyboard.press("Tab")
                assert page.evaluate("document.activeElement.name") == field
                page.keyboard.insert_text("键盘流程：核对假设、约束与改变条件。")
            page.keyboard.press("Tab")
            page.keyboard.press("Enter")
            expect(page.locator("#reveal-button")).to_be_focused()
            page.keyboard.press("Enter")
            expect(page.locator("#review-title")).to_be_focused()
            expect(page.locator("#review")).to_be_visible()
            page.locator('#review a[href^="#evidence-"]').first.focus()
            page.keyboard.press("Enter")
            assert page.locator(".evidence-list details[open]").count() > 0
            page.locator('[name="transfer"]').fill("先检查资金期限和付款来源，不把资金需求当成企业价值的新证据。")
            page.get_by_role("button", name="写好后，查看复盘提示").click()
            expect(page.locator("#transfer-feedback")).to_be_visible()
            if args.screenshots:
                page.goto(route.replace(".html", "-review.html"))
                page.screenshot(path=str(args.screenshots / f"{case['case_id']}-review-desktop.png"), full_page=True)
        for width in (390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            routes = ["index.html", "performance.html", "years.html", "sources.html", "research.html", "readings/patience-or-delay.html", "decisions/2013.html", "decisions/1958.html", "decisions/1961.html", "decisions/1962.html", "decisions/1963.html", "decisions/1964.html", "decisions/1965.html", "decisions/1966.html", "decisions/1967.html", "decisions/1989.html", "decisions/1993.html"]
            routes += ['decisions/1968.html', 'cases/tesco-replay.html', 'trades.html', 'trades.html#geico-1951']
            routes += [f'decisions/{year}.html' for year in (1987, 1991, 1992)]
            routes += [f'decisions/{year}.html' for year in range(1970, 1981)]
            routes += [f'decisions/{year}.html' for year in (2009, 2010)]
            routes += [f"cases/{c['case_id']}{suffix}.html" for c in cases for suffix in ("", "-review")]
            for route in routes:
                page.goto(base + "/" + route)
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"horizontal overflow: {width} {route}"
                if width == 390 and args.screenshots and route in {"index.html", "cases/2008-goldman-capital.html"}:
                    name = "home-mobile.png" if route == "index.html" else "case-mobile.png"
                    page.screenshot(path=str(args.screenshots / name), full_page=True)
                if width == 390 and args.screenshots and route == "cases/1985-textile-exit.html":
                    page.screenshot(path=str(args.screenshots / "textile-mobile.png"), full_page=True)
                if width == 390 and args.screenshots and route.startswith("cases/2014-tesco-reassessment"):
                    suffix = "review" if "-review.html" in route else "exercise"
                    page.screenshot(path=str(args.screenshots / f"tesco-{suffix}-mobile.png"), full_page=True)
                if width == 390 and args.screenshots and route.startswith("cases/1969-partnership-wind-down"):
                    suffix = "review" if "-review.html" in route else "exercise"
                    page.screenshot(path=str(args.screenshots / f"winddown-{suffix}-mobile.png"), full_page=True)
                if width == 390 and args.screenshots and route.startswith('cases/1991-salomon-intervention'):
                    if route.endswith('-review.html'):
                        page.locator('.timeline').screenshot(path=str(args.screenshots / 'salomon-timeline-mobile.png'))
                        page.locator('#evidence-E15 summary').click()
                        page.locator('#evidence-E15').screenshot(path=str(args.screenshots / 'salomon-evidence-mobile.png'))
                    else:
                        page.locator('.information').screenshot(path=str(args.screenshots / 'salomon-information-mobile.png'))
                        page.locator('#decision-form fieldset').screenshot(path=str(args.screenshots / 'salomon-options-mobile.png'))
                if width == 390 and route == "research.html":
                    page.locator("[data-topic-id]").first.locator("summary").click()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "open source overflows"
                    if args.screenshots:
                        page.screenshot(path=str(args.screenshots / "research-mobile.png"), full_page=True)
                    for identifier in ('1961-dempster-control', '1962-dempster-management-change',
                                       '1963-dempster-operating-sale', '1962-texas-national-workout',
                                       '1965-berkshire-control', '1965-concentration-ground-rule',
                                       '1966-partnership-new-partner-limit', '1966-hochschild-kohn-purchase',
                                       '1967-national-indemnity-purchase', '1967-drc-debenture-refinancing',
                                       '1993-dexter-stock-payment', '1976-geico-rescue', '1972-sees-purchase',
                                       '1989-usair-preferred', '2009-bnsf-cash-and-stock',
                                       *b2_sources):
                        card = page.locator(f'[data-topic-id="{identifier}"]')
                        if card.locator('details').get_attribute('open') is None:
                            card.locator('summary').click()
                        expect(card.locator('details')).to_have_attribute('open', '')
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), identifier
                        if args.screenshots:
                            card.screenshot(path=str(args.screenshots / f'{identifier}-mobile.png'))
                if route == 'research.html':
                    for identifier, href in b2_later_sources.items():
                        card = page.locator(f'[data-topic-id="{identifier}"]')
                        if card.locator('details').get_attribute('open') is None:
                            card.locator('summary').click()
                        expect(card.locator(f'a[href="{href}"]')).to_be_visible()
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'new card overflow: {identifier}'
                        if width == 390 and args.screenshots:
                            card.screenshot(path=str(args.screenshots / f'{identifier}-mobile.png'))
                if width == 390 and args.screenshots and route == "readings/patience-or-delay.html":
                    page.screenshot(path=str(args.screenshots / "reading-mobile.png"), full_page=True)
                if width == 390 and args.screenshots and route == 'decisions/1961.html':
                    page.locator('.year-scan').screenshot(path=str(args.screenshots / 'year-scan-mobile.png'))
                if width == 390 and args.screenshots and route == 'decisions/1966.html':
                    page.locator('.year-scan').screenshot(path=str(args.screenshots / 'year-1966-scan-mobile.png'))
                if width == 390 and args.screenshots and route == 'decisions/1968.html':
                    page.locator('.year-scan').screenshot(path=str(args.screenshots / 'year-1968-scan-mobile.png'))
                if width == 390 and args.screenshots and route in ('decisions/1972.html', 'decisions/1973.html', 'decisions/1974.html', 'decisions/1975.html'):
                    year = Path(route).stem
                    page.locator('[data-version-warning]').screenshot(path=str(args.screenshots / f'year-{year}-warning-mobile.png'))
                    page.locator('.year-scan').screenshot(path=str(args.screenshots / f'year-{year}-scan-mobile.png'))
                if width == 390 and args.screenshots and route == 'decisions/1993.html':
                    page.locator('aside.notice').screenshot(path=str(args.screenshots / 'year-1993-warning-mobile.png'))
                    page.locator('.year-scan').screenshot(path=str(args.screenshots / 'year-1993-scan-mobile.png'))
                if width == 390 and args.screenshots and route == 'decisions/1991.html':
                    page.locator('aside.notice').screenshot(path=str(args.screenshots / 'year-1991-warning-mobile.png'))
                if width == 390 and args.screenshots and route == 'decisions/1980.html':
                    page.locator('aside.notice').screenshot(path=str(args.screenshots / 'year-1980-warning-mobile.png'))
                    page.locator('.year-scan').screenshot(path=str(args.screenshots / 'year-1980-scan-mobile.png'))
                if width == 390 and args.screenshots and route == 'years.html':
                    page.locator('#coverage h2').scroll_into_view_if_needed()
                    page.screenshot(path=str(args.screenshots / 'year-ledger-mobile.png'))
        blocked = browser.new_context()
        blocked.add_init_script("Object.defineProperty(window, 'localStorage', {get() {throw new Error('storage disabled')}})")
        fallback = blocked.new_page()
        fallback.on("pageerror", lambda error: errors.append(str(error)))
        fallback.goto(case_url)
        fallback.locator('input[value="decline"]').check()
        for field in ("reason", "risk", "change"):
            fallback.locator(f'[name="{field}"]').fill("测试无法保存时仍可完成判断。")
        fallback.get_by_role("button", name="保存我的判断").click()
        expect(fallback.locator("#save-status")).to_contain_text("不允许本机保存")
        fallback.locator("#reveal-button").click()
        expect(fallback.locator("#review")).to_be_visible()
        nojs = browser.new_context(java_script_enabled=False)
        static = nojs.new_page()
        static.goto(base + '/trades.html#tesco')
        expect(static.locator('#stock-filter')).to_be_hidden()
        expect(static.locator('#tesco-2014 .letter-ref a').first).to_have_attribute('href', re.compile('2014.pdf#page=17'))
        expect(static.locator('#geico-1952')).to_be_visible()
        static.goto(base + '/cases/tesco-replay.html')
        expect(static.locator('noscript a')).to_be_visible()
        expect(static.locator('form').first).to_be_hidden()
        static.goto(case_url)
        static.get_by_role("link", name="进入完整静态复盘").click()
        expect(static.get_by_role("heading", name="行动、结果，以及判断的边界")).to_be_visible()
        static.goto(base + "/research.html")
        static.get_by_role('link', name='逐年筛查进度').click()
        expect(static.locator('[data-research-year]')).to_have_count(68)
        static.goto(base + '/research.html')
        static.locator("[data-topic-id]").first.locator("summary").click()
        expect(static.locator("[data-topic-id]").first.locator("details")).to_have_attribute("open", "")
        tnp = static.locator('[data-topic-id="1962-texas-national-workout"]')
        tnp.locator('summary').click()
        expect(tnp.locator('a[href="data/discovery-primary/1963.pdf#page=8"]')).to_be_visible()
        for identifier, source in (
            ('1966-partnership-new-partner-limit', '1965.pdf#page=4'),
            ('1966-hochschild-kohn-purchase', '1965.pdf#page=13'),
            ('1967-national-indemnity-purchase', '1967.pdf#page=3'),
            ('1967-drc-debenture-refinancing', '1967.pdf#page=7'),
            ('1993-dexter-stock-payment', 'usitc-footwear-1993.pdf#page=74'),
            *b2_sources.items(),
        ):
            card = static.locator(f'[data-topic-id="{identifier}"]')
            card.locator('summary').click()
            expect(card.locator(f'a[href="data/discovery-primary/{source}"]')).to_be_visible()
        dexter_nojs = static.locator('[data-topic-id="1993-dexter-stock-payment"]')
        for source in ('wc115_brc_08_ptd.pdf#page=17', 'petitions?page=1479', 'Federal_Register_1993-11-30-'):
            expect(dexter_nojs.locator(f'a[href*="{source}"]')).to_be_visible()
        expect(dexter_nojs).to_contain_text('暂缓成篇')
        geico_nojs = static.locator('[data-topic-id="1976-geico-rescue"]')
        if geico_nojs.locator('details').get_attribute('open') is None:
            geico_nojs.locator('summary').click()
        expect(geico_nojs.locator('details')).to_have_attribute('open', '')
        for source in geico_sources:
            expect(geico_nojs.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        expect(geico_nojs).to_contain_text('尚非完整案例')
        expect(geico_nojs).to_contain_text('私人信首次公开时间未知')
        expect(geico_nojs).to_contain_text('馆藏目录不是招股书正文')
        expect(geico_nojs).to_contain_text('不是秋季最新财务')
        sees_nojs = static.locator('[data-topic-id="1972-sees-purchase"]')
        if sees_nojs.locator('details').get_attribute('open') is None:
            sees_nojs.locator('summary').click()
        for source in sees_sources:
            if source.get('url'):
                expect(sees_nojs.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        expect(sees_nojs).to_contain_text('尚非完整案例')
        expect(sees_nojs).to_contain_text('未取得合同正文')
        usair_nojs = static.locator('[data-topic-id="1989-usair-preferred"]')
        usair_nojs.locator('summary').click()
        for source in usair_sources:
            expect(usair_nojs.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        for boundary in usair_boundaries:
            expect(usair_nojs).to_contain_text(boundary)
        bnsf_nojs = static.locator('[data-topic-id="2009-bnsf-cash-and-stock"]')
        bnsf_nojs.locator('summary').click()
        for source in bnsf_sources:
            if source.get('url'):
                expect(bnsf_nojs.locator(f'a[href="{source["url"]}"]')).to_be_visible()
        for boundary in bnsf_boundaries:
            expect(bnsf_nojs).to_contain_text(boundary)
        static.get_by_role("link", name="打开深读文章").click()
        expect(static.locator(".prose table")).to_be_visible()
        static.goto(base + '/research.html')
        for identifier, href in b2_later_sources.items():
            card = static.locator(f'[data-topic-id="{identifier}"]')
            if card.locator('details').get_attribute('open') is None:
                card.locator('summary').click()
            expect(card.locator(f'a[href="{href}"]')).to_be_visible()
            expect(card).to_contain_text('不是完整练习')
        for year in (1972, 1973, 1974, 1975):
            static.goto(base + f'/decisions/{year}.html')
            expect(static.locator('[data-version-warning]')).to_be_visible()
            expect(static.locator('[data-version-warning] a')).to_be_visible()
        static.goto(base + '/decisions/1980.html')
        expect(static.locator('aside.notice')).to_contain_text('截断')
        expect(static.locator('aside.notice a')).to_have_attribute('href', 'https://www.berkshirehathaway.com/letters/1980.html')
        expect(static.locator('a[href="../research.html#1980-rockford-bank-disposition"]')).to_be_visible()
        static.goto(base + '/cases/1991-salomon-intervention.html')
        expect(static.locator('#review')).to_be_hidden()
        static.get_by_role('link', name='进入完整静态复盘').click()
        expect(static.locator('.timeline article')).to_have_count(4)
        static.locator('#evidence-E15 summary').click()
        expect(static.locator('#evidence-E15')).to_contain_text('PDF 48／印刷 890')
        expect(static.locator('#evidence-E15 a')).to_have_attribute('href', 'https://fraser.stlouisfed.org/docs/publications/FRB/1990s/frb_111991.pdf')
        assert not errors, errors
        browser.close()
    print(f"Browser checks passed for {len(cases)} cases + {len(discovery['topics'])} pending research topics + 1 reading: all choices, no spoilers, save/restore/reveal, keyboard, evidence, transfer, reset, mobile/tablet, storage blocked, JavaScript disabled.")


if __name__ == "__main__":
    main()
