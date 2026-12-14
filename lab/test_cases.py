"""Regression tests for chronology, references, and output verification."""
from __future__ import annotations

import copy
import json
import csv
import subprocess
import sys
import tempfile
import unittest
from html import unescape
from pathlib import Path
from datetime import date

from case_data import ROOT, load_content, validate_case, latest_public_date, review_fingerprint
from case_site import performance_page, index_page, build_site, sources_page, year_page
from verify_site import verify_site
from discovery_data import load_discovery, validate_discovery


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        cases, sources = load_content()
        self.case = copy.deepcopy(next(c for c in cases if c["case_id"] == "2008-goldman-capital"))
        self.sources = copy.deepcopy(sources)

    def test_future_publication_is_not_known_then(self):
        self.sources["gs-2008-q3"]["public_at"] = "2008-09-23"
        with self.assertRaisesRegex(ValueError, "future source"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_unknown_publication_is_not_known_then(self):
        self.sources["gs-2008-q3"]["public_at_status"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unverified"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_reconstruction_cannot_be_disguised_as_public(self):
        self.case["information"][-1]["kind"] = "public"
        with self.assertRaisesRegex(ValueError, "boundary mismatch"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_missing_article_evidence_fails(self):
        with self.assertRaisesRegex(ValueError, "missing evidence"):
            validate_case(self.case, self.sources, self.case["article"] + " [unknown](#evidence-NOT-REAL)")

    def test_duplicate_evidence_fails(self):
        self.case["evidence"].append(copy.deepcopy(self.case["evidence"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_monthly_publication_uses_month_end(self):
        source = {"public_at": "1984-02", "public_at_precision": "month", "public_at_basis": "archival publication metadata"}
        self.assertEqual(latest_public_date(source), date(1984, 2, 29))

    def test_monthly_publication_needs_evidence(self):
        with self.assertRaisesRegex(ValueError, "publication evidence"):
            latest_public_date({"public_at": "1985-06", "public_at_precision": "month"})

    def test_monthly_issue_not_assumed_public_by_midmonth(self):
        cases, sources = load_content()
        case = copy.deepcopy(next(c for c in cases if c["case_id"] == "1985-textile-exit"))
        case["decision_cutoff"] = "1985-06-15"
        with self.assertRaisesRegex(ValueError, "future source"):
            validate_case(case, sources, case["article"])

    def test_completed_case_is_removed_from_queue(self):
        cases, _ = load_content()
        ready = [c for c in cases if c["status"] in {"reviewed", "published"}]
        output = index_page(ready)
        self.assertNotIn("纺织业务 · 研究中", output)
        self.assertIn("cases/1985-textile-exit.html", output)

    def test_pages_entry_and_replay_follow_evidence_order(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            build_site(root)
            self.assertTrue((root / ".nojekyll").exists())
            home = (root / "index.html").read_text()
            self.assertLess(home.index('href="cases/tesco-replay.html"'), home.index('id="cases"'))
            self.assertLess(home.index('id="cases"'), home.index('class="discovery-entry"'))
            replay = (root / "cases/tesco-replay.html").read_text()
            sections = replay.split("<section data-step")[1:]
            self.assertEqual(len(sections), 5)
            self.assertIn('tesco-2014-09-22-trading-update.pdf', sections[0])
            self.assertIn('tesco-2014-10-23-interim-results.pdf', sections[2])
            self.assertIn('2014.pdf#page=17', sections[4])
            for term in ('2.63 亿', '全年利润指引', 'interim-results.pdf'):
                self.assertNotIn(term, ''.join(sections[:2]))
            for term in ('写信时已退出', '卖得太慢', '0.2%', '2014.pdf#page=17'):
                self.assertNotIn(term, ''.join(sections[:4]))
            self.assertNotIn('raw_data/', replay)
            self.assertNotIn('draft-cases', replay)

    def test_tesco_later_results_cannot_enter_public_information(self):
        cases, sources = load_content()
        case = copy.deepcopy(next(c for c in cases if c["case_id"] == "2014-tesco-reassessment"))
        next(e for e in case["evidence"] if e["evidence_id"] == "E10")["availability"] = "public"
        with self.assertRaisesRegex(ValueError, "future source"):
            validate_case(case, sources, case["article"])

    def test_tesco_recollection_is_not_contemporary_information(self):
        cases, sources = load_content()
        case = copy.deepcopy(next(c for c in cases if c["case_id"] == "2014-tesco-reassessment"))
        next(e for e in case["evidence"] if e["evidence_id"] == "E07")["availability"] = "public"
        with self.assertRaisesRegex(ValueError, "unverified"):
            validate_case(case, sources, case["article"])

    def test_private_partnership_letter_is_not_public_by_its_date(self):
        cases, sources = load_content()
        case = copy.deepcopy(next(c for c in cases if c['case_id'] == '1969-partnership-wind-down'))
        next(e for e in case['evidence'] if e['evidence_id'] == 'E05')['availability'] = 'public'
        with self.assertRaisesRegex(ValueError, 'unverified'):
            validate_case(case, sources, case['article'])

    def test_winddown_later_plans_stay_in_review(self):
        cases, _ = load_content()
        case = next(c for c in cases if c['case_id'] == '1969-partnership-wind-down')
        later = {'E08', 'E09', 'E10', 'E11', 'E12', 'E13', 'E14'}
        for card in case['information']:
            self.assertFalse(set(card['evidence_ids']) & later)
        for evidence in case['evidence']:
            if evidence['evidence_id'] in later:
                self.assertEqual(evidence['availability'], 'retrospective')

    def test_april_issue_is_not_assumed_available_early_april(self):
        cases, sources = load_content()
        case = copy.deepcopy(next(c for c in cases if c['case_id'] == '1969-partnership-wind-down'))
        case['decision_cutoff'] = '1969-04-10'
        with self.assertRaisesRegex(ValueError, 'future source'):
            validate_case(case, sources, case['article'])

    def test_core_content_change_requires_review(self):
        self.case["information"][0]["text"] += " Changed fact."
        with self.assertRaisesRegex(ValueError, "content changed"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_outcome_render_fields_are_checked_before_build(self):
        for field in ('date', 'title', 'text'):
            for value in (None, '', '  ', 1991):
                with self.subTest(field=field, value=value):
                    case = copy.deepcopy(self.case)
                    case['outcomes'][0][field] = value
                    with self.assertRaisesRegex(ValueError, 'incomplete outcome'):
                        validate_case(case, self.sources, case['article'])
        self.case['outcomes'] = []
        with self.assertRaisesRegex(ValueError, 'missing outcomes'):
            validate_case(self.case, self.sources, self.case['article'])

    def test_salomon_later_actions_are_not_predecision_information(self):
        cases, sources = load_content()
        case = next(c for c in cases if c['case_id'] == '1991-salomon-intervention')
        self.assertEqual(case['decision_cutoff'], '1991-08-15')
        self.assertIn('不是真实会议时刻', case['cutoff_label'])
        self.assertIn('不是实际董事会议案', case['reconstruction_notice'])
        before_choice = ' '.join([case['summary'], case['scene'], case['reconstruction_notice'],
                                  case['cutoff_label'], case['role'], *case['constraints'],
                                  *(card['text'] for card in case['information']),
                                  *(option[field] for option in case['options'] for field in ('label', 'reason', 'cost'))])
        for spoiler in ('8 月 16 日', '接任安排', '正式任职', '和解'):
            self.assertNotIn(spoiler, before_choice)
        later = {f'E{i:02d}' for i in range(7, 15)}
        for card in case['information']:
            self.assertEqual(card['kind'], 'reconstruction')
            self.assertFalse(set(card['evidence_ids']) & later)
        evidence = {e['evidence_id']: e for e in case['evidence']}
        for identifier in later:
            self.assertEqual(evidence[identifier]['availability'], 'retrospective')
        self.assertEqual(evidence['E15']['availability'], 'reconstructed')
        self.assertIn('Buffett', evidence['E15']['boundary'])
        for identifier in ('E03', 'E09', 'E11', 'E15'):
            with self.subTest(evidence=identifier):
                changed = copy.deepcopy(case)
                next(e for e in changed['evidence'] if e['evidence_id'] == identifier)['availability'] = 'public'
                with self.assertRaisesRegex(ValueError, 'future source|unverified'):
                    validate_case(changed, sources, changed['article'])

    def test_article_change_requires_review(self):
        with self.assertRaisesRegex(ValueError, "content changed"):
            validate_case(self.case, self.sources, self.case["article"] + "\nNew conclusion.")

    def test_source_change_requires_review(self):
        self.sources["gs-2008-q3"]["limitations"] += " New limitation."
        with self.assertRaisesRegex(ValueError, "content changed"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_unrelated_source_does_not_invalidate_review(self):
        self.sources["wpc-ar-1972"]["limitations"] += " New limitation."
        validate_case(self.case, self.sources, self.case["article"])

    def test_missing_receipt_requires_review(self):
        self.case["review"].pop("content_sha256")
        with self.assertRaisesRegex(ValueError, "review receipt missing"):
            validate_case(self.case, self.sources, self.case["article"])

    def test_local_source_bytes_are_part_of_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            paths = []
            for source_id in {e["source_id"] for e in self.case["evidence"]}:
                source = self.sources[source_id]
                if source.get("local_path"):
                    path = root / source["local_path"]
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b"Original test source")
                    paths.append(path)
            self.case["review"]["content_sha256"] = review_fingerprint(self.case, self.sources, self.case["article"], root)
            validate_case(self.case, self.sources, self.case["article"], root)
            paths[0].write_bytes(b"Changed test source")
            with self.assertRaisesRegex(ValueError, "content changed"):
                validate_case(self.case, self.sources, self.case["article"], root)

    def test_return_comparison_rebases_instead_of_using_old_cumulative(self):
        rows = [{"year": "1965", "buffett_return_pct": "10", "sp500_total_return_from_berkshire_pct": "20", "buffett_cumulative": "99999"},
                {"year": "1966", "buffett_return_pct": "10", "sp500_total_return_from_berkshire_pct": "20", "buffett_cumulative": "199999"}]
        early_report = json.loads((ROOT / "content/partnership-returns.json").read_text())
        output = performance_page(rows, early_report)
        self.assertIn("1.21×", output)
        self.assertIn("1.44×", output)
        self.assertNotIn("199999", output)
        self.assertIn("有限合伙人结果", output)
        self.assertIn("Dow 含股息", output)
        self.assertIn("32.2%", output)


class GeneratedLinksTests(unittest.TestCase):
    def test_missing_anchor_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "index.html").write_text('<html lang="zh-CN"><title>A</title><a href="#missing">B</a></html>')
            with self.assertRaisesRegex(ValueError, "missing anchor"):
                verify_site(Path(d))

    def test_escape_from_output_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "index.html").write_text('<html lang="zh-CN"><title>A</title><a href="../private.txt">B</a></html>')
            with self.assertRaisesRegex(ValueError, "escaping"):
                verify_site(Path(d))


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        cases, _ = load_content()
        self.case_ids = {c["case_id"] for c in cases if c["status"] in {"reviewed", "published"}}
        self.data = load_discovery(self.case_ids)

    def test_discovery_cannot_be_promoted_by_status(self):
        self.data["topics"][0]["status"] = "reviewed"
        with self.assertRaisesRegex(ValueError, "not reviewed cases"):
            validate_discovery(self.data, self.case_ids)

    def test_research_gaps_are_required(self):
        self.data["topics"][0]["gaps"] = ""
        with self.assertRaisesRegex(ValueError, "missing discovery field"):
            validate_discovery(self.data, self.case_ids)

    def test_geico_research_keeps_access_and_time_boundaries(self):
        topic = next(t for t in self.data['topics'] if t['id'] == '1976-geico-rescue')
        self.assertEqual(topic['status'], 'source_located')
        self.assertNotIn(topic['id'], self.case_ids)
        self.assertIn('尚非完整案例', topic['gaps'])
        self.assertIn('私人信首次公开时间未知', topic['gaps'])
        self.assertIn('原页目检受限', topic['gaps'])
        locators = {s.get('url', ''): s['locator'] for s in topic['sources']}
        private = next(v for k, v in locators.items() if 'Buffett-Letter-about-GEICO-1976.pdf' in k)
        self.assertIn('原件来源链', private)
        self.assertIn('不是公众信息', private)
        annual = next(v for k, v in locators.items() if '1976-GEICO-10K.pdf' in k)
        self.assertIn('1977-03-28', annual)
        self.assertIn('不是事前材料', annual)
        correction = next(v for k, v in locators.items() if 'dig111576.pdf' in k)
        self.assertIn('不得提前', correction)

    def test_geico_prospectus_catalog_is_not_the_prospectus(self):
        topic = next(t for t in self.data['topics'] if t['id'] == '1976-geico-rescue')
        self.assertIn('馆藏目录不是招股书正文', topic['gaps'])
        self.assertIn('申报日期记载不同', topic['gaps'])
        locators = {s.get('url', ''): s['locator'] for s in topic['sources']}
        catalog = next(v for k, v in locators.items() if 'apps.lib.purdue.edu' in k)
        self.assertIn('未取得招股书正文', catalog)
        baseline = next(v for k, v in locators.items() if '1975-GEICO-10K.pdf' in k)
        self.assertIn('不是秋季最新财务', baseline)
        self.assertIn('首次公开未核', baseline)
        effective = next(v for k, v in locators.items() if 'dig111876.pdf' in k)
        self.assertIn('不得把公告提前', effective)

    def test_sees_research_separates_contract_index_cost_and_hindsight(self):
        topic = next(t for t in self.data['topics'] if t['id'] == '1972-sees-purchase')
        self.assertEqual(topic['status'], 'source_located')
        self.assertNotIn(topic['id'], self.case_ids)
        for boundary in ('尚非完整案例', '合同正文', '独立财报', '不把交割日当作最初承诺日'):
            self.assertIn(boundary, topic['gaps'])
        locators = {s.get('url', s.get('local_path')): s['locator'] for s in topic['sources']}
        index = next(v for k, v in locators.items() if '1972-Blue-Chip-Stamps-10K.pdf' in k)
        self.assertIn('未取得合同正文', index)
        self.assertIn('1972-05-30', index)
        subsequent = next(v for k, v in locators.items() if '1973-Blue-Chip-Stamps-10K.pdf' in k)
        self.assertIn('99% 权益累计成本', subsequent)
        self.assertIn('不等于一月单笔付款', subsequent)
        buyer = next(v for k, v in locators.items() if '1971-Blue-Chip-Stamps-10K.pdf' in k)
        self.assertIn('不是 See’s 独立财报', buyer)
        retrospective = next(v for k, v in locators.items() if k.endswith('2007.pdf'))
        self.assertIn('不是收购前信息', retrospective)

    def test_duplicate_topics_are_rejected(self):
        self.data["topics"].append(copy.deepcopy(self.data["topics"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate/invalid"):
            validate_discovery(self.data, self.case_ids)

    def test_b2_candidates_keep_execution_and_source_limits(self):
        topics = {t['id']: t for t in self.data['topics']}
        identifiers = ('1970-tax-exempt-bond-selection', '1971-home-auto-acquisition',
                       '1972-insurance-underwriting-discipline', '1973-berkshire-long-term-financing')
        for identifier in identifiers:
            self.assertEqual(topics[identifier]['status'], 'source_located')
            self.assertNotIn(identifier, self.case_ids)
        self.assertIn('不是已经核实的成交', topics[identifiers[0]]['record'])
        self.assertIn('漏掉', topics[identifiers[1]]['gaps'])
        self.assertIn('不代表全行业', topics[identifiers[2]]['gaps'])
        self.assertEqual(topics[identifiers[3]]['years'], [1973, 1980])
        self.assertNotIn(1972, topics[identifiers[3]]['years'])
        self.assertIn('另一笔', topics[identifiers[3]]['record'])
        self.assertIn('不是完整合同', topics[identifiers[3]]['gaps'])

    def test_1967_candidates_keep_authorship_and_financing_stage_boundaries(self):
        topics = {t['id']: t for t in self.data['topics']}
        insurance = topics['1967-national-indemnity-purchase']
        debt = topics['1967-drc-debenture-refinancing']
        for topic in (insurance, debt):
            self.assertEqual(topic['status'], 'source_located')
            self.assertNotIn(topic['id'], self.case_ids)
        self.assertIn('不称为 Buffett 亲笔股东信', insurance['gaps'])
        self.assertIn('最初拟议', debt['record'])
        self.assertIn('825 万美元、7%', debt['record'])
        self.assertIn('660 万美元、最低年息 8%', debt['record'])
        self.assertIn('不能用 1969 财务倒推', debt['gaps'])
        self.assertTrue(any('原页图像未取得' in s['locator'] for s in debt['sources']))
        self.assertTrue(any('不是实际收到资金证明' in s['locator'] for s in debt['sources']))

    def test_escaping_source_is_rejected(self):
        self.data["topics"][0]["sources"][0]["local_path"] = "../private.pdf"
        with self.assertRaisesRegex(ValueError, "missing/escaping"):
            validate_discovery(self.data, self.case_ids)

    def test_unsafe_source_url_is_rejected(self):
        source = self.data["topics"][0]["sources"][0]
        source.pop("local_path")
        source["url"] = "javascript:alert(1)"
        with self.assertRaisesRegex(ValueError, "unsafe"):
            validate_discovery(self.data, self.case_ids)

    def test_reading_requires_a_separate_status(self):
        self.data["reading"]["status"] = "reviewed"
        with self.assertRaisesRegex(ValueError, "not a reviewed case"):
            validate_discovery(self.data, self.case_ids)

    def test_deepening_is_tied_to_existing_cases(self):
        self.data["deepening"][0]["case_id"] = "nonexistent-case"
        with self.assertRaisesRegex(ValueError, "existing cases"):
            validate_discovery(self.data, self.case_ids)

    def test_promoted_topic_needs_a_ready_case(self):
        with self.assertRaisesRegex(ValueError, "existing ready case"):
            validate_discovery(self.data, self.case_ids - {"2014-tesco-reassessment"})

    def test_promoted_topic_cannot_also_be_pending(self):
        self.data["promoted"][0]["id"] = self.data["topics"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate/invalid promoted"):
            validate_discovery(self.data, self.case_ids)

    def test_promoted_case_is_not_counted_twice(self):
        duplicate = copy.deepcopy(self.data["promoted"][0])
        duplicate["id"] = "another-tesco-topic"
        self.data["promoted"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "duplicate promoted case"):
            validate_discovery(self.data, self.case_ids)


class BuildTests(unittest.TestCase):
    def test_version_conflicts_are_visible_without_javascript(self):
        reviews = json.loads((ROOT / 'content/letter-reviews.json').read_text())
        inventory = [{**reviews[str(year)], 'document_id': str(year), 'filename_year': year}
                     for year in (1972, 1973)]
        index = sources_page([], {}, inventory)
        for record in inventory:
            identifier = record['document_id']
            self.assertIn(f'data-version-source="{identifier}"', index)
            page = year_page(record['filename_year'], [], [], {identifier: record})
            self.assertIn(f'data-version-warning="{record["completeness_status"]}"', page)
            self.assertIn(record['original_url'], page)
            self.assertIn(record['completeness_note'], unescape(page))
            self.assertIn('第三方转载', page)
        self.assertIn('50%', index)
        self.assertIn('60%', index)
        self.assertIn('漏掉', index)

    def test_source_completeness_notice_follows_inventory(self):
        inventory = [
            {'document_id': '1993', 'filename_year': 1993, 'completeness_status': 'truncated'},
            {'document_id': '2024', 'filename_year': 2024, 'completeness_status': 'unchecked'},
        ]
        page = sources_page([], {}, inventory)
        self.assertIn('2 份信件 PDF', page)
        self.assertIn('data-truncated-source="1993" href="decisions/1993.html"', page)
        self.assertNotIn('data-truncated-source="2024"', page)
        self.assertNotIn('1983', page)
        inventory[0]['completeness_status'] = 'unchecked'
        self.assertNotIn('已确认', sources_page([], {}, inventory))

    def test_legacy_downloads_have_explicit_migration_destinations(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = build_site(root)
            verify_site(root)
            discovery = json.loads((root / "data/discovery.json").read_text())
            cases = json.loads((root / "data/cases.json").read_text())
            canonical, _ = load_content()
            self.assertEqual({c['case_id'] for c in cases}, {c['case_id'] for c in canonical if c['status'] in {'reviewed', 'published'}})
            self.assertEqual(result["research_topics"], len(discovery["topics"]))
            self.assertEqual(result["readings"], 1)
            research = (root / "research.html").read_text()
            self.assertEqual(research.count("data-topic-id="), len(discovery['topics']))
            self.assertIn('已定位的记录：', research)
            self.assertNotIn('信里记下了什么：', research)
            self.assertIn('查看来源与研究缺口', research)
            self.assertIn('仅按标注范围核对了所列材料', research)
            self.assertNotIn('仅核对了所列原信段落', research)
            self.assertEqual(research.count("data-promoted-case="), len(discovery['promoted']))
            self.assertIn('id="1969-partnership-wind-down"', research)
            self.assertNotIn('data-topic-id="1969-partnership-wind-down"', research)
            self.assertIn('id="2013-tesco-delayed-exit"', research)
            self.assertNotIn('data-topic-id="2013-tesco-delayed-exit"', research)
            self.assertIn(f"这不是 {len(cases) + len(discovery['topics'])} 个完成案例", research)
            dexter = next(t for t in discovery['topics'] if t['id'] == '1993-dexter-stock-payment')
            self.assertEqual(dexter['status'], 'source_located')
            self.assertNotIn('1993-dexter-stock-payment', {c['case_id'] for c in cases})
            self.assertIn('最初承诺日期', research)
            self.assertIn('暂缓成篇', dexter['gaps'])
            self.assertIn('两页日期不同', dexter['gaps'])
            self.assertTrue(any('wc115_brc_08_ptd.pdf#page=17' in s.get('url', '') for s in dexter['sources']))
            self.assertTrue(any('26834' in s['title'] for s in dexter['sources']))
            self.assertTrue(any('PMN 94-0010' in s['locator'] and '1993-11-01' in s['locator'] for s in dexter['sources']))
            self.assertIn('首次公开时间未知', research)
            geico = next(t for t in discovery['topics'] if t['id'] == '1976-geico-rescue')
            for source in geico['sources']:
                self.assertIn(source['url'], research)
            year_1976 = (root / 'decisions/1976.html').read_text()
            self.assertIn('research.html#1976-geico-rescue', year_1976)
            self.assertIn('决策前准备金与法定资本', year_1976)
            self.assertIn('data-cutoff-cases="0"', year_1976)
            self.assertEqual((root / 'data/discovery-primary/usitc-footwear-1993.pdf').read_bytes(),
                             (ROOT / 'raw_data/primary/dexter-context/usitc-footwear-1993.pdf').read_bytes())
            year_1993 = (root / 'decisions/1993.html').read_text()
            self.assertIn('副本不完整', year_1993)
            self.assertIn('Kirby', year_1993)
            self.assertIn('https://www.berkshirehathaway.com/letters/1993.html', year_1993)
            self.assertIn('data-truncated-source="1993"', (root / 'sources.html').read_text())
            self.assertIn("research.html", (root / "index.html").read_text())
            self.assertIn("research.html#2013-tesco-delayed-exit", (root / "decisions/2013.html").read_text())
            reading = (root / "readings/patience-or-delay.html").read_text()
            self.assertIn("../data/discovery-primary/2014.pdf#page=17", reading)
            self.assertNotIn("../../raw_data/", reading)
            retired = json.loads((root / "data/decisions.json").read_text())
            self.assertEqual(retired["status"], "retired")
            self.assertTrue((root / "data" / retired["replacement"]).is_file())
            manifest = json.loads((root / "data/source_manifest.json").read_text())
            for field in ("sources", "letter_inventory", "cases", "partnership_returns"):
                self.assertTrue((root / "data" / manifest[field]).is_file())
            with (root / "data/events.csv").open(encoding="utf-8", newline="") as stream:
                events = list(csv.DictReader(stream))
            self.assertNotIn(b"\r", (root / "data/events.csv").read_bytes())
            self.assertEqual(len(events), 16)
            for event in events:
                self.assertEqual(event["status"], "legacy_topic_index")
                self.assertTrue((root / "data" / event["url"]).is_file())

    def test_unknown_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "unrelated"
            target.mkdir()
            keep = target / "keep.txt"
            keep.write_text("User content")
            result = subprocess.run([sys.executable, str(ROOT / "lab/build_site.py"), "--output", str(target)],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("not a known DLB build", result.stderr)
            self.assertEqual(keep.read_text(), "User content")

if __name__ == "__main__":
    unittest.main()
