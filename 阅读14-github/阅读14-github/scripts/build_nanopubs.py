#!/usr/bin/env python3
"""build_nanopubs.py — 断言导出（零模型请求）。

把模型产出的原始断言（raw）规范化为可机器读取的 Nanopublication 结构：
- 补 id（np:0001 / as:0001 / ev:0001）、序号、@context（JSON-LD）
- 从 PDF 元数据补 provenance（title / authors / year / doi），缺项如实标注
- 输出 nanopubs.jsonld（下游可直接解析）、result.json、notes.md（断言表）
"""
import argparse
import json
import os
import re
import sys



def contract_fields(case):
    """兼容三种契约形态：list[str] / dict / list[dict]。返回 [(name, required)]。"""
    raw = case.get("output_contract") or case.get("outputContract") or []
    out = []
    if isinstance(raw, dict):
        for k, v in raw.items():
            out.append((str(k), bool(v) if isinstance(v, bool) else True))
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                out.append((item, True))
            elif isinstance(item, dict):
                name = item.get("name") or item.get("key") or item.get("field")
                if name:
                    out.append((str(name), bool(item.get("required", True))))
    return out

def _load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print(f"WARN: 读取 {p} 失败: {e}", file=sys.stderr)
        return default


def guess_title_authors(pdf):
    """元数据缺失时，从首页版式推断：最大字号行=标题，其下一块=作者。"""
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        doc = fitz.open(pdf)
        page = doc[0]
        lines = []
        for b in page.get_text("dict").get("blocks", []):
            for ln in b.get("lines", []):
                txt = "".join(sp.get("text", "") for sp in ln.get("spans", [])).strip()
                size = max((sp.get("size", 0) for sp in ln.get("spans", [])), default=0)
                if txt and size:
                    lines.append({"text": txt, "size": round(size, 1), "y": ln["bbox"][1]})
        import re as _re
        WATER = _re.compile(r"arXiv:|\[cs\.[A-Z]{2}\]|^\d{1,2}\s+[A-Z][a-z]{2}\s+\d{4}$|©|Preprint", _re.I)
        lines = [l for l in lines if not WATER.search(l["text"])]
        if not lines:
            return "", ""
        top = max(lines, key=lambda x: (len(x["text"]) > 10, x["size"]))
        title = top["text"]
        # 作者：标题下方、字号略小的前两行
        below = [l for l in lines if l["y"] > top["y"] and l["size"] < top["size"]]
        below.sort(key=lambda x: x["y"])
        authors = " ".join(l["text"] for l in below[:2])[:200]
        return title, authors
    except Exception:
        return "", ""


