"""A usable draft must remain separate from reviewed content and future knowledge."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from case_data import ROOT, READY, load_content, validate_case
from case_site import build_site, case_page
from verify_site import verify_site

IDENTIFIER = '2009-bnsf-cash-and-stock'


class BnsfDraftTests(unittest.TestCase):
    def setUp(self):
        self.cases, self.sources = load_content()
        self.case = copy.deepcopy(next(c for c in self.cases if c['case_id'] == IDENTIFIER))

    def test_draft_is_not_signed_or_reviewed(self):
        self.assertEqual(self.case['status'], 'draft')
        self.assertIsNone(self.case['review']['date'])
        self.assertFalse(self.case['review']['independent_human_review'])
        self.assertFalse(self.case['review']['reader_trial_completed'])
        self.assertNotIn('content_sha256', self.case['review'])
        self.case['status'] = 'reviewed'
        with self.assertRaisesRegex(ValueError, 'missing review record'):
            validate_case(self.case, self.sources, self.case['article'])

    def test_public_and_reconstructed_layers(self):
        self.assertEqual(len(self.case['information']), 8)
        self.assertEqual(sum(i['kind'] == 'public' for i in self.case['information']), 6)
        expected = {f'E{i:02d}' for i in range(8, 18)} | {'E01'}
        self.assertEqual({e['evidence_id'] for e in self.case['evidence'] if e['availability'] == 'public'}, expected)
        forbidden = {'E03'} | {f'E{i:02d}' for i in range(18, 25)}
        for info in self.case['information']:
            self.assertFalse(set(info['evidence_ids']) & forbidden)
        self.assertIn('不按日终处理', self.case['cutoff_label'])
        self.assertIn('事后公开原件重建', self.case['reconstruction_notice'])

    def test_later_and_unknown_sources_cannot_become_public(self):
        for identifier in ('E03', 'E04', 'E18', 'E20', 'E21', 'E22', 'E23', 'E24'):
            with self.subTest(identifier=identifier):
                changed = copy.deepcopy(self.case)
                next(e for e in changed['evidence'] if e['evidence_id'] == identifier)['availability'] = 'public'
                with self.assertRaisesRegex(ValueError, 'future source|unverified'):
                    validate_case(changed, self.sources, changed['article'])

    def test_choices_have_costs_and_transfer_changes_one_constraint(self):
        self.assertEqual(len(self.case['options']), 3)
        for choice in self.case['options']:
            for field in ('label', 'reason', 'cost', 'reflection'):
                self.assertTrue(choice[field])
            self.assertNotIn('correct', choice)
            self.assertNotIn('score', choice)
        self.assertIn('不能发行自身股票', self.case['transfer']['prompt'])
        self.assertIn('卖方不必接受', self.case['options'][1]['cost'])

    def test_preserved_source_bytes_and_denominators(self):
        manifest = json.loads((ROOT / 'raw_data/primary/bnsf-context/manifest.json').read_text())
        for entry in manifest['files']:
            self.assertEqual(hashlib.sha256((ROOT / entry['path']).read_bytes()).hexdigest(), entry['sha256'])
        evidence = {e['evidence_id']: e for e in self.case['evidence']}
        self.assertIn('分母不同', evidence['E23']['boundary'])
        self.assertIn('不是独立证明低估', evidence['E24']['boundary'])
        self.assertEqual(evidence['E22']['value'], 15870000000)
        self.assertEqual(evidence['E21']['value'], 44000000000)

    def test_draft_pages_render_without_fake_review_receipt(self):
        for standalone in (False, True):
            page = case_page(self.case, self.sources, standalone)
            self.assertIn('data-draft-notice', page)
            self.assertIn('尚无内容审核回执', page)
            self.assertNotIn('内容核对：', page)
        self.assertGreater(len(self.case['article']), 3000)

    def test_v2_financing_locator_and_payment_modality(self):
        evidence = {e['evidence_id']: e for e in self.case['evidence']}
        self.assertTrue(evidence['E20']['locator'].startswith('PDF 87／印刷 78'))
        self.assertIn('将支付', evidence['E22']['statement'])
        self.assertIn('当日到账', evidence['E22']['boundary'])
        outcome = next(o for o in self.case['outcomes'] if o['date'] == '2010-02-12')
        self.assertIn('将支付', outcome['text'])
        self.assertIn('不证明全部款项当日到账', outcome['text'])

    def test_v2_payment_denominators_and_reference_prices(self):
        evidence = {e['evidence_id']: e for e in self.case['evidence']}
        self.assertIn('即使在区间内也不保证', evidence['E05']['boundary'])
        self.assertIn('交割日前一个交易日', evidence['E06']['boundary'])
        self.assertIn('不含买方旧持股成本和目标债务', evidence['E06']['scope'])
        self.assertIn('每日成交量加权均价', self.case['article'])
        self.assertIn('约 92.25% 对价为股票', self.case['article'])

    def test_v2_financing_claims_keep_subject_and_both_sides(self):
        evidence = {e['evidence_id']: e for e in self.case['evidence']}
        self.assertIn('签署时及生效时', evidence['E07']['statement'])
        card = next(i for i in self.case['information'] if i['id'] == 'I6')
        self.assertIn('管理层认为', card['text'])
        self.assertIn('流动性足以覆盖', card['text'])
        self.assertIn('信贷市场限制', card['text'])
        self.assertIn('也不证明当日资金不足', card['text'])
        self.assertIn('向 BNSF 董事会', evidence['E19']['statement'])

    def test_v2_transfer_and_valuation_limits_are_choice_neutral(self):
        self.assertIn('批准、补证还是不整购', self.case['transfer']['prompt'])
        self.assertNotIn('原来的批准建议', self.case['transfer']['prompt'])
        self.assertIn('不足以独立证明每股 100 美元划算', ' '.join(self.case['constraints']))
        self.assertIn('假设必须写明', self.case['options'][0]['cost'])
        self.assertIn('不是要求未来完全确定', self.case['options'][1]['reason'])
        self.assertIn('不是本题已经算出的结论', self.case['options'][2]['reason'])

    def test_v2_audit_covers_every_card_without_independent_signoff(self):
        audit = (ROOT / 'doc/review-2009-bnsf.md').read_text()
        for e in self.case['evidence']:
            self.assertIn(f'| {e["evidence_id"]} |', audit)
        for n in range(1, 10):
            self.assertIn(f'| R{n:02d} |', audit)
        self.assertIn('作者自审，不是独立审阅', audit)
        self.assertIn('| 审阅者与未参与写作说明 | 未指定 |', audit)

    def test_default_build_excludes_draft_and_its_sources(self):
        used = {e['source_id'] for c in self.cases if c['status'] in READY for e in c['evidence']}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = build_site(root)
            self.assertEqual(result['cases'], 6)
            self.assertFalse((root / f'cases/{IDENTIFIER}.html').exists())
            self.assertFalse((root / 'data/draft-cases.json').exists())
            self.assertFalse((root / 'data/primary/s4a-20091223.pdf').exists())
            self.assertEqual(set(json.loads((root / 'data/sources.json').read_text())), used)
            self.assertNotIn(IDENTIFIER, {c['case_id'] for c in json.loads((root / 'data/cases.json').read_text())})
            verify_site(root)

    def test_explicit_preview_does_not_inflate_reviewed_counts(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = build_site(root, draft_case_id=IDENTIFIER)
            self.assertEqual(result['cases'], 6)
            drafts = json.loads((root / 'data/draft-cases.json').read_text())
            self.assertEqual([c['case_id'] for c in drafts], [IDENTIFIER])
            self.assertEqual(drafts[0]['status'], 'draft')
            self.assertIn('data-draft-entry', (root / 'index.html').read_text())
            verify_site(root)

    def test_cli_draft_cannot_overwrite_default_site(self):
        result = subprocess.run([sys.executable, str(ROOT / 'lab/build_site.py'), '--draft-case', IDENTIFIER],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('default site is not allowed', result.stderr)


if __name__ == '__main__':
    unittest.main()
