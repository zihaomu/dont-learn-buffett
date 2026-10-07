#!/usr/bin/env python3
"""Exercise the local learning flow in Chromium; optionally save QA screenshots."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--executable", type=Path, default=Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    args = parser.parse_args()
    base = args.url.rstrip("/")
    errors = []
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
        expect(page.locator(".notice")).to_contain_text("这不是 18 个完成案例")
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
        page.get_by_role("button", name="清除本机记录").click()
        expect(page.locator("#review")).to_be_hidden()
        page.reload()
        expect(page.locator("#saved-summary")).to_be_hidden()
        page.get_by_role("button", name="跳过练习，直接阅读").click()
        expect(page.locator("#review")).to_be_visible()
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
            routes = ["index.html", "performance.html", "years.html", "sources.html", "research.html", "readings/patience-or-delay.html", "decisions/2013.html"]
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
                if width == 390 and route == "research.html":
                    page.locator("[data-topic-id]").first.locator("summary").click()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "open source overflows"
                    if args.screenshots:
                        page.screenshot(path=str(args.screenshots / "research-mobile.png"), full_page=True)
                if width == 390 and args.screenshots and route == "readings/patience-or-delay.html":
                    page.screenshot(path=str(args.screenshots / "reading-mobile.png"), full_page=True)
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
        static.goto(case_url)
        static.get_by_role("link", name="进入完整静态复盘").click()
        expect(static.get_by_role("heading", name="行动、结果，以及判断的边界")).to_be_visible()
        static.goto(base + "/research.html")
        static.locator("[data-topic-id]").first.locator("summary").click()
        expect(static.locator("[data-topic-id]").first.locator("details")).to_have_attribute("open", "")
        static.get_by_role("link", name="打开深读文章").click()
        expect(static.locator(".prose table")).to_be_visible()
        assert not errors, errors
        browser.close()
    print(f"Browser checks passed for {len(cases)} cases + {len(discovery['topics'])} pending research topics + 1 reading: all choices, no spoilers, save/restore/reveal, keyboard, evidence, transfer, reset, mobile/tablet, storage blocked, JavaScript disabled.")


if __name__ == "__main__":
    main()
