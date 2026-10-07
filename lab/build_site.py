#!/usr/bin/env python3
"""Build the static case site in a staging directory, retaining the previous build."""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from case_data import ROOT
from case_site import build_site
from verify_site import verify_site


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "html/invest")
    args = parser.parse_args()
    destination = args.output.resolve()
    default = (ROOT / "html/invest").resolve()
    if destination in {ROOT.resolve(), ROOT.parent.resolve(), Path.home(), Path("/")}:
        raise SystemExit("Refusing to replace a broad directory.")
    if destination.exists() and not destination.is_dir():
        raise SystemExit("Output must be a directory.")
    if destination.exists() and any(destination.iterdir()) and destination != default and not (destination / ".dlb-build.json").is_file():
        raise SystemExit("Non-empty output is not a known DLB build. Use a new directory.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".dlb-stage-", dir=destination.parent) as temporary:
        staging = Path(temporary) / "site"
        result = build_site(staging)
        checks = verify_site(staging)
        (staging / ".dlb-build.json").write_text(json.dumps(result, indent=2) + "\n")
        backup = None
        if destination.exists():
            if destination == default:
                backup_parent = ROOT / ".cache/build-backups"
                backup_parent.mkdir(parents=True, exist_ok=True)
            else:
                backup_parent = destination.parent
            backup = Path(tempfile.mkdtemp(prefix="dlb-previous-", dir=backup_parent)) / "site"
            destination.rename(backup)
        try:
            staging.rename(destination)
        except Exception:
            if backup is not None:
                backup.rename(destination)
            raise
        print(f"Built {result['cases']} reviewed cases / {result['research_topics']} research topics / {result['readings']} reading / {result['html_pages']} HTML pages: {destination}")
        print(f"Verified {checks['links']} local links and {checks['pages']} pages before replacing output.")
        if backup is not None:
            print(f"Previous generated site preserved at: {backup}")


if __name__ == "__main__":
    main()
