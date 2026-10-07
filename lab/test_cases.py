"""Regression tests for chronology, references, and output verification."""
from __future__ import annotations

import copy
import json
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from datetime import date

from case_data import ROOT, load_content, validate_case, latest_public_date, review_fingerprint
from case_site import performance_page, index_page, build_site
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

    def test_core_content_change_requires_review(self):
        self.case["information"][0]["text"] += " Changed fact."
        with self.assertRaisesRegex(ValueError, "content changed"):
            validate_case(self.case, self.sources, self.case["article"])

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

    def test_duplicate_topics_are_rejected(self):
        self.data["topics"].append(copy.deepcopy(self.data["topics"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate/invalid"):
            validate_discovery(self.data, self.case_ids)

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
    def test_legacy_downloads_have_explicit_migration_destinations(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            result = build_site(root)
            verify_site(root)
            discovery = json.loads((root / "data/discovery.json").read_text())
            cases = json.loads((root / "data/cases.json").read_text())
            self.assertEqual(len(cases), 4)
            self.assertEqual(result["research_topics"], len(discovery["topics"]))
            self.assertEqual(result["readings"], 1)
            research = (root / "research.html").read_text()
            self.assertEqual(research.count("data-topic-id="), 14)
            self.assertEqual(research.count("data-promoted-case="), 1)
            self.assertIn('id="2013-tesco-delayed-exit"', research)
            self.assertNotIn('data-topic-id="2013-tesco-delayed-exit"', research)
            self.assertIn("这不是 18 个完成案例", research)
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