def pdf_meta(pdf):
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        d = fitz.open(pdf)
        m = d.metadata or {}
        year = ""
        try:
            first = "".join(pg.get_text() if hasattr(pg, "get_text") else "" for pg in [d[0]])
        except Exception:
            first = ""
        mm = re.search(r"arXiv://s*(//d{2})(//d{2})", first)
        if mm:
            year = "20" + mm.group(1)
        for k in ("creationDate", "modDate") if not year else ():
            mm = re.search(r"(19|20)\d{2}", str(m.get(k) or ""))
            if mm:
                year = mm.group(0)
                break
        title, authors = (m.get("title") or "").strip(), (m.get("author") or "").strip()
        src_note = "pdf_metadata"
        if not title or not authors:
            gt, ga = guess_title_authors(pdf)
            title = title or gt
            authors = authors or ga
            src_note = "pdf_metadata+layout_guess" if (title or authors) else "missing"
        return {"title": title, "authors": authors, "year": year,
                "source_pdf": os.path.basename(pdf), "provenance_source": src_note}
    except Exception as e:
        print(f"WARN: PDF 元数据读取失败: {e}", file=sys.stderr)
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_json")
    ap.add_argument("case_json")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--sources", default=None)
    ap.add_argument("--vocab", required=True)
    ap.add_argument("--report", default=None)
    ap.add_argument("--pdf", default=None)
    ap.add_argument("--meta", default=None, help="paper_meta.py 产出的元数据 json")
    ap.add_argument("--title", default=None, help="覆盖 paper 标题（PDF 元数据缺失时）")
    ap.add_argument("--authors", default=None)
    ap.add_argument("--year", default=None)
    args = ap.parse_args()

    os.makedirs(args.output, exist_ok=True)
    raw = _load(args.raw_json, {"nanopubs": [], "status": "failed", "limits": ["缺少断言文件"]})
    items = raw.get("nanopubs", raw) if isinstance(raw, dict) else raw
    case = _load(args.case_json, {}) or {}
    rep = _load(args.report, {}) or {}
    meta = {}
    if args.meta and os.path.exists(args.meta):
        meta = _load(args.meta, {}) or {}
    elif args.pdf:
        meta = pdf_meta(args.pdf)

    prov = {
        "title": args.title or meta.get("title") or "",
        "authors": args.authors or meta.get("authors") or "",
        "year": args.year or meta.get("year") or "",
        "source_pdf": meta.get("source_pdf") or "",
    }
    missing_prov = [k for k in ("title", "authors", "year") if not prov.get(k)]

    out = []
    for i, np in enumerate(items, start=1):
        a = dict(np.get("assertion") or {})
        a["id"] = a.get("id") or f"as:{i:04d}"
        evs = []
        for j, e in enumerate(np.get("evidence") or [], start=1):
            evs.append({"id": e.get("id") or f"ev:{i:04d}-{j}", "sid": e.get("sid"), "page": e.get("page"),
                        "quote": e.get("quote"), "type": e.get("type", "direct")})
        out.append({
            "np_id": np.get("np_id") or f"np:{i:04d}",
            "assertion": a,
            "evidence": evs,
            "provenance": {**prov, **(np.get("provenance") or {})},
            "confidence": np.get("confidence") or {"level": "medium", "basis": "未提供"},
            "qualifiers": np.get("qualifiers") or {},
        })

    context = {
        "@vocab": "https://w3id.org/np/ontology#",
        "np_id": "@id",
        "assertion": {"@id": "hasAssertion"},
        "evidence": {"@id": "hasEvidence"},
        "provenance": {"@id": "hasProvenance"},
        "confidence": {"@id": "hasConfidence"},
        "subject": {"@id": "subject"},
        "predicate": {"@id": "predicate"},
        "object": {"@id": "object"},
    }
    np_doc = {"@context": context, "generated_by": "nanopub-assertion-builder/1.0",
              "count": len(out), "nanopubs": out}
    json.dump(np_doc, open(os.path.join(args.output, "nanopubs.jsonld"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    status = raw.get("status") or ("success" if out else "failed")
    limits = list(raw.get("limits") or [])
    if missing_prov:
        limits.append(f"来源元数据缺项：{', '.join(missing_prov)}（PDF 元数据未提供，已留空待人工补录）")
    if status != "success" and not limits:
        limits = ["未声明 success，按 partial 交付"]

    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "nanopubs": out,
        "provenance": prov,
        "verification": {
            "count": len(out),
            "relations_ok": rep.get("stats", {}).get("relations_ok", 0),
            "evidence_ok": rep.get("stats", {}).get("evidence_ok", 0),
            "minimal_ok": rep.get("stats", {}).get("minimal_ok", 0),
            "prov_ok": rep.get("stats", {}).get("prov_ok", 0),
            "violations": len(rep.get("violations", [])),
            "provenance_missing": missing_prov,
        },
        "violations": rep.get("violations", []),
        "unreported": raw.get("unreported", []) if isinstance(raw, dict) else [],
        "uncertain_items": raw.get("uncertain_items", []) if isinstance(raw, dict) else [],
        "conflicts": raw.get("conflicts", []) if isinstance(raw, dict) else [],
        "changes": raw.get("changes", []) if isinstance(raw, dict) else [],
        "limits": limits,
    }
    errs = []
    for name, required in contract_fields(case):
        if name not in result:
            result[name] = None
            errs.append(f"契约字段 {name} 未产出，已占位 null（待人工补）")
            limits.append(f"契约字段 {name} 缺值，占位 null")
    result["validation_errors"] = errs
    json.dump(result, open(os.path.join(args.output, "result.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    L = [f"# 断言表（{result['case_id']}）", "",
         f"- 断言 {len(out)} 条 | 违规 {len(result['violations'])} | 来源：{prov.get('title') or '（缺）'}"
         f"（{prov.get('authors') or '（缺）'}, {prov.get('year') or '（缺）'}）", "",
         "| # | 主体 | 关系 | 客体 | 限定 | 置信 | 证据（p.位置 / 引句） |", "|-|-|-|-|-|-|-|"]
    for np in out:
        a = np["assertion"]
        ev = "; ".join(f"p.{e.get('page')}「{str(e.get('quote'))[:60]}」" for e in np["evidence"])
        L.append(f"| {np['np_id']} | {a.get('subject')} | {a.get('predicate')} | {a.get('object')} | "
                 f"{json.dumps(np.get('qualifiers'), ensure_ascii=False) if np.get('qualifiers') else '—'} | "
                 f"{np['confidence'].get('level')} | {ev} |")
    if result["limits"]:
        L += ["", "## 边界", ""] + [f"- {x}" for x in result["limits"]]
    open(os.path.join(args.output, "notes.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")

    print(f"OK: {len(out)} 条断言 -> nanopubs.jsonld / result.json / notes.md | 违规 {len(result['violations'])}"
          + (f" | 来源缺项 {missing_prov}" if missing_prov else ""))
    sys.exit(0)


if __name__ == "__main__":
    main()
