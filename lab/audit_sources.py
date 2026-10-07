#!/usr/bin/env python3
"""Inventory source files without treating filenames or PDF metadata as verification."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def inventory(root: Path = ROOT) -> list[dict]:
    reviews = json.loads((root / "content/letter-reviews.json").read_text())
    records = []
    for path in sorted((root / "raw_data/primary/warren_buffett_letters").glob("*.pdf")):
        document_id = path.stem
        year = int(document_id[:4])
        review = reviews.get(document_id, {})
        if year <= 1970:
            provenance = "lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对"
        elif year <= 2006:
            provenance = "lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对"
        else:
            provenance = "lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对"
        try:
            reader = PdfReader(path)
            page_count = len(reader.pages)
            extraction_status = "extractable" if any(p.extract_text().strip() for p in reader.pages[:2]) else "needs_ocr"
        except Exception as error:
            page_count, extraction_status = None, f"read_error: {type(error).__name__}"
        record = {
            "document_id": document_id,
            "filename_year": year,
            "local_path": str(path.relative_to(root)),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": path.stat().st_size,
            "pdf_pages": page_count,
            "extraction_status": extraction_status,
            "reported_provenance": provenance,
            "original_url": None,
            "author": None,
            "issuer": None,
            "document_kind": "unverified",
            "document_date": None,
            "public_at": None,
            "public_at_status": "unknown",
            "review_status": "needs_identity_review",
            "completeness_status": "unchecked",
            "tasks": ["确认作者与机构", "确认文档类型及是否多信组合", "检查首尾、缺页与截断", "记录落款、覆盖期与实际公开时间", "核对上游版本及 PDF/印刷页码"],
            **review,
        }
        records.append(record)
    return records


def main() -> None:
    records = inventory()
    output = ROOT / "raw_data/processed/letter_inventory.json"
    output.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    events = json.loads((ROOT / "raw_data/processed/events.json").read_text())
    lines = [
        "# 原始资料与旧案例审计", "",
        "由 `python lab/audit_sources.py` 从本地文件和 `content/letter-reviews.json` 生成。文件校验值用于追踪版本，不证明来源真实性。", "",
        "## 77 份信件的核验队列", "",
        "身份核对仅表示已确认署名、落款和相关页，不能等同全信事实审核。落款日期不是首次公开日期；未知值保留为空。", "",
        "| 文档 | PDF 页数 | 文档日期 | 核验状态 | 完整性 | 来源路径与待办 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in records:
        completeness = row.get('completeness_note', row['completeness_status'])
        lines.append(f"| [{row['document_id']}](../{row['local_path']}) | {row['pdf_pages']} | {row.get('document_date') or '待核'} | {row['review_status']} | {completeness} | {row['reported_provenance']}；公开时间待核 |")
    lines += ["", "## 16 个旧事件的证据缺口", "",
              "旧事件文案均按待复核处理。链接或旧引用数量不能替代对关键主张的核验。", "",
              "| 年份 / 旧选题 | 原引用 ID | 主要缺口 | 处理 |", "| --- | --- | --- | --- |"]
    specific = {
        2008: ("交易条款、决策时点、资金约束、后续现金流；年度股价不能作单笔收益", "由 Goldman Sachs 独立案例替代"),
        1985: ("原始信件、先前继续经营的承诺、退出时间、行业与员工视角", "列入首发研究"),
        1973: ("买入时点、同期公司资料、估值依据、后续冲击的先后顺序", "列入首发研究"),
        2016: ("最初交易主体、逐阶段仓位、当时信息及后来解释", "保留待研究"),
        2023: ("人物影响的具体证据；不能构造虚假的买卖选项", "改为背景选题"),
        2024: ("收益口径、统计区间和股息；业绩表不等于决策", "改为数据导读"),
    }
    for event in events:
        gap, action = specific.get(int(event["year"]), ("实际行动与原文定位、同期独立材料、可得信息截点、替代方案", "保留待研究"))
        lines.append(f"| {event['year']} / {event['title']} | {event['source_ids']} | {gap} | {action} |")
    lines += ["", "## 复核记录", "", "- `content/letter-reviews.json` 保存人工核读结论；库存脚本不会自动将资料标为已审核。",
              "- 全部哈希、页数、文件尺寸与任务见 `raw_data/processed/letter_inventory.json`。",
              "- 旧事件只是选题池，不作为首版已完成案例展示。", ""]
    (ROOT / "doc/source-audit.md").write_text("\n".join(lines))
    print(f"Inventoried {len(records)} PDFs and {len(events)} legacy events; identity checked: {sum(r['review_status'] == 'identity_checked' for r in records)}")


if __name__ == "__main__":
    main()
