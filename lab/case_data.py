"""Read and validate research-backed cases; never manufacture annual decisions."""
from __future__ import annotations

import json
import re
import calendar
import hashlib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READY = {"reviewed", "published"}


def latest_public_date(source: dict) -> date:
    """Compare the latest possible date; never invent day 1 for a monthly issue."""
    value = source["public_at"]
    precision = source.get("public_at_precision", "day")
    if precision == "month":
        require(bool(re.fullmatch(r"\d{4}-\d{2}", value)), "invalid month-precision public date")
        require(bool(source.get("public_at_basis")), "month-precision date needs publication evidence")
        year, month = map(int, value.split("-"))
        return date(year, month, calendar.monthrange(year, month)[1])
    require(precision == "day", "unsupported public date precision")
    return date.fromisoformat(value)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def unique_map(items: list[dict], field: str) -> dict:
    result = {}
    for item in items:
        key = item.get(field)
        require(isinstance(key, str) and bool(key), f"missing {field}")
        require(key not in result, f"duplicate {field}: {key}")
        result[key] = item
    return result


def review_fingerprint(case: dict, sources: dict, article: str, root: Path = ROOT) -> str:
    """Bind a review to rendered content and its sources, not merely to a date."""
    source_ids = sorted({item["source_id"] for item in case["evidence"]})
    used_sources = {source_id: sources[source_id] for source_id in source_ids}
    local_digests = {}
    for source_id, source in used_sources.items():
        if source.get("local_path"):
            path = (root / source["local_path"]).resolve()
            require(path.is_relative_to(root.resolve()) and path.is_file(), f"missing/unsafe local source: {source_id}")
            local_digests[source_id] = hashlib.sha256(path.read_bytes()).hexdigest()
    payload = {
        "case": {key: value for key, value in case.items() if key not in {"review", "status", "article"}},
        "article": article,
        "sources": used_sources,
        "local_source_sha256": local_digests,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_case(case: dict, sources: dict, article: str, root: Path = ROOT) -> None:
    label = case.get("case_id", "unknown case")
    require(bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", label)), f"invalid case_id: {label}")
    require(case.get("schema_version") == 1, f"{label}: unsupported schema")
    require(case.get("status") in {"draft", "researching", *READY}, f"{label}: invalid status")
    cutoff = date.fromisoformat(case["decision_cutoff"])
    evidence = unique_map(case["evidence"], "evidence_id")
    unique_map(case["information"], "id")
    unique_map(case["options"], "id")
    unique_map(case["claims"], "claim_id")
    for item in evidence.values():
        require(item["source_id"] in sources, f"{label}: missing source {item['source_id']}")
        require(item.get("locator") and item.get("statement") and item.get("boundary"), f"{label}: incomplete evidence {item['evidence_id']}")
        require(item["availability"] in {"public", "reconstructed", "retrospective"}, f"{label}: invalid availability")
        if item["availability"] == "public":
            source = sources[item["source_id"]]
            require(source.get("public_at_status") in {"dated_release", "dated_article", "verified"}, f"{label}: public date unverified")
            require(bool(source.get("public_at")), f"{label}: unknown public date for public evidence")
            require(latest_public_date(source) <= cutoff, f"{label}: future source in public evidence {item['evidence_id']}")
            if len(item.get("event_date", "")) == 10:
                require(date.fromisoformat(item["event_date"]) <= cutoff, f"{label}: future event in public evidence")

    groups = [*case["information"], *case["claims"], case["actual_action"], *case["outcomes"], *case["lessons"]]
    for item in groups:
        require(bool(item.get("evidence_ids")), f"{label}: item has no evidence")
        for evidence_id in item["evidence_ids"]:
            require(evidence_id in evidence, f"{label}: missing evidence {evidence_id}")
    for card in case["information"]:
        require(card["kind"] in {"public", "reconstruction"}, f"{label}: invalid information type")
        for evidence_id in card["evidence_ids"]:
            expected = "public" if card["kind"] == "public" else "reconstructed"
            require(evidence[evidence_id]["availability"] == expected, f"{label}: information boundary mismatch {evidence_id}")
    for evidence_id in re.findall(r"\]\(#evidence-([A-Za-z0-9_-]+)\)", article):
        require(evidence_id in evidence, f"{label}: article references missing evidence {evidence_id}")
    if any(card["kind"] == "reconstruction" for card in case["information"]):
        require(bool(case.get("reconstruction_notice")), f"{label}: missing reconstruction notice")
    if case["status"] in READY:
        for field in ("title", "summary", "role", "scene", "constraints", "question", "transfer", "limitations", "review"):
            require(bool(case.get(field)), f"{label}: ready case missing {field}")
        require(2 <= len(case["options"]) <= 4, f"{label}: expected 2–4 choices")
        require(len(article.strip()) >= 300, f"{label}: missing substantive article")
        require(bool(case["review"].get("date")) and bool(case["review"].get("reviewer")), f"{label}: missing review record")
        for option in case["options"]:
            require(all(option.get(f) for f in ("label", "reason", "cost", "reflection")), f"{label}: incomplete option")
        require(bool(case["outcomes"]), f"{label}: ready case missing outcomes")
        for outcome in case["outcomes"]:
            require(all(isinstance(outcome.get(f), str) and outcome[f].strip()
                        for f in ("date", "title", "text")), f"{label}: incomplete outcome")
        for lesson in case["lessons"]:
            require(all(lesson.get(f) for f in ("method", "conditions", "misuse", "invalidation")), f"{label}: incomplete lesson")
        require(case["review"].get("content_sha256") == review_fingerprint(case, sources, article, root),
                f"{label}: content changed or review receipt missing; recheck evidence and record a fresh review")


def load_content(root: Path = ROOT) -> tuple[list[dict], dict]:
    sources = unique_map(json.loads((root / "content/sources.json").read_text()), "source_id")
    for source in sources.values():
        require(source["url"].startswith("https://"), f"unsafe source URL: {source['source_id']}")
        if source.get("local_path"):
            path = (root / source["local_path"]).resolve()
            require(path.is_relative_to(root.resolve()) and path.is_file(), f"missing/unsafe local source: {source['source_id']}")
    cases = []
    for path in sorted((root / "content/cases").glob("*/case.json")):
        case = json.loads(path.read_text())
        require(case["case_id"] == path.parent.name, f"case directory does not match: {path}")
        article = (path.parent / "article.md").read_text()
        validate_case(case, sources, article, root)
        case["article"] = article
        cases.append(case)
    unique_map(cases, "case_id")
    return cases, sources


if __name__ == "__main__":
    cases, sources = load_content()
    print(f"Validated {len(cases)} cases, {len(sources)} sources; {sum(c['status'] in READY for c in cases)} reviewed/published")
