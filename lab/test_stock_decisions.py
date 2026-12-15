"""Safeguards for attribution, cross-year links and the actual letter locators."""
import copy
import json
import unittest

import pymupdf

from case_data import READY, ROOT, load_content
from discovery_data import load_discovery
import stock_decisions as stocks


class StockDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inventory = ROOT / 'raw_data/processed/letter_inventory.json'
        cls.inventory = {r['document_id']: r for r in json.loads(inventory.read_text())}
        ready = [c for c in load_content()[0] if c['status'] in READY]
        cls.cases = {c['case_id'] for c in ready}
        discovery = load_discovery(cls.cases)
        cls.topics = {t['id'] for t in discovery['topics']}
        cls.data = stocks.read(cls.inventory, ready, discovery)
        cls.trades = {t['id']: t for t in cls.data['trades']}

    def test_every_pdf_phrase_occurs_on_its_cited_page(self):
        for letter in self.data['letters']:
            path = ROOT / self.inventory[letter]['local_path']
            with pymupdf.open(path) as pdf:
                for trade in self.trades.values():
                    for year, page, term in trade['refs']:
                        if str(year) != letter or page is None:
                            continue
                        with self.subTest(trade=trade['id'], letter=letter, page=page):
                            text = ' '.join(pdf[page - 1].get_text().split())
                            self.assertIn(term.casefold(), text.casefold())

    def test_early_missing_passages_use_the_official_site(self):
        ref = self.trades['geico-1952']['refs'][0]
        html = stocks.letter_link(self.data, ref, {})
        self.assertIn('berkshirehathaway.com/letters/1995.html#:~:text=', html)
        self.assertNotIn('.pdf', html)
        self.assertIn('本地副本缺此段', html)

    def test_letter_year_differs_from_action_year(self):
        self.assertIn('trades.html#rjr-exit', stocks.year_links(self.data, 1988))
        self.assertIn('trades.html#rjr-exit', stocks.year_links(self.data, 1989))
        self.assertEqual(list(stocks.years(self.trades['rjr-exit'])), [1989])
        self.assertEqual(list(stocks.years(self.trades['petrochina-buy'])), [2002, 2003])
        self.assertNotIn('wells-2013', stocks.year_links(self.data, 2014))
        self.assertNotIn('2011 年信、2011 年信', stocks.year_links(self.data, 2011))

    def test_same_sale_can_have_multiple_references(self):
        sale = self.trades['tesco-2013']
        self.assertEqual({r[0] for r in sale['refs']}, {2013, 2014})
        self.assertEqual(sale['action'], '减持')
        self.assertEqual(self.trades['tesco-2014']['action'], '退出')

    def test_account_and_personal_attribution(self):
        for key in ('geico-1952', 'conoco-buy', 'tesco-2013'):
            self.assertIn(self.trades[key]['actor'], stocks.PERSONAL)
        for key in ('geico-1976', 'apple-buy', 'tesco-2012'):
            self.assertNotIn(self.trades[key]['actor'], stocks.PERSONAL)

    def test_invalid_trade_links_and_chronology_are_rejected(self):
        for change, error in [
            ({'actor': '未知'}, 'invalid attribution'),
            ({'year': 2016}, 'trade later than letter'),
            ({'through': 2010}, 'invalid period'),
            ({'refs': [[2012, 999, 'unknown']]}, 'invalid page'),
            ({'refs': [[2012, None, 'unknown']]}, 'missing locator'),
            ({'related': 'unlisted'}, 'invalid related trade'),
            ({'action': '持股比例上升'}, 'invalid stock action'),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                data = copy.deepcopy(self.data)
                next(t for t in data['trades'] if t['id'] == 'tesco-2012').update(change)
                stocks.validate(data, self.inventory, self.cases, self.topics)

    def test_draft_cannot_become_a_public_practice_link(self):
        data = copy.deepcopy(self.data)
        data['companies']['tesco']['case'] = '2009-bnsf-cash-and-stock'
        with self.assertRaisesRegex(ValueError, 'unreviewed case'):
            stocks.validate(data, self.inventory, self.cases, self.topics)
