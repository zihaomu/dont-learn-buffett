"""Validate a research ledger without promoting research into completed cases."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from case_data import ROOT, READY, load_content, require, unique_map
from discovery_data import load_discovery, local_source_path

YEAR_STATUSES = {
    "not_scanned": "未作年度筛查", "partial": "部分核读，年度未扫完",
    "source_gap": "原件缺口待补", "scanned_candidates": "已扫，有候选",
    "scanned_no_candidate": "已扫，暂未找到独立候选",
}


def valid_years(years: list) -> bool:
    return bool(years) and len(years) == len(set(years)) and all(type(y) is int and 1957 <= y <= 2024 for y in years)


def validate_research(ledger: dict, leads: dict, cases: list, discovery: dict, root: Path = ROOT) -> list[dict]:
    require(ledger.get("schema_version") == leads.get("schema_version") == 1, "unsupported research schema")
    for data in (ledger, leads):
        date.fromisoformat(data["updated_at"])
    ready = {c["case_id"]: c for c in cases if c["status"] in READY}
    topics = {t["id"]: t for t in discovery["topics"]}
    entries = unique_map(leads["entries"], "id")
    represented = {"case": set(), "topic": set()}
    resolved = []
    for identifier, entry in entries.items():
        require(bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identifier)), "invalid research id")
        require("status" not in entry, "research status must come from canonical content, not a local override")
        kind = entry.get("kind")
        require(kind in {"case", "topic", "unresolved", "merged", "excluded"}, "invalid research kind")
        require(bool(entry.get("chain_id")) and bool(entry.get("split_reason")), "research needs chain and split rationale")
        if kind in {"case", "topic"}:
            origin = (ready if kind == "case" else topics).get(identifier)
            require(origin is not None, "research reference must resolve to a ready case or located topic")
            require(not ({"title", "years", "sources", "record"} & entry.keys()), "canonical research fields cannot be shadowed")
            represented[kind].add(identifier)
            resolved.append({**entry, "title": origin["title"], "years": origin["years"],
                             "status": "case_available" if kind == "case" else "source_located",
                             "gaps": "；".join(origin["limitations"]) if kind == "case" else origin["gaps"],
                             "cutoff_year": int(origin["decision_cutoff"][:4]) if kind == "case" else None})
        elif kind == "merged":
            target = entries.get(entry.get("merge_into"))
            require(target is not None and target["kind"] in {"case", "topic", "unresolved"}, "merge target must be active; no alias cycles")
            require(bool(entry.get("reason")), "merge needs reason")
        else:
            require(identifier not in ready and identifier not in topics, "unresolved/excluded lead duplicates canonical content")
            require(valid_years(entry.get("years", [])), "invalid unresolved years")
            for field in ("title", "record", "gaps", "actor", "decision_period", "date_precision", "reason"):
                require(isinstance(entry.get(field), str) and bool(entry[field].strip()), f"lead missing {field}")
            require(entry["date_precision"] in {"year", "range", "unknown"}, "unresolved lead must not invent a precise date")
            require(bool(entry.get("sources")), "lead requires source path")
            for source in entry["sources"]:
                require(bool(source.get("locator")), "lead source needs locator")
                require(bool(source.get("local_path")) != bool(source.get("url")), "lead source needs one path or URL")
                if source.get("local_path"):
                    local_source_path(source["local_path"], root)
                else:
                    url = urlsplit(source["url"])
                    require(url.scheme == "https" and bool(url.netloc), "unsafe lead URL")
            if kind == "unresolved":
                resolved.append({**entry, "status": "lead", "cutoff_year": None})
    require(represented["case"] == set(ready), "research case inventory drift")
    require(represented["topic"] == set(topics), "research topic inventory drift")

    inventory = {r["local_path"]: r for r in json.loads((root / "raw_data/processed/letter_inventory.json").read_text())}
    readings = unique_map(ledger["readings"], "id")
    for reading in readings.values():
        path = local_source_path(reading["local_path"], root)
        inv = inventory.get(reading["local_path"])
        require(inv is not None, "reading missing from source inventory")
        start, end = reading["pages"]
        require(type(start) is int and type(end) is int and 1 <= start <= end <= inv["pdf_pages"], "reading page range outside source")
        require(reading["source_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest(), "reading source changed; recheck scope")
        require(bool(reading.get("scope")) and bool(reading.get("limitations")), "reading needs scope and limitations")
        require(reading.get("reviewer") and reading.get("reviewed_at"), "reading needs a review record")
        date.fromisoformat(reading["reviewed_at"])
        if reading.get("document_date"):
            date.fromisoformat(reading["document_date"])
            require(bool(reading.get("date_locator")), "document date needs locator")
        status = reading.get("public_at_status")
        require(status in {"unknown", "verified"}, "invalid reading public date status")
        if status == "unknown":
            require(reading.get("public_at") is None, "unknown public date must remain null")
        else:
            require(isinstance(reading.get("public_at"), str) and bool(reading["public_at"]),
                    "verified public date must be a nonempty date string")
            date.fromisoformat(reading["public_at"])
            require(bool(reading.get("public_at_basis")), "public date needs independent publication basis")
        if reading.get("duplicate_of"):
            target = readings.get(reading["duplicate_of"])
            require(target is not None and not target.get("duplicate_of"), "invalid duplicate reading target")
            require(bool(reading.get("duplicate_basis")), "duplicate needs comparison record")

    years = ledger["years"]
    require([r["year"] for r in years] == list(range(1957, 2025)), "ledger must cover 68 years exactly once in order")
    active = {r["id"] for r in resolved}
    resolved_map = {r['id']: r for r in resolved}
    for row in years:
        status = row.get("scan_status")
        require(status in YEAR_STATUSES, "invalid year scan status")
        require(bool(row.get("next_step")), "year needs a next action")
        for field, available in (("reading_ids", set(readings)), ("inherited_refs", active)):
            values = row.get(field, [])
            require(len(values) == len(set(values)) and set(values) <= available, f"invalid year {field}")
        has_reading = bool(row.get("reading_ids") or row.get("inherited_refs"))
        for identifier in row.get('inherited_refs', []):
            require(row['year'] in resolved_map[identifier]['years'], 'inherited reference belongs to another year')
        require(status != "not_scanned" or not has_reading, "unscanned year cannot claim readings")
        if status == "partial":
            require(has_reading, "partial year needs recorded reading evidence")
        if status == "source_gap":
            require(bool(row.get("gaps")), "source-gap year needs gaps")
        if status.startswith("scanned_"):
            require(has_reading and not row.get("gaps"), "completed scan still has source gaps")
            review = row.get("completion_review", {})
            require(all(review.get(k) for k in ("reviewer", "date", "scope", "context_search_record"))
                    and review.get('document_identity_checked') is True and review.get('cross_year_checked') is True,
                    "completed scan needs explicit scope review")
            date.fromisoformat(review["date"])
            relevant = [e for e in resolved if row["year"] in e["years"] and e["kind"] != "case"]
            require(bool(relevant) == (status == "scanned_candidates"), "scan result contradicts candidate inventory")
    return resolved


def load_research(cases: list, discovery: dict, root: Path = ROOT) -> dict:
    ledger = json.loads((root / "content/research/year-ledger.json").read_text())
    leads = json.loads((root / "content/research/decision-leads.json").read_text())
    resolved = validate_research(ledger, leads, cases, discovery, root)
    rows = []
    for row in ledger["years"]:
        related = [e for e in resolved if row["year"] in e["years"]]
        exact = [e for e in resolved if e["kind"] == "case" and e["cutoff_year"] == row["year"]]
        rows.append({**row, "cutoff_case_ids": [e["id"] for e in exact],
                     "related_case_ids": [e["id"] for e in related if e["kind"] == "case" and e not in exact],
                     "topic_ids": [e["id"] for e in related if e["kind"] == "topic"],
                     "unresolved_ids": [e["id"] for e in related if e["kind"] == "unresolved"]})
    return {"schema_version": 1, "updated_at": ledger["updated_at"], "years": rows,
            "readings": ledger["readings"], "entries": resolved,
            "counts": {"cases": sum(e["kind"] == "case" for e in resolved),
                       "topics": sum(e["kind"] == "topic" for e in resolved),
                       "unresolved": sum(e["kind"] == "unresolved" for e in resolved),
                       "year_statuses": dict(Counter(r["scan_status"] for r in rows))}}


def render_map(research: dict) -> str:
    entries = {e["id"]: e for e in research["entries"]}
    def refs(ids):
        return "<br>".join(f"{identifier}：{entries[identifier]['title']}" for identifier in ids) or "—"
    lines = ["# 逐年决策研究地图", "", "由 `lab/research_data.py --write-map` 生成；修改研究输入后重建，不手工改计数。", "",
             f"更新：{research['updated_at']}。{research['counts']['cases']} 篇完整练习，{research['counts']['topics']} 项原文已定位候选，{research['counts']['unresolved']} 项未定型线索。跨年引用不重复计数。", "",
             "筛查状态只表示明确范围的研究工作。完整练习按独立截点年份列出，关联年份不冒充新案例。现有部分核读不等于整年已扫完。", "",
             "| 年份 | 年度筛查 | 当年独立截点案例 | 其他年份相关案例 | 候选／未定型线索 | 下一步 |", "| --- | --- | --- | --- | --- | --- |"]
    for row in research["years"]:
        cells = [row["year"], YEAR_STATUSES[row["scan_status"]], refs(row["cutoff_case_ids"]), refs(row["related_case_ids"]),
                 refs(row["topic_ids"] + row["unresolved_ids"]), row["next_step"]]
        lines.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in cells) + " |")
    lines += ["", "## 本轮核读与来源边界", ""]
    for r in research["readings"]:
        lines.append(f"- `{r['id']}`：[本地原件](../{r['local_path']})，PDF {r['pages'][0]}—{r['pages'][1]}。{r['scope']} 文档日期：{r.get('document_date') or '未确认'}；首次公开：{r.get('public_at') or '未确认'}。{r['limitations']}")
    lines += ["", "历史案例／候选沿用各自底稿，不将其继承引用当成本轮全信复核。", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-map", action="store_true")
    args = parser.parse_args()
    cases, _ = load_content()
    discovery = load_discovery({c["case_id"] for c in cases if c["status"] in READY})
    research = load_research(cases, discovery)
    if args.write_map:
        (ROOT / "doc/year-decision-map.md").write_text(render_map(research))
    print(json.dumps(research["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
