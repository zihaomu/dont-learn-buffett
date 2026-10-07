"""Check generated local links, anchors and document structure before deployment."""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Document(HTMLParser):
    def __init__(self, text: str):
        super().__init__()
        self.ids = set()
        self.duplicates = []
        self.links = []
        self.lang = None
        self.title_count = 0
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "title":
            self.title_count += 1
        if a.get("id"):
            if a["id"] in self.ids:
                self.duplicates.append(a["id"])
            self.ids.add(a["id"])
        for key in ("href", "src"):
            if a.get(key):
                self.links.append(a[key])


def verify_site(directory: Path) -> dict:
    root = directory.resolve()
    docs = {p: Document(p.read_text()) for p in root.rglob("*.html")}
    errors = []
    links = 0
    for path, doc in docs.items():
        rel = path.relative_to(root)
        if doc.lang != "zh-CN" or doc.title_count < 1:
            errors.append(f"{rel}: missing language or title")
        if doc.duplicates:
            errors.append(f"{rel}: duplicate ids {doc.duplicates}")
        for url in doc.links:
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                if parts.scheme not in {"https", "http", "mailto", "data"}:
                    errors.append(f"{rel}: unsafe URL scheme {url}")
                continue
            links += 1
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            if target.is_dir():
                target = target / "index.html"
            if not target.is_relative_to(root) or not target.is_file():
                errors.append(f"{rel}: missing/escaping local link {url}")
            elif parts.fragment and target in docs and unquote(parts.fragment) not in docs[target].ids:
                errors.append(f"{rel}: missing anchor {url}")
    if not docs:
        errors.append("no HTML pages generated")
    if errors:
        raise ValueError("\n".join(errors))
    return {"pages": len(docs), "links": links}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("html/invest"))
    print(verify_site(parser.parse_args().directory))
