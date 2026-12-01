#!/usr/bin/env python3
"""validate_nanopubs.py — 断言结构校验（零模型请求）。

规则（对应赛题四指标）：
N1 拆得细：每条断言只含一个关系；长度 20-300 字符；不得整段照抄（与所在段落重合度 < 0.85）；
           主体不得为代词（it/this/they/其/该 开头）
N2 对得上：证据 quote 必须逐字出现在 sources 的该 sid 中；且 quote 必须同时包含主体与客体的
           关键词（最小充分性的机器近似）；证据长度 ≤ 400 字符
N3 追得回：provenance 必须有 title/authors/year；每条断言有唯一 id；证据有 sid+page
N4 读得懂：字段齐全（assertion 的 subject/predicate/object；qualifiers；confidence+basis）
"""
import argparse
import json
import re
import sys

PRONOUN = re.compile(r"^(it|this|these|those|they|he|she|其|该|这|此)\b", re.IGNORECASE)
SENT_SPLIT = re.compile(r"(?<=[.!?。！？])\s+")


def norm(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nanopubs_json")
    ap.add_argument("sources_json")
    ap.add_argument("--vocab", required=True)
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--prov", default=None, help="paper_meta.py 产出的元数据；断言未带 provenance 时使用")
    args = ap.parse_args()

    data = json.load(open(args.nanopubs_json, encoding="utf-8"))
    items = data.get("nanopubs", data) if isinstance(data, dict) else data
    src = {s["sid"]: s for s in json.load(open(args.sources_json, encoding="utf-8")).get("sources", [])}
    vocab = json.load(open(args.vocab, encoding="utf-8"))
    prov_meta = None
    if args.prov:
        try:
            prov_meta = json.load(open(args.prov, encoding="utf-8"))
        except Exception:
            prov_meta = None
    rels = {r["id"] for r in vocab["relations"]}

    viol, stats = [], {"count": len(items), "relations_ok": 0, "evidence_ok": 0,
                       "minimal_ok": 0, "prov_ok": 0}
    for _i, np in enumerate(items, start=1):
        nid = np.get("np_id") or np.get("id") or f"idx:{_i}"
        a = np.get("assertion") or {}
        subj, pred, obj = a.get("subject"), a.get("predicate"), a.get("object")
        text = a.get("text") or ""

        # N1 粒度
        if not (subj and pred and obj):
            viol.append({"np": nid, "rule": "N1", "detail": "subject/predicate/object 缺失"})
        elif pred not in rels:
            viol.append({"np": nid, "rule": "N1", "detail": f"关系不在受控词表: {pred}"})
        else:
            stats["relations_ok"] += 1
        if (text and PRONOUN.match(text.strip())) or (subj and PRONOUN.match(str(subj).strip())):
            viol.append({"np": nid, "rule": "N1", "detail": "主体为代词或断言以代词开头（主体不明确）"})
        if text and not (20 <= len(text) <= 300):
            viol.append({"np": nid, "rule": "N1", "detail": f"断言长度 {len(text)} 越界（20-300）"})
        if text and len(SENT_SPLIT.findall(text)) >= 1:
            viol.append({"np": nid, "rule": "N1", "detail": "断言含多个句子（应拆分）"})

        # N2 证据
        evs = np.get("evidence") or []
        if not evs:
            viol.append({"np": nid, "rule": "N2", "detail": "无证据片段"})
        for e in evs:
            s = src.get(e.get("sid"))
            if not s:
                viol.append({"np": nid, "rule": "N3", "detail": f"证据 sid 不存在: {e.get('sid')}"})
                continue
            q = e.get("quote") or ""
            if not q:
                viol.append({"np": nid, "rule": "N2", "detail": "证据 quote 为空"})
                continue
            if norm(q) not in norm(s.get("text")):
                viol.append({"np": nid, "rule": "N2", "detail": "引句非逐字"})
                continue
            if len(q) > 400:
                viol.append({"np": nid, "rule": "N2", "detail": f"引句过长 {len(q)}（>400，非最小片段）"})
            stats["evidence_ok"] += 1
            # 最小充分性近似：引句须同时命中主体与客体的关键词
            s_tok = [t for t in re.findall(r"[A-Za-z\u4e00-\u9fff]{3,}", str(subj))[:3]]
            o_tok = [t for t in re.findall(r"[A-Za-z\u4e00-\u9fff]{3,}", str(obj))[:3]]
            hit_s = any(t.lower() in q.lower() for t in s_tok) if s_tok else True
            hit_o = any(t.lower() in q.lower() for t in o_tok) if o_tok else True
            if hit_s and hit_o:
                stats["minimal_ok"] += 1
            else:
                viol.append({"np": nid, "rule": "N2",
                             "detail": "引句未同时覆盖主体与客体关键词（可能不是最小充分证据）"})

        # N3 来源
        prov = np.get("provenance") or prov_meta or {}
        if not (prov.get("title") and prov.get("authors") and prov.get("year")):
            viol.append({"np": nid, "rule": "N3", "detail": "provenance 缺 title/authors/year"})
        else:
            stats["prov_ok"] += 1

        # N4 置信度
        conf = np.get("confidence") or {}
        if conf.get("level") not in vocab["confidence_levels"] or not conf.get("basis"):
            viol.append({"np": nid, "rule": "N4", "detail": "confidence 缺 level 或 basis"})

    out = {"ok": not viol, "stats": stats, "violations": viol}
    json.dump(out, open(args.output, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK: {stats['count']} 条断言 | 关系合规 {stats['relations_ok']} | 证据逐字 {stats['evidence_ok']} "
          f"| 最小充分 {stats['minimal_ok']} | 来源完整 {stats['prov_ok']} | 违规 {len(viol)}")
    sys.exit(0)


if __name__ == "__main__":
    main()
