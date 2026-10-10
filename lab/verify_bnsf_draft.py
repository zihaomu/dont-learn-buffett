#!/usr/bin/env python3
"""Local engineering checks for the BNSF draft; not an independent reader trial."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

IDENTIFIER = '2009-bnsf-cash-and-stock'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8766')
    parser.add_argument('--screenshots', type=Path, default=Path('.cache/qa-bnsf-draft'))
    args = parser.parse_args()
    args.screenshots.mkdir(parents=True, exist_ok=True)
    base = args.url.rstrip('/')
    route = f'{base}/cases/{IDENTIFIER}.html'
    errors = []
    with sync_playwright() as p:
        executable = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        launch = {'headless': True}
        if executable.is_file():
            launch['executable_path'] = str(executable)
        browser = p.chromium.launch(**launch)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        page = context.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(base + '/index.html')
        expect(page.locator('[data-draft-entry]')).to_be_visible()
        ready = page.request.get(base + '/data/cases.json').json()
        assert len(ready) == 6 and IDENTIFIER not in {c['case_id'] for c in ready}
        draft = page.request.get(base + '/data/draft-cases.json').json()[0]
        assert draft['status'] == 'draft'
        page.goto(route)
        expect(page.locator('[data-draft-notice]')).to_be_visible()
        expect(page.locator('.info-card')).to_have_count(8)
        expect(page.locator('.info-card.reconstruction')).to_have_count(2)
        expect(page.locator('.info-card').filter(has_text='有现金，不等于都能拿来支付')).to_contain_text('管理层认为流动性足以覆盖')
        expect(page.locator('.info-card').filter(has_text='待批方案：现金和股票都要付')).to_contain_text('不保证交割日市值')
        initial = page.locator('body').inner_text()
        for spoiler in [draft['actual_action']['text'], *(o['text'] for o in draft['outcomes']),
                        '92.25%', '158.7 亿美元', '四套经营预测', '最后仍接受了', '信任 Matt Rose', '预计现金对价约 158 亿美元']:
            assert spoiler not in initial, f'draft leaks later information: {spoiler}'
        page.screenshot(path=str(args.screenshots / 'draft-desktop.png'), full_page=True)
        for option in draft['options']:
            page.get_by_role('button', name='清除本机记录').click()
            page.locator(f'input[value="{option["id"]}"]').focus()
            page.keyboard.press('Space')
            for field in ('reason', 'risk', 'change'):
                page.locator(f'[name="{field}"]').fill(f'工程检查：{option["id"]} / {field}，不是读者反馈。')
            page.get_by_role('button', name='保存我的判断').click()
            page.reload()
            expect(page.locator('#saved-summary')).to_contain_text(option['label'])
            expect(page.locator('#review')).to_be_hidden()
            page.locator('#reveal-button').focus()
            page.keyboard.press('Enter')
            expect(page.locator('#review')).to_be_visible()
            expect(page.locator('#choice-reflection')).to_have_text(option['reflection'])
        for number in range(1, 25):
            evidence = page.locator(f'#evidence-E{number:02d}')
            evidence.locator('summary').click()
            expect(evidence.locator('a').first).to_be_visible()
        expect(page.locator('#evidence-E18')).to_contain_text('复盘资料')
        expect(page.locator('#evidence-E04')).to_contain_text('教学重建依据')
        expect(page.locator('#evidence-E20')).to_contain_text('PDF 87／印刷 78')
        expect(page.locator('#evidence-E22')).to_contain_text('将支付')
        expect(page.locator('#transfer')).to_contain_text('批准、补证还是不整购')
        page.locator('[name="transfer"]').fill('取消换股后，重新核可用现金、债务期限及卖方是否接受；不假设全现金更好。')
        page.get_by_role('button', name='写好后，查看复盘提示').click()
        expect(page.locator('#transfer-feedback')).to_be_visible()
        for width in (390, 768):
            page.set_viewport_size({'width': width, 'height': 844})
            page.goto(route)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            expect(page.locator('#review')).to_be_hidden()
            if width == 390:
                page.locator('.information').screenshot(path=str(args.screenshots / 'information-mobile.png'))
                page.locator('#decision-form fieldset').screenshot(path=str(args.screenshots / 'options-mobile.png'))
            page.goto(route.replace('.html', '-review.html'))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            expect(page.locator('[data-draft-notice]')).to_be_visible()
            if width == 390:
                page.locator('.prose table').screenshot(path=str(args.screenshots / 'payment-scopes-mobile.png'))
                page.locator('.timeline').screenshot(path=str(args.screenshots / 'timeline-mobile.png'))
        blocked = browser.new_context()
        blocked.add_init_script("Object.defineProperty(window, 'localStorage', {get() {throw new Error('storage disabled')}})")
        fallback = blocked.new_page()
        fallback.goto(route)
        fallback.locator('input[value="seek-verification"]').check()
        for field in ('reason', 'risk', 'change'):
            fallback.locator(f'[name="{field}"]').fill('存储禁用工程测试')
        fallback.get_by_role('button', name='保存我的判断').click()
        expect(fallback.locator('#save-status')).to_contain_text('不允许本机保存')
        fallback.locator('#reveal-button').click()
        expect(fallback.locator('#review')).to_be_visible()
        nojs = browser.new_context(java_script_enabled=False)
        static = nojs.new_page()
        static.goto(route)
        static.get_by_role('link', name='进入完整静态复盘').click()
        expect(static.locator('[data-draft-notice]')).to_be_visible()
        static.locator('#evidence-E18 summary').click()
        expect(static.locator('#evidence-E18')).to_contain_text('未提供给 Berkshire')
        page.goto(route)
        page.get_by_role('button', name='清除本机记录').click()
        page.reload()
        expect(page.locator('#saved-summary')).to_be_hidden()
        expect(page.locator('#review')).to_be_hidden()
        assert not errors, errors
        browser.close()
    print('BNSF draft: 3 choices, no spoilers, persistence, keyboard, 24 evidence cards, transfer, reset, 390/768 px, no storage and no JS passed; NOT an independent review or reader trial.')


if __name__ == '__main__':
    main()
