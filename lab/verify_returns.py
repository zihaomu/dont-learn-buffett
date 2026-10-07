#!/usr/bin/env python3
"""Check the displayed partnership and Berkshire return rows against local PDFs."""
import csv
import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def main():
    early = json.loads((ROOT / "content/partnership-returns.json").read_text())
    early_path = (ROOT / early["source"]["local_path"]).resolve()
    assert early_path.is_relative_to(ROOT), "Unsafe early source path"
    assert hashlib.sha256(early_path.read_bytes()).hexdigest() == early["source"]["sha256"], "Early source version changed"
    early_page = PdfReader(early_path).pages[0].extract_text()
    annual_table = early_page.split("On a cumulative or compounded basis")[0]
    assert "January 18, 1965" in annual_table, "Unexpected source document date"
    original_early = {int(y): (float(dow), float(partnership), float(limited))
                      for y, dow, partnership, limited in re.findall(
                          r"(?m)^\s*(19\d{2})\s+(-?\d+\.\d+)%\s+(\d+\.\d+)%\s+(\d+\.\d+)%", annual_table)}
    assert set(original_early) == set(range(1957, 1965)), "Primary letter did not yield exactly eight annual rows"
    assert [r["year"] for r in early["rows"]] == list(range(1957, 1965)), "Missing/duplicate/reordered early rows"
    for row in early["rows"]:
        actual = (row["dow_with_dividends_pct"], row["partnership_before_allocation_pct"], row["limited_partner_result_pct"])
        assert actual == original_early[row["year"]], f"Early table mismatch: {row['year']}"
    reader = PdfReader(ROOT / "raw_data/primary/berkshire_2024_annual_report.pdf")
    original = {}
    for index in (17, 18):
        for line in reader.pages[index].extract_text().splitlines():
            match = re.match(r"^(19\d{2}|20\d{2})\s+\.+\s+([\d.()%]+)\s+([\d.()%]+)", line.strip())
            if match:
                def number(s):
                    return float(s.strip("()%")) * (-1 if "(" in s else 1)
                original[int(match[1])] = (number(match[2]), number(match[3]))
    assert set(original) == set(range(1965, 2025)), "Primary report did not yield exactly 60 annual rows"
    with (ROOT / "raw_data/processed/returns.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert [int(r["year"]) for r in rows] == list(range(1957, 2025)), "Missing/duplicate/reordered return rows"
    for row in rows:
        year = int(row["year"])
        if year >= 1965:
            actual = (float(row["buffett_return_pct"]), float(row["sp500_total_return_from_berkshire_pct"]))
            assert actual == original[year], f"{year}: processed {actual}, primary {original[year]}"
        else:
            assert float(row["buffett_return_pct"]) == original_early[year][1], f"Legacy partnership row mismatch: {year}"
    print("Verified eight partnership/limited-partner/Dow-with-dividends rows against 1964.pdf page 1, and all 60 Berkshire/S&P total-return rows against 2024 annual report pages 18–19.")


if __name__ == "__main__":
    main()
