#!/usr/bin/env python3
"""Print a review fingerprint after editorial review; never approve or write content."""
from __future__ import annotations

import argparse
import json
import re

from case_data import ROOT, review_fingerprint, unique_map, validate_case


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id", help="Case whose facts, chronology, options and article have been rechecked")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.case_id):
        parser.error("invalid case ID")
    folder = ROOT / "content/cases" / args.case_id
    case = json.loads((folder / "case.json").read_text())
    article = (folder / "article.md").read_text()
    sources = unique_map(json.loads((ROOT / "content/sources.json").read_text()), "source_id")
    digest = review_fingerprint(case, sources, article)
    # Validate a prospective reviewed copy; generating the digest is not a review.
    prospective = {**case, "status": "reviewed", "review": {**case.get("review", {}), "content_sha256": digest}}
    validate_case(prospective, sources, article)
    print(f"{args.case_id}: {digest}")
    print("No files changed. Only after substantive review, record this in review.content_sha256 and update the review scope/date/status.")


if __name__ == "__main__":
    main()
