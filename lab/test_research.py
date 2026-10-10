"""Research coverage, lineage and year/case counting are separate invariants."""
import copy
import json
import unittest

from case_data import ROOT, READY, load_content
from discovery_data import load_discovery
from research_data import validate_research, load_research, render_map


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.cases, _ = load_content()
        self.discovery = load_discovery({c['case_id'] for c in self.cases if c['status'] in READY})
        self.ledger = json.loads((ROOT / 'content/research/year-ledger.json').read_text())
        self.leads = json.loads((ROOT / 'content/research/decision-leads.json').read_text())

    def check(self):
        return validate_research(self.ledger, self.leads, self.cases, self.discovery)

    def test_current_inventory_and_generated_map(self):
        data = load_research(self.cases, self.discovery)
        self.assertEqual(len(data['years']), 68)
        self.assertEqual(data['counts']['topics'], len(self.discovery['topics']))
        self.assertEqual((ROOT / 'doc/year-decision-map.md').read_text(), render_map(data))

    def test_bnsf_feasibility_does_not_promote_case_or_complete_year(self):
        identifier = '2009-bnsf-cash-and-stock'
        topic = next(t for t in self.discovery['topics'] if t['id'] == identifier)
        self.assertEqual(topic['status'], 'source_located')
        self.assertEqual(topic['years'], [2009, 2010])
        self.assertNotIn(identifier, {c['case_id'] for c in self.cases if c['status'] in READY})
        self.assertIn('尚非完整案例', topic['record'])
        self.assertIn('独立审阅与试读', topic['gaps'])
        data = load_research(self.cases, self.discovery)
        for year in (2009, 2010):
            row = next(y for y in data['years'] if y['year'] == year)
            self.assertEqual(row['scan_status'], 'partial')
            self.assertEqual(row['cutoff_case_ids'], [])
            self.assertIn(identifier, row['topic_ids'])
            self.assertTrue(row['gaps'])
        lead = next(e for e in self.leads['entries'] if e['id'] == identifier)
        self.assertEqual(lead['chain_id'], identifier)
        self.assertIn('不另计案例', lead['split_reason'])
        self.assertTrue((ROOT / 'doc/research-2009-bnsf.md').is_file())

    def test_bnsf_private_reconstruction_and_public_dates_stay_separate(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '2009-bnsf-cash-and-stock')
        self.assertIn('2009-11-02 董事会批准前', topic['record'])
        self.assertIn('事后公开原件重建', topic['record'])
        self.assertIn('四套内部预测未提供给 Berkshire', topic['gaps'])
        self.assertIn('11-06 才发布', topic['gaps'])
        sources = {s.get('url', s.get('local_path')): s for s in topic['sources']}
        agreement = sources['https://www.sec.gov/Archives/edgar/data/934612/000095015709000805/ex2-1.htm']
        self.assertIn('11-03 才公开', agreement['locator'])
        index = sources['https://www.sec.gov/Archives/edgar/data/934612/000095012309052564/0000950123-09-052564-index.htm']
        self.assertIn('2009-10-23', index['locator'])
        self.assertIn('2010-02-26', sources['raw_data/primary/warren_buffett_letters/2009.pdf']['locator'])

    def test_bnsf_payment_denominators_and_beliefs_are_not_facts(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '2009-bnsf-cash-and-stock')
        self.assertNotIn('低估', topic['title'])
        for boundary in ('不是单次现金付款', '分母不同', '股票低估只是作者判断', '不是每位卖方的固定比例'):
            self.assertIn(boundary, topic['learn'])
        for boundary in ('签署后不能无条件退出', '不把全现金假设当现成选项'):
            self.assertIn(boundary, topic['gaps'])
        closing = next(s for s in topic['sources'] if s.get('url', '').endswith('/feb1210.pdf'))
        self.assertIn('158.7 亿美元', closing['locator'])
        self.assertIn('不是整笔交易股票比例', closing['locator'])

    def test_bnsf_has_independent_context_without_replacing_target_data(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '2009-bnsf-cash-and-stock')
        peer = next(s for s in topic['sources'] if '/100885/' in s.get('url', ''))
        macro = next(s for s in topic['sources'] if 'bea.gov' in s.get('url', ''))
        self.assertIn('2009-10-22', peer['locator'])
        self.assertIn('不能代替 BNSF', peer['locator'])
        for boundary in ('2009-10-29', '环比折年率', '后来修订数'):
            self.assertIn(boundary, macro['locator'])

    def test_dexter_excerpt_does_not_complete_year_or_publish_recollection(self):
        reading = next(r for r in self.ledger['readings'] if r['id'] == 'dexter-1993-excerpt')
        self.assertEqual(reading['document_date'], '1994-03-01')
        self.assertIn('https://www.berkshirehathaway.com/letters/1993.html', reading['date_locator'])
        self.assertEqual(reading['pages'], [2, 5])
        self.assertIsNone(reading['public_at'])
        self.assertEqual(reading['public_at_status'], 'unknown')
        self.assertIn('截断', reading['limitations'])
        data = load_research(self.cases, self.discovery)
        year = next(y for y in data['years'] if y['year'] == 1993)
        self.assertEqual(year['scan_status'], 'partial')
        self.assertEqual(year['cutoff_case_ids'], [])
        self.assertIn('1993-dexter-stock-payment', year['topic_ids'])
        self.assertTrue(year['gaps'])
        inventory = json.loads((ROOT / 'raw_data/processed/letter_inventory.json').read_text())
        source = next(r for r in inventory if r['document_id'] == '1993')
        self.assertEqual(source['completeness_status'], 'truncated')
        self.assertEqual(source['review_status'], 'incomplete_copy')
        self.assertIsNone(source['public_at'])

    def test_missing_or_duplicate_year_is_rejected(self):
        self.ledger['years'][1] = copy.deepcopy(self.ledger['years'][0])
        with self.assertRaisesRegex(ValueError, '68 years'):
            self.check()

    def test_july_1968_letter_is_not_a_1967_document_or_two_sources(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        main = readings['bpl-july-1968']
        duplicate = readings['bpl-july-1968-duplicate']
        self.assertEqual(main['pages'], [6, 8])
        self.assertEqual(main['document_date'], '1968-07-11')
        self.assertTrue(main['local_path'].endswith('/1967.pdf'))
        self.assertEqual(duplicate['duplicate_of'], main['id'])
        self.assertEqual(duplicate['pages'], [1, 3])
        for reading in (main, duplicate):
            self.assertIsNone(reading['public_at'])
            self.assertEqual(reading['public_at_status'], 'unknown')
        from pypdf import PdfReader
        a = PdfReader(ROOT / main['local_path'])
        b = PdfReader(ROOT / duplicate['local_path'])
        self.assertEqual([p.extract_text() for p in a.pages[5:8]],
                         [p.extract_text() for p in b.pages])
        self.assertIn('首份年报', main['limitations'])
        year = next(y for y in self.ledger['years'] if y['year'] == 1968)
        self.assertIn(duplicate['id'], year['reading_ids'])
        self.assertEqual(year['scan_status'], 'partial')
        self.assertTrue(year['gaps'])

    def test_1967_actions_are_not_counted_in_the_later_report_year(self):
        data = load_research(self.cases, self.discovery)
        years = {y['year']: y for y in data['years']}
        entries = {e['id']: e for e in self.leads['entries']}
        for identifier in ('1967-national-indemnity-purchase', '1967-drc-debenture-refinancing'):
            self.assertIn(identifier, years[1967]['topic_ids'])
            self.assertNotIn(identifier, years[1968]['topic_ids'])
            self.assertEqual(entries[identifier]['kind'], 'topic')
            self.assertTrue(entries[identifier]['split_reason'])
        self.assertEqual(years[1967]['cutoff_case_ids'], [])
        self.assertEqual(years[1967]['scan_status'], 'partial')

    def test_ready_label_cannot_be_overridden_in_ledger(self):
        self.leads['entries'][0]['status'] = 'reviewed'
        with self.assertRaisesRegex(ValueError, 'local override'):
            self.check()

    def test_salomon_is_one_case_not_three_annual_exercises(self):
        data = load_research(self.cases, self.discovery)
        years = {r['year']: r for r in data['years']}
        identifier = '1991-salomon-intervention'
        self.assertEqual(years[1991]['cutoff_case_ids'], [identifier])
        for year in (1987, 1992):
            self.assertIn(identifier, years[year]['related_case_ids'])
            self.assertNotIn(identifier, years[year]['cutoff_case_ids'])
        for year in (1987, 1991, 1992):
            self.assertEqual(years[year]['scan_status'], 'partial')
            self.assertTrue(years[year]['gaps'])
        self.assertEqual(sum(e['id'] == identifier for e in data['entries']), 1)
        self.assertFalse(any(t['id'] == identifier for t in self.discovery['topics']))

    def test_salomon_letter_truncation_and_public_date_stay_explicit(self):
        reviews = json.loads((ROOT / 'content/letter-reviews.json').read_text())
        self.assertEqual(reviews['1991']['completeness_status'], 'truncated')
        self.assertIsNone(reviews['1991']['public_at'])
        readings = {r['id']: r for r in self.ledger['readings']}
        for identifier, pages in [('salomon-letter-1991-role', [1, 2]), ('salomon-letter-1991-tail', [14, 15])]:
            self.assertEqual(readings[identifier]['pages'], pages)
            self.assertEqual(readings[identifier]['document_date'], '1992-02-28')
            self.assertIsNone(readings[identifier]['public_at'])
            self.assertEqual(readings[identifier]['public_at_status'], 'unknown')

    def test_b2_readings_keep_identity_and_true_document_dates(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        expected = {'bpl-bonds-1970': '1970-02-25', 'berkshire-annual-1971': '1972-03-13',
                    'berkshire-annual-1972': '1973-03-16', 'berkshire-annual-1973': '1974-03-29'}
        for identifier, document_date in expected.items():
            self.assertEqual(readings[identifier]['document_date'], document_date)
            self.assertIsNone(readings[identifier]['public_at'])
            self.assertEqual(readings[identifier]['public_at_status'], 'unknown')
        self.assertIn('不是 Berkshire 年报', readings['bpl-bonds-1970']['scope'])
        self.assertIn('50%', readings['berkshire-annual-1972']['limitations'])
        self.assertIn('60%', readings['berkshire-annual-1972']['limitations'])
        self.assertIn('漏掉', readings['berkshire-annual-1973']['limitations'])

    def test_b2_action_years_and_chains_do_not_inflate_case_count(self):
        data = load_research(self.cases, self.discovery)
        years = {r['year']: r for r in data['years']}
        debt = '1973-berkshire-long-term-financing'
        self.assertNotIn(debt, years[1972]['topic_ids'])
        self.assertIn(debt, years[1973]['topic_ids'])
        self.assertIn('berkshire-annual-1972', years[1973]['reading_ids'])
        for year in (1970, 1971, 1972, 1973):
            self.assertEqual(years[year]['scan_status'], 'partial')
            self.assertTrue(years[year]['gaps'])
        for year in (1972, 1973):
            self.assertIn('1972-insurance-underwriting-discipline', years[year]['topic_ids'])
        self.assertEqual(sum(e['id'] == '1972-insurance-underwriting-discipline' for e in data['entries']), 1)
        self.assertEqual(years[1971]['cutoff_case_ids'], [])

    def test_b2_review_metadata_preserves_version_problems(self):
        reviews = json.loads((ROOT / 'content/letter-reviews.json').read_text())
        self.assertEqual(reviews['1970']['issuer'], 'Buffett Partnership, Ltd.')
        self.assertEqual(reviews['1972']['completeness_status'], 'version_conflict')
        self.assertEqual(reviews['1973']['completeness_status'], 'incomplete_copy')
        for year in ('1972', '1973'):
            self.assertIn('Berkshire-AR.pdf#page=', reviews[year]['original_url'])
            self.assertIsNone(reviews[year]['public_at'])

    def test_1974_1976_readings_preserve_unknown_date_and_missing_passages(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        expected = {
            'berkshire-annual-1974': ([1, 4], '1975-03-31'),
            'berkshire-annual-1975': ([1, 5], None),
            'berkshire-annual-1976': ([1, 5], '1977-03-21'),
        }
        for identifier, (pages, document_date) in expected.items():
            self.assertEqual(readings[identifier]['pages'], pages)
            self.assertEqual(readings[identifier]['document_date'], document_date)
            self.assertIsNone(readings[identifier]['public_at'])
            self.assertEqual(readings[identifier]['public_at_status'], 'unknown')
        reviews = json.loads((ROOT / 'content/letter-reviews.json').read_text())
        for year in ('1974', '1975'):
            self.assertEqual(reviews[year]['completeness_status'], 'incomplete_copy')
            self.assertIn('漏掉', reviews[year]['completeness_note'])
            self.assertIn('Berkshire-AR.pdf#page=', reviews[year]['original_url'])
        self.assertIsNone(reviews['1975']['document_date'])
        self.assertIn('不能代填', reviews['1975']['date_locator'])
        self.assertIn('重复', reviews['1975']['completeness_note'])

    def test_kw_action_is_not_assigned_to_report_year(self):
        data = load_research(self.cases, self.discovery)
        years = {r['year']: r for r in data['years']}
        identifier = '1976-kw-products-acquisition'
        topic = next(t for t in self.discovery['topics'] if t['id'] == identifier)
        self.assertEqual(topic['years'], [1976])
        self.assertIn('1976-01-06', topic['period'])
        self.assertNotIn(identifier, years[1975]['topic_ids'])
        self.assertIn(identifier, years[1976]['topic_ids'])
        self.assertEqual(topic['sources'][0]['url'],
                         'https://theoraclesclassroom.com/wp-content/uploads/2019/09/1975-Berkshire-AR.pdf#page=8')
        for year in (1974, 1975, 1976):
            self.assertEqual(years[year]['scan_status'], 'partial')
            self.assertTrue(years[year]['gaps'])
            self.assertEqual(years[year]['cutoff_case_ids'], [])

    def test_1974_1976_candidates_are_distinct_without_counting_followups(self):
        topics = {t['id']: t for t in self.discovery['topics']}
        entries = {e['id']: e for e in self.leads['entries']}
        identifiers = ('1974-home-auto-exit-repair', '1975-waumbec-acquisition',
                       '1976-kw-products-acquisition', '1976-kaiser-distribution-investment')
        for identifier in identifiers:
            self.assertEqual(topics[identifier]['status'], 'source_located')
            self.assertEqual(entries[identifier]['kind'], 'topic')
            self.assertTrue(entries[identifier]['split_reason'])
            self.assertNotIn(identifier, {c['case_id'] for c in self.cases})
        self.assertEqual(entries['1974-home-auto-exit-repair']['chain_id'],
                         entries['1971-home-auto-acquisition']['chain_id'])
        self.assertEqual(topics['1974-home-auto-exit-repair']['years'],
                         [1974, 1975, 1976, 1977, 1978, 1979, 1980])
        self.assertEqual(topics['1972-insurance-underwriting-discipline']['years'],
                         [1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980])
        kaiser = topics['1976-kaiser-distribution-investment']
        self.assertEqual(kaiser['years'], [1976])
        self.assertIn('预期', kaiser['record'])
        self.assertIn('未将搜索摘要当原件', kaiser['gaps'])

    def test_waumbec_context_retains_after_acquisition_boundary(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '1975-waumbec-acquisition')
        cbo = next(s for s in topic['sources'] if 'recovery-109' in s.get('url', ''))
        self.assertIn('晚于收购', cbo['locator'])
        self.assertIn('自动提取文字', cbo['locator'])
        industry = next(s for s in topic['sources'] if 'SCB_011975' in s.get('url', ''))
        self.assertIn('不代表单家公司', industry['locator'])

    def test_1977_1980_readings_do_not_claim_publication_or_full_year_completion(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        data = load_research(self.cases, self.discovery)
        years = {r['year']: r for r in data['years']}
        expected = {1977: ([1, 6], '1978-03-14'), 1978: ([1, 8], '1979-03-26'),
                    1979: ([1, 12], '1980-03-03'), 1980: ([1, 11], '1981-02-27')}
        for year, (pages, document_date) in expected.items():
            reading = readings[f'berkshire-annual-{year}']
            self.assertEqual(reading['pages'], pages)
            self.assertEqual(reading['document_date'], document_date)
            self.assertIsNone(reading['public_at'])
            self.assertEqual(reading['public_at_status'], 'unknown')
            self.assertEqual(years[year]['scan_status'], 'partial')
            self.assertTrue(years[year]['gaps'])
            self.assertEqual(years[year]['cutoff_case_ids'], [])
        self.assertEqual(years[1981]['scan_status'], 'not_scanned')

    def test_1980_copy_truncation_keeps_official_tail_and_unknown_public_date(self):
        inventory = json.loads((ROOT / 'raw_data/processed/letter_inventory.json').read_text())
        source = next(r for r in inventory if r['document_id'] == '1980')
        self.assertEqual(source['completeness_status'], 'truncated')
        self.assertEqual(source['review_status'], 'incomplete_copy')
        self.assertEqual(source['document_date'], '1981-02-27')
        self.assertIsNone(source['public_at'])
        self.assertEqual(source['original_url'], 'https://www.berkshirehathaway.com/letters/1980.html')
        for boundary in ('PDF 11', '纺织', '银行处置', '融资', '落款'):
            self.assertIn(boundary, source['completeness_note'])
        reading = next(r for r in self.ledger['readings'] if r['id'] == 'berkshire-annual-1980')
        self.assertIn('https://www.berkshirehathaway.com/letters/1980.html', reading['date_locator'])
        self.assertIn('截断', reading['limitations'])

    def test_seven_new_actions_stay_candidates_and_drc_year_is_not_restatement_year(self):
        topics = {t['id']: t for t in self.discovery['topics']}
        entries = {e['id']: e for e in self.leads['entries']}
        identifiers = ('1977-capital-cities-noncontrol', '1977-cypress-independent-operations',
                       '1978-drc-merger', '1979-surety-reinsurance-entry',
                       '1980-geico-additional-investment', '1980-iowa-underwriting-exit',
                       '1980-rockford-bank-disposition')
        for identifier in identifiers:
            self.assertEqual(topics[identifier]['status'], 'source_located')
            self.assertEqual(entries[identifier]['kind'], 'topic')
            self.assertTrue(entries[identifier]['split_reason'])
            self.assertNotIn(identifier, {c['case_id'] for c in self.cases})
        self.assertEqual(topics['1978-drc-merger']['years'], [1978])
        self.assertIn('1978-12-30', topics['1978-drc-merger']['period'])
        self.assertIn('重述', topics['1978-drc-merger']['record'])
        self.assertEqual(topics['1979-surety-reinsurance-entry']['years'], [1979])

    def test_cypress_volume_and_geico_cost_do_not_become_purchase_price_or_control(self):
        topics = {t['id']: t for t in self.discovery['topics']}
        self.assertIn('不是收购价', topics['1977-cypress-independent-operations']['gaps'])
        geico = topics['1980-geico-additional-investment']
        self.assertEqual(geico['years'], [1980])
        self.assertIn('累计成本', geico['gaps'])
        self.assertIn('不是 1980 单年投入', geico['gaps'])
        self.assertIn('投票权由独立方', geico['record'])
        self.assertIn('GEICO 自身回购', geico['record'])
        entries = {e['id']: e for e in self.leads['entries']}
        for identifier in ('1976-geico-rescue', '1983-geico-proportional-tender', '1995-geico-full-control'):
            self.assertEqual(entries[identifier]['chain_id'], entries[geico['id']]['chain_id'])

    def test_bank_disposition_has_application_not_approval_and_official_missing_tail(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '1980-rockford-bank-disposition')
        self.assertEqual(topic['years'], [1980])
        self.assertIn('不是批准或完成', topic['record'])
        self.assertIn('1969', topic['gaps'])
        self.assertIn('1970', topic['gaps'])
        sources = {s.get('url', ''): s for s in topic['sources']}
        h2 = sources['https://fraser.stlouisfed.org/docs/releases/h2/h2_19801011.pdf#page=14']
        self.assertIn('Applications Received', h2['locator'])
        self.assertIn('不是获批', h2['locator'])
        self.assertIn('缺失', sources['https://www.berkshirehathaway.com/letters/1980.html']['locator'])
        self.assertIn('不是针对 Berkshire', sources['https://www.gao.gov/products/ggd-80-21']['locator'])

    def test_financing_comparison_and_waumbec_followup_do_not_inflate_case_count(self):
        topics = {t['id']: t for t in self.discovery['topics']}
        entries = {e['id']: e for e in self.leads['entries']}
        merged = entries['1980-advance-notes-financing']
        self.assertEqual(merged['kind'], 'merged')
        self.assertEqual(merged['merge_into'], '1973-berkshire-long-term-financing')
        self.assertNotIn(merged['id'], topics)
        self.assertEqual(topics[merged['merge_into']]['years'], [1973, 1980])
        self.assertIn('另一笔', topics[merged['merge_into']]['record'])
        self.assertEqual(topics['1975-waumbec-acquisition']['years'], [1975, 1976, 1979, 1980])
        self.assertIn('不是此时已完成停产', (ROOT / 'doc/research-b2-1977-1980.md').read_text())

    def test_case_reference_requires_ready_case(self):
        next(c for c in self.cases if c['status'] in READY)['status'] = 'researching'
        with self.assertRaisesRegex(ValueError, 'ready case'):
            self.check()

    def test_missing_canonical_topic_is_detected(self):
        self.leads['entries'] = [e for e in self.leads['entries'] if e['id'] != self.discovery['topics'][0]['id']]
        with self.assertRaisesRegex(ValueError, 'topic inventory drift'):
            self.check()

    def test_duplicate_id_is_rejected(self):
        self.leads['entries'].append(copy.deepcopy(self.leads['entries'][0]))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.check()

    def test_canonical_fields_have_one_source_of_truth(self):
        self.leads['entries'][0]['years'] = [1957]
        with self.assertRaisesRegex(ValueError, 'shadowed'):
            self.check()

    def test_document_date_does_not_imply_publication(self):
        reading = next(r for r in self.ledger['readings'] if r['document_date'])
        reading['public_at'] = reading['document_date']
        with self.assertRaisesRegex(ValueError, 'remain null'):
            self.check()

    def test_public_date_needs_evidence(self):
        reading = next(r for r in self.ledger['readings'] if r.get('document_date'))
        reading['public_at_status'] = 'verified'
        reading['public_at'] = reading['document_date']
        with self.assertRaisesRegex(ValueError, 'publication basis'):
            self.check()

    def test_verified_public_date_cannot_be_unknown_or_non_string(self):
        reading = self.ledger['readings'][0]
        reading['public_at_status'] = 'verified'
        reading['public_at_basis'] = 'test basis'
        for invalid in (None, '', 19750331):
            with self.subTest(invalid=invalid):
                reading['public_at'] = invalid
                with self.assertRaisesRegex(ValueError, 'nonempty date string'):
                    self.check()

    def test_source_change_invalidates_read_scope(self):
        self.ledger['readings'][0]['source_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'source changed'):
            self.check()

    def test_page_outside_document_is_rejected(self):
        self.ledger['readings'][0]['pages'][1] = 1000
        with self.assertRaisesRegex(ValueError, 'page range'):
            self.check()

    def test_partly_read_cannot_be_marked_complete(self):
        row = self.ledger['years'][0]
        row['scan_status'] = 'scanned_candidates'
        row['gaps'] = []
        with self.assertRaisesRegex(ValueError, 'scope review'):
            self.check()

    def test_unknown_does_not_mean_zero_candidates(self):
        row = self.ledger['years'][0]
        row.update(scan_status='scanned_no_candidate', gaps=[], completion_review={
            'reviewer':'test', 'date':'2026-10-08', 'scope':'test',
            'document_identity_checked':True, 'cross_year_checked':True, 'context_search_record':'test'})
        with self.assertRaisesRegex(ValueError, 'contradicts'):
            self.check()

    def test_unrelated_year_reference_is_rejected(self):
        self.ledger['years'][0]['inherited_refs'].append('2014-tesco-reassessment')
        with self.assertRaisesRegex(ValueError, 'another year'):
            self.check()

    def test_merged_entry_does_not_count_twice(self):
        baseline = len(self.check())
        self.leads['entries'].append({'id':'duplicate-tesco-reference','kind':'merged',
            'chain_id':'tesco','split_reason':'same decision','merge_into':'2014-tesco-reassessment','reason':'duplicate'})
        self.assertEqual(len(self.check()), baseline)

    def test_merge_cycle_is_rejected(self):
        self.leads['entries'].append({'id':'self-alias','kind':'merged',
            'chain_id':'test','split_reason':'test','merge_into':'self-alias','reason':'test'})
        with self.assertRaisesRegex(ValueError, 'no alias cycles'):
            self.check()

    def test_cutoff_year_is_not_related_year(self):
        rows = {r['year']:r for r in load_research(self.cases, self.discovery)['years']}
        self.assertNotIn('2014-tesco-reassessment', rows[2013]['cutoff_case_ids'])
        self.assertIn('2014-tesco-reassessment', rows[2013]['related_case_ids'])
        self.assertIn('2014-tesco-reassessment', rows[2014]['cutoff_case_ids'])
        self.assertEqual(len(rows[1989]['topic_ids']), 4)

    def test_same_year_pilot_does_not_promote_or_duplicate_topics(self):
        data = load_research(self.cases, self.discovery)
        rows = {r['year']: r for r in data['years']}
        entries = {e['id']: e for e in data['entries']}
        expected = {
            1983: {'1983-nfm-control', '1983-blue-chip-merger', '1983-geico-proportional-tender'},
            1989: {'1989-usair-preferred', '1989-gillette-preferred',
                   '1989-champion-preferred', '1989-berkshire-zero-coupon'},
        }
        for year, identifiers in expected.items():
            self.assertEqual(set(rows[year]['topic_ids']), identifiers)
            self.assertEqual(rows[year]['cutoff_case_ids'], [])
            self.assertEqual(rows[year]['scan_status'], 'partial')
            for identifier in identifiers:
                self.assertEqual(entries[identifier]['kind'], 'topic')
                self.assertEqual(entries[identifier]['status'], 'source_located')
                self.assertIn('doc/research-multi-decision-1983-1989.md', entries[identifier]['split_reason'])
        for identifier in ('1989-gillette-preferred', '1989-champion-preferred'):
            self.assertIn('先作', entries[identifier]['split_reason'])
            self.assertIn('不承诺独立成篇', entries[identifier]['split_reason'])

    def test_usair_early_report_and_later_recollection_stay_distinct(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '1989-usair-preferred')
        self.assertEqual(topic['status'], 'source_located')
        sources = {s['url']: s for s in topic['sources']}
        original = sources['https://www.berkshirehathaway.com/letters/1989.html']
        self.assertIn('1990-03-02', original['locator'])
        self.assertIn('不冒充 1989 事前信息', original['locator'])
        self.assertIn('https://www.berkshirehathaway.com/letters/1994.html', sources)
        self.assertIn('不是保本承诺', topic['gaps'])
        self.assertNotIn('坏生意', topic['theme'])
        self.assertNotIn('成本劣势', topic['title'])

    def test_usair_feasibility_sources_keep_contract_and_time_boundaries(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '1989-usair-preferred')
        sources = {s['url']: s for s in topic['sources']}
        company = sources['https://www.departedflights.com/US88reportp2.html']
        self.assertIn('不是 1989 最新财务', company['locator'])
        self.assertIn('首次公开日未知', company['locator'])
        contract_index = sources['https://theoraclesclassroom.com/wp-content/uploads/2019/09/1989-Berkshire-10K.pdf#page=17']
        self.assertIn('合同目录不是合同正文', contract_index['locator'])
        gao = sources['https://www.gao.gov/products/rced-89-93']
        self.assertIn('1989-06-28', gao['locator'])
        self.assertIn('公众发布 1989-08-01', gao['locator'])
        self.assertIn('暂缓承诺前互动写作', topic['gaps'])
        self.assertEqual(topic['status'], 'source_located')

    def test_usair_followup_is_not_executed_sale_or_final_return(self):
        topic = next(t for t in self.discovery['topics'] if t['id'] == '1989-usair-preferred')
        sources = {s['url']: s for s in topic['sources']}
        later = sources['https://www.berkshirehathaway.com/letters/1996.html']
        self.assertIn('不是成交现金流', later['locator'])
        note = sources['https://www.berkshirehathaway.com/1996ar/consolid.html']
        self.assertIn('差异未解释', note['locator'])
        self.assertIn('公允价值不是最终回收', note['locator'])
        self.assertEqual(topic['years'], [1989, 1994])
        entry = next(e for e in load_research(self.cases, self.discovery)['entries'] if e['id'] == topic['id'])
        self.assertIn('doc/research-1989-usair.md', entry['split_reason'])

    def test_compilation_filename_does_not_determine_decision_year(self):
        rows = {r['year']:r for r in load_research(self.cases, self.discovery)['years']}
        self.assertNotIn('1961-partnership-merger-terms', rows[1960]['topic_ids'])
        self.assertIn('1961-partnership-merger-terms', rows[1961]['topic_ids'])
        duplicate = next(r for r in self.ledger['readings'] if r.get('duplicate_of'))
        self.assertEqual(duplicate['document_date'], '1961-07-22')

    def test_winddown_is_one_cutoff_not_four_cases(self):
        data = load_research(self.cases, self.discovery)
        rows = {r['year']: r for r in data['years']}
        identifier = '1969-partnership-wind-down'
        self.assertIn(identifier, rows[1969]['cutoff_case_ids'])
        for year in (1967, 1968, 1970):
            self.assertNotIn(identifier, rows[year]['cutoff_case_ids'])
            self.assertIn(identifier, rows[year]['related_case_ids'])
        self.assertEqual(sum(e['id'] == identifier for e in data['entries']), 1)
        self.assertNotIn(identifier, {t['id'] for t in self.discovery['topics']})

    def test_winddown_compilation_dates_and_duplicate_are_explicit(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        self.assertEqual(readings['bpl-goals-1967']['document_date'], '1967-10-09')
        self.assertTrue(readings['bpl-goals-1967']['local_path'].endswith('/1966.pdf'))
        self.assertEqual(readings['bpl-may-1969-duplicate']['duplicate_of'], 'bpl-may-1969')
        for identifier in ('bpl-may-1969', 'bpl-october-1969', 'bpl-december5-1969', 'bpl-december26-1969'):
            self.assertIsNone(readings[identifier]['public_at'])
            self.assertEqual(readings[identifier]['public_at_status'], 'unknown')

    def test_early_compilations_keep_each_letter_date_and_duplicates(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        expected = {'bpl-annual-1962': '1962-01-24', 'bpl-july-1962': '1962-07-06',
                    'bpl-november-1962': '1962-11-01', 'bpl-annual-1963': '1963-01-18',
                    'bpl-july-1963': '1963-07-10', 'bpl-november-1963': '1963-11-06',
                    'bpl-annual-1964': '1964-01-18', 'bpl-july-1964': '1964-07-08'}
        for identifier, document_date in expected.items():
            self.assertEqual(readings[identifier]['document_date'], document_date)
            self.assertIsNone(readings[identifier]['public_at'])
        for year in (1962, 1963, 1964):
            identifier = f'bpl-july-{year}'
            duplicate = readings[f'{identifier}-duplicate']
            self.assertEqual(duplicate['duplicate_of'], identifier)
            self.assertEqual(duplicate['document_date'], readings[identifier]['document_date'])
        self.assertEqual(readings['bpl-november-1962']['pages'], [14, 15])
        self.assertEqual(readings['bpl-annual-1964']['pages'], [1, 12])

    def test_dempster_nodes_are_candidates_not_ready_cases(self):
        data = load_research(self.cases, self.discovery)
        chain = [e for e in data['entries'] if e['chain_id'] == 'dempster']
        self.assertEqual({e['id'] for e in chain}, {'1961-dempster-control',
                         '1962-dempster-management-change', '1963-dempster-operating-sale'})
        self.assertTrue(all(e['kind'] == 'topic' and e['status'] == 'source_located' for e in chain))
        for row in data['years']:
            self.assertFalse(set(row['cutoff_case_ids']) & {e['id'] for e in chain})

    def test_tnp_action_year_is_not_later_letter_year(self):
        rows = {r['year']: r for r in load_research(self.cases, self.discovery)['years']}
        self.assertIn('1962-texas-national-workout', rows[1962]['topic_ids'])
        self.assertIn('1962-texas-national-workout', rows[1963]['topic_ids'])
        self.assertNotIn('1962-texas-national-workout', rows[1964]['topic_ids'])
        self.assertIn('1962-partnership-workout-borrowing', rows[1962]['unresolved_ids'])
        self.assertNotIn('1962-partnership-workout-borrowing', rows[1962]['topic_ids'])

    def test_middle_compilations_keep_dates_and_duplicate_lineage(self):
        readings = {r['id']: r for r in self.ledger['readings']}
        expected = {
            'bpl-annual-1965': ('1964.pdf', [1, 12], '1965-01-18'),
            'bpl-july-1965': ('1964.pdf', [13, 16], '1965-07-09'),
            'bpl-november-1965': ('1964.pdf', [17, 18], '1965-11-01'),
            'bpl-annual-1966': ('1965.pdf', [1, 10], '1966-01-20'),
            'bpl-july-1966': ('1965.pdf', [11, 15], '1966-07-12'),
            'bpl-annual-1967': ('1966.pdf', [1, 8], '1967-01-25'),
            'bpl-july-1967': ('1966.pdf', [9, 11], '1967-07-12'),
        }
        for identifier, (filename, pages, document_date) in expected.items():
            record = readings[identifier]
            self.assertTrue(record['local_path'].endswith('/' + filename))
            self.assertEqual(record['pages'], pages)
            self.assertEqual(record['document_date'], document_date)
            self.assertIsNone(record['public_at'])
        for year in (1965, 1966, 1967):
            identifier = f'bpl-july-{year}'
            duplicate = readings[f'{identifier}-duplicate']
            self.assertEqual(duplicate['duplicate_of'], identifier)
            self.assertEqual(duplicate['document_date'], readings[identifier]['document_date'])

    def test_policy_action_years_are_not_compilation_filenames(self):
        data = load_research(self.cases, self.discovery)
        rows = {r['year']: r for r in data['years']}
        for identifier in ('1966-partnership-new-partner-limit', '1966-hochschild-kohn-purchase'):
            self.assertIn(identifier, rows[1966]['topic_ids'])
            self.assertNotIn(identifier, rows[1965]['topic_ids'])
            self.assertNotIn(identifier, rows[1967]['topic_ids'])
        self.assertIn('1965-concentration-ground-rule', rows[1965]['topic_ids'])
        self.assertNotIn('1965-concentration-ground-rule', rows[1964]['topic_ids'])
        self.assertEqual(rows[1965]['cutoff_case_ids'], [])
        self.assertEqual(rows[1966]['cutoff_case_ids'], [])

    def test_control_candidate_does_not_duplicate_textile_case(self):
        data = load_research(self.cases, self.discovery)
        chain = {e['id']: e for e in data['entries'] if e['chain_id'] == 'berkshire-textile'}
        self.assertEqual(set(chain), {'1965-berkshire-control', '1975-waumbec-acquisition', '1985-textile-exit'})
        self.assertEqual(chain['1965-berkshire-control']['status'], 'source_located')
        self.assertEqual(chain['1975-waumbec-acquisition']['status'], 'source_located')
        self.assertEqual(chain['1985-textile-exit']['status'], 'case_available')
        for identifier in ('1965-1966-unnamed-tender-exit', '1965-unnamed-relative-value-loss',
                           '1966-unnamed-accumulation-interrupted'):
            entry = next(e for e in data['entries'] if e['id'] == identifier)
            self.assertEqual(entry['kind'], 'unresolved')
            self.assertNotIn(identifier, {t['id'] for t in self.discovery['topics']})


if __name__ == '__main__':
    unittest.main()
