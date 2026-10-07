"""Validate source-located research topics without promoting them to cases."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from case_data import ROOT


def local_source_path(relative: str, root: Path = ROOT) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to((root / "raw_data/primary").resolve()) or not path.is_file():
        raise ValueError(f"missing/escaping discovery source: {relative}")
    if path.suffix != ".pdf":
        raise ValueError(f"discovery source must be PDF: {relative}")
    return path


def validate_discovery(data: dict, case_ids: set[str], root: Path = ROOT) -> None:
    if data.get("schema_version") != 1:
        raise ValueError("unknown discovery schema")
    seen = set()
    filenames = {}
    for topic in data["topics"]:
        identifier = topic["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identifier) or identifier in seen or identifier in case_ids:
            raise ValueError(f"duplicate/invalid discovery id: {identifier}")
        seen.add(identifier)
        if topic["status"] != "source_located":
            raise ValueError("discovery topics are not reviewed cases")
        if type(topic["priority"]) is not int or topic["priority"] not in {1, 2, 3}:
            raise ValueError("invalid discovery priority")
        if not topic["years"] or any(type(y) is not int or not 1957 <= y <= 2024 for y in topic["years"]):
            raise ValueError("invalid discovery years")
        for field in ("period", "theme", "title", "record", "tension", "learn", "gaps"):
            if not isinstance(topic.get(field), str) or not topic[field].strip():
                raise ValueError(f"missing discovery field: {field}")
        if not topic["sources"]:
            raise ValueError("discovery topic needs sources")
    promoted_cases = set()
    for item in data.get("promoted", []):
        identifier = item["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identifier) or identifier in seen:
            raise ValueError("duplicate/invalid promoted topic id")
        seen.add(identifier)
        if item.get("status") != "case_available" or item.get("case_id") not in case_ids:
            raise ValueError("promoted topic must reference an existing ready case")
        if item["case_id"] in promoted_cases:
            raise ValueError("duplicate promoted case")
        promoted_cases.add(item["case_id"])
        if not item.get("title") or not item.get("boundary"):
            raise ValueError("promoted topic needs title and boundary")
        if not item.get("years") or any(type(y) is not int or not 1957 <= y <= 2024 for y in item["years"]):
            raise ValueError("invalid promoted topic years")
    reading = data["reading"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", reading["id"]):
        raise ValueError("invalid reading id")
    if reading["status"] != "editorial_reading":
        raise ValueError("editorial reading is not a reviewed case")
    article = (root / reading["path"]).resolve()
    if not article.is_relative_to((root / "content/readings").resolve()) or not article.is_file():
        raise ValueError("missing/escaping reading path")
    for source in [s for item in [*data["topics"], reading] for s in item["sources"]]:
        if not source.get("title") or not source.get("locator"):
            raise ValueError("discovery source needs title and locator")
        if bool(source.get("local_path")) == bool(source.get("url")):
            raise ValueError("source needs exactly one local path or URL")
        if source.get("local_path"):
            path = local_source_path(source["local_path"], root)
            if type(source.get("page")) is not int or source["page"] < 1:
                raise ValueError("discovery source needs positive page")
            if path.name in filenames and filenames[path.name] != path:
                raise ValueError("discovery source filename collision")
            filenames[path.name] = path
        else:
            url = urlsplit(source["url"])
            if url.scheme != "https" or not url.netloc:
                raise ValueError("unsafe discovery source URL")
    deepened = [item["case_id"] for item in data["deepening"]]
    if len(deepened) != len(set(deepened)) or set(deepened) - case_ids:
        raise ValueError("deepening must reference distinct existing cases")
    for item in data["deepening"]:
        if not item.get("boundary") or not item.get("steps"):
            raise ValueError("deepening needs steps and boundary")


def load_discovery(case_ids: set[str], root: Path = ROOT) -> dict:
    data = json.loads((root / "content/discovery.json").read_text())
    validate_discovery(data, case_ids, root)
    return data
