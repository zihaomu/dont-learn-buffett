#!/usr/bin/env python3
"""Probe source HTTP access without treating access restrictions as missing evidence."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from case_data import ROOT


def probe(entry: tuple[str, str, str]) -> dict:
    source_id, kind, url = entry
    result = {"source_id": source_id, "kind": kind, "url": url}
    try:
        request = Request(url, headers={"User-Agent": "DontLearnBuffett-SourceCheck/1.0", "Range": "bytes=0-4095"})
        with urlopen(request, timeout=12) as response:
            response.read(4096)
            result.update(status="http_accessible", http_status=response.status,
                          final_url=response.url, content_type=response.headers.get("Content-Type"))
    except HTTPError as error:
        status = "http_missing" if error.code in (404, 410) else "access_restricted" if error.code in (401, 403, 429) else "unconfirmed"
        result.update(status=status, http_status=error.code)
    except (URLError, TimeoutError, OSError) as error:
        result.update(status="unconfirmed", error=str(error))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / ".cache/source-link-check.json")
    args = parser.parse_args()
    sources = json.loads((ROOT / "content/sources.json").read_text())
    entries = [(s["source_id"], kind, s[key]) for s in sources
               for kind, key in (("primary", "url"), ("alternative", "alternative_url")) if s.get(key)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        checks = list(pool.map(probe, entries))
    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "method": "GET request, at most 4096 response bytes; 12-second socket timeout; no login or access-control workaround",
        "limits": "HTTP success is not a content/version review; 403/429 can be automation restrictions and do not establish a dead link.",
        "checks": checks,
        "local_copies": [{"source_id": s["source_id"], "path": s["local_path"], "exists": (ROOT / s["local_path"]).is_file()}
                         for s in sources if s.get("local_path")],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for check in checks:
        print(f"{check['source_id']} [{check['kind']}]: {check['status']} ({check.get('http_status', check.get('error'))})")
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
