#!/usr/bin/env python3
"""paper_meta.py — 来源元数据解析（零模型请求）。

优先 PDF 元数据（title/author/creationDate）；缺失时从首页版式推断：
- 标题：字号最大的非水印行（排除 arXiv / [cs.XX] / 日期 / © / Preprint）
- 作者：标题下方字号略小的前两行
- 年份：优先 arXiv 编号（arXiv:YYMM → 20YY），否则取创建/修改日期
缺项如实留空并标注 provenance_source，不编造。
"""
import argparse
import json
import os
import re
import sys

WATER = re.compile(r"arXiv:|\[cs\.[A-Z]{2}\]|^\d{1,2}\s+[A-Z][a-z]{2}\s+\d{4}$|©|Preprint", re.I)


def build_meta(pdf):
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        doc = fitz.open(pdf)
        m = doc.metadata or {}
        title = (m.get("title") or "").strip()
        authors = (m.get("author") or "").strip()

        page = doc[0]
        first_text = page.get_text()
        lines = []
        for b in page.get_text("dict").get("blocks", []):
            for ln in b.get("lines", []):
                txt = "".join(sp.get("text", "") for sp in ln.get("spans", [])).strip()
                size = max((sp.get("size", 0) for sp in ln.get("spans", [])), default=0)
                if txt and size and not WATER.search(txt):
                    lines.append({"text": txt, "size": round(size, 1), "y": ln["bbox"][1]})

        source = "pdf_metadata"
        if not title and lines:
            top = max(lines, key=lambda x: (len(x["text"]) > 8, x["size"]))
            title = top["text"]
            below = sorted([l for l in lines if l["y"] > top["y"] and l["size"] < top["size"]],
                           key=lambda x: x["y"])
            if not authors:
                authors = " ".join(l["text"] for l in below[:2])[:200]
            source = "pdf_metadata+layout_guess"

        year = ""
        mm = re.search(r"arXiv:\s*(\d{2})(\d{2})", first_text)
        if mm:
            year = "20" + mm.group(1)
        else:
            for k in ("creationDate", "modDate"):
                y = re.search(r"(19|20)\d{2}", str(m.get(k) or ""))
                if y:
                    year = y.group(0)
                    break

        doi = ""
        mm2 = re.search(r"(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)", first_text)
        if mm2:
            doi = mm2.group(1).rstrip(".,;")
        return {"title": title, "authors": authors, "year": year, "doi": doi,
                "source_pdf": os.path.basename(pdf), "provenance_source": source,
                "missing": [k for k in ("title", "authors", "year") if not {"title": title, "authors": authors, "year": year}[k]]}
    except Exception as e:
        print(f"WARN: 元数据解析失败: {e}", file=sys.stderr)
        return {"title": "", "authors": "", "year": "", "source_pdf": os.path.basename(pdf),
                "provenance_source": "missing", "missing": ["title", "authors", "year"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()
    meta = build_meta(args.pdf)
    json.dump(meta, open(args.output, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK: title={meta['title'][:50]!r} authors={meta['authors'][:40]!r} year={meta['year']} "
          f"({meta['provenance_source']})")
    sys.exit(0)


if __name__ == "__main__":
    main()
