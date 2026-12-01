#!/usr/bin/env python3
"""index_sources.py — 文献段落索引（第 1 步，零模型请求）。

把 /input 下的 PDF（可多篇）解析成可检索的段落集合，每段带稳定 sid：
{sid, doc, page, text}。sid 形如 d1-p012，用于论断—证据的唯一回链。
"""
import argparse
import glob
import json
import os
import re
import sys


def pdf_paragraphs(path):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    out = []
    for i, page in enumerate(doc, start=1):
        lines = []
        for b in page.get_text("blocks"):
            t = re.sub(r"\s+", " ", str(b[4])).strip()
            if not t or "@" in t or t.startswith("arXiv:") or re.sub(r"[^A-Za-z]", "", t) == "":
                continue
            lines.append(t)
        buf = ""
        for ln in lines:
            if buf and not re.search(r"[.!?。！？:：]$", buf):
                buf = buf + " " + ln
            else:
                if buf:
                    out.append((i, buf))
                buf = ln
        if buf:
            out.append((i, buf))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_dir", nargs="?", default="/input")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()

    pdfs = sorted(glob.glob(os.path.join(args.input_dir, "*.pdf")))
    if not pdfs:
        print(f"WARN: {args.input_dir} 下没有 PDF", file=sys.stderr)

    sources, warnings = [], []
    for di, p in enumerate(pdfs, start=1):
        try:
            paras = pdf_paragraphs(p)
        except Exception as e:
            warnings.append(f"{os.path.basename(p)} 解析失败: {e}")
            continue
        for pi, (page, text) in enumerate(paras, start=1):
            sources.append({"sid": f"d{di}-p{pi:03d}", "doc": os.path.basename(p),
                            "page": page, "text": text})

    json.dump({"count": len(sources), "docs": [os.path.basename(x) for x in pdfs],
               "sources": sources, "warnings": warnings},
              open(args.output, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK: {len(pdfs)} 篇文献 / {len(sources)} 段 -> {args.output}")
    sys.exit(0)


if __name__ == "__main__":
    main()
