#!/usr/bin/env python3
"""index_sources.py — 文献段落索引（第 1 步，零模型请求）。

材料发现顺序（解决"只认 /input/*.pdf"导致整题空转）：
1. 读 case.json，遍历所有字符串值，找以 .pdf/.txt/.md 结尾的路径（相对 input_dir 解析）
2. 递归扫描 input_dir 下所有 .pdf/.txt/.md（后缀大小写不敏感）
3. 都找不到 → 写 {"count":0,"error":"no_material"} 并 **exit 2**（让上层走 failed 保底，不静默空转）

输出每段：{sid, doc, page, text}；文本材料按空行切段，无空行时整篇合并为一段。
"""
import argparse
import json
import os
import re
import sys

SUFFIX = (".pdf", ".txt", ".md")


def from_case_json(case_path, input_dir):
    found = []
    try:
        data = json.load(open(case_path, encoding="utf-8"))
    except Exception:
        return found

    def walk(o):
        if isinstance(o, str):
            s = o.strip()
            if s.lower().endswith(SUFFIX):
                cand = s if os.path.isabs(s) else os.path.join(input_dir, s)
                if os.path.exists(cand):
                    found.append(cand)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(data)
    return found


def scan_input(input_dir):
    out = []
    for dirpath, _, files in os.walk(input_dir):
        for f in files:
            if f.lower().endswith(SUFFIX):
                out.append(os.path.join(dirpath, f))
    return sorted(set(out))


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
            if not t or "@" in t or t.startswith("arXiv:"):
                continue
            if re.fullmatch(r"[^A-Za-z\u4e00-\u9fff]*", t):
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


def text_paragraphs(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    if len(blocks) <= 1:
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
        blocks = [" ".join(lines)] if lines else []
    return [(1, b) for b in blocks]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_dir", nargs="?", default="/input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--case", default=None, help="case.json 路径，默认 <input>/case.json")
    args = ap.parse_args()

    case_path = args.case or os.path.join(args.input_dir, "case.json")
    warnings = []

    materials, how = [], "case.json"
    if os.path.exists(case_path):
        materials = from_case_json(case_path, args.input_dir)
    if not materials:
        materials, how = scan_input(args.input_dir), "recursive_scan"

    if not materials:
        json.dump({"count": 0, "error": "no_material", "input_dir": args.input_dir,
                   "warnings": ["未在 case.json 或目录树中找到 .pdf/.txt/.md 材料"]},
                  open(args.output, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"FAIL: no_material（{args.input_dir} 下没有 .pdf/.txt/.md）", file=sys.stderr)
        sys.exit(2)

    sources = []
    for di, p in enumerate(materials, start=1):
        try:
            paras = pdf_paragraphs(p) if p.lower().endswith(".pdf") else text_paragraphs(p)
        except Exception as e:
            warnings.append(f"{os.path.basename(p)} 解析失败: {e}")
            continue
        for pi, (page, text) in enumerate(paras, start=1):
            sources.append({"sid": f"d{di}-p{pi:03d}", "doc": os.path.basename(p),
                            "page": page, "text": text})

    json.dump({"count": len(sources), "discovered_via": how,
               "docs": [os.path.basename(m) for m in materials],
               "sources": sources, "warnings": warnings},
              open(args.output, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK: {len(materials)} 篇材料（{how}）/ {len(sources)} 段 -> {args.output}")
    sys.exit(0)


if __name__ == "__main__":
    main()
