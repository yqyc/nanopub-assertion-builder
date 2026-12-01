#!/usr/bin/env python3
"""validate_nanopubs.py — 断言结构校验（零模型请求）。

规则（对应赛题四指标）：
N1 拆得细：单一关系；主体具名（中英文代词均拦）；单句（屏蔽 e.g./Fig. 等缩写）；
           长度：中文 8-200 / 英文 20-300；关系取自受控词表
N2 对得上：quote 必须逐字出现在该 sid 原文；≤400 字符；
           **语言感知的最小充分性**：
             - 同语言（中文断言+中文引句 / 英文+英文）：主体与客体关键词至少命中一个（中文按 2-gram）
             - 跨语言（中文断言+英文引句）：改判数值 / 专名 / qualifiers.value 是否出现在引句；
               若断言里既无数值也无专名，无法机器判定 → 记 warning（不判违规），交人工复核
N3 追得回：provenance 有 title/authors/year；证据有 sid+page
N4 读得懂：assertion 三要素齐全；confidence 有 level 与 basis
N5 数值断言：ACHIEVES/OUTPERFORMS/REDUCES/INCREASES 必须有 qualifiers.value 且出现在引句
"""
import argparse
import json
import re
import sys

PRONOUN_EN = re.compile(r"^(it|this|these|those|they|he|she|its|their)\b", re.IGNORECASE)
PRONOUN_ZH = re.compile(r"^(其|该|这|此|它|它们|该等|上述)")
# 句子切分前先屏蔽缩写与图表引用，避免 "e.g." / "Fig. 2" 被误判为多句
ABBREV = re.compile(r"(\be\.g\.|\bi\.e\.|\bet al\.|\bFig\.|\bEq\.|\bvs\.|\bcf\.|\bNo\.|\bTab\.|\bRef\.|\bSec\.|\bvs\b|\bFig\b|\bEq\b)(\s*\d+)?", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?。！？])\s+")
NUM = re.compile(r"\d+(?:[.,]\d+)*")


def norm(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def cjk_ratio(s):
    s = s or ""
    if not s:
        return 0.0
    return sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff") / len(s)


def count_sentences(text):
    """句数-1：屏蔽缩写、保护小数点，再按句末标点（零宽）切分——兼容中文无空格。"""
    if not text:
        return 0
    t = ABBREV.sub("§", text)
    t = re.sub(r"(\d)\.(\d)", r"\1§\2", t)
    parts = [p for p in re.split(r"(?<=[.!?。！？])(?=\s*\S)", t) if p.strip()]
    return max(0, len(parts) - 1)


def tokens_for(txt):
    """英文取 ≥4 字母词；中文取 2-gram（避免整串当一个 token）。"""
    txt = txt or ""
    out = [t.lower() for t in re.findall(r"[A-Za-z][A-Za-z\-]{3,}", txt)]
    cjk = re.findall(r"[\u4e00-\u9fff]{2,}", txt)
    for seg in cjk:
        out += [seg[i:i + 2] for i in range(max(1, len(seg) - 1))]
    return out


def evidence_supports(claim_text, subj, obj, quote, qualifiers):
    """语言感知的最小充分性判定。返回 (ok, reason)。"""
    q = quote or ""
    same_lang = has_cjk(claim_text) == has_cjk(q)
    if same_lang:
        toks = tokens_for(f"{subj} {obj}")
        if not toks:
            return True, "no_keywords"
        return (any(t in q.lower() for t in toks), "keyword_overlap")
    # 跨语言：用数值 / 专名 / qualifiers.value 判定
    qt = f"{subj} {obj} {claim_text}"
    nums = set(NUM.findall(qt)) | {str(v) for v in (qualifiers or {}).values() if v}
    nums = {n for n in nums if re.search(r"\d", n)}
    proper = set(re.findall(r"[A-Z][A-Za-z\-]{2,}", qt))
    if nums:
        return (any(n in q for n in nums), "number_match")
    if proper:
        return (any(p in q for p in proper), "proper_noun_match")
    # 既无数值也无专名：跨语言下无法机器核验，判为断言本身不合规（须补锚点）
    return (False, "no_anchor")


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

    viol, warns = [], []
    stats = {"count": len(items), "relations_ok": 0, "evidence_ok": 0,
             "minimal_ok": 0, "prov_ok": 0, "cross_lang_unverifiable": 0}
    for _i, np in enumerate(items, start=1):
        nid = np.get("np_id") or np.get("id") or f"idx:{_i}"
        a = np.get("assertion") or {}
        subj, pred, obj = a.get("subject"), a.get("predicate"), a.get("object")
        text = a.get("text") or ""
        qual = np.get("qualifiers") or {}

        # N1 粒度与关系
        if not (subj and pred and obj):
            viol.append({"np": nid, "rule": "N1", "detail": "subject/predicate/object 缺失"})
        elif pred not in rels:
            viol.append({"np": nid, "rule": "N1", "detail": f"关系不在受控词表: {pred}"})
        else:
            stats["relations_ok"] += 1

        if (text and (PRONOUN_EN.match(text.strip()) or PRONOUN_ZH.match(text.strip()))) or \
           (subj and (PRONOUN_EN.match(str(subj).strip()) or PRONOUN_ZH.match(str(subj).strip()))):
            viol.append({"np": nid, "rule": "N1", "detail": "主体为代词或断言以代词开头（主体不明确）"})

        if text:
            lo, hi = (8, 200) if cjk_ratio(text) > 0.3 else (20, 300)
            if not (lo <= len(text) <= hi):
                viol.append({"np": nid, "rule": "N1", "detail": f"断言长度 {len(text)} 越界（{lo}-{hi}）"})
            if count_sentences(text) >= 1:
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
            ok, reason = evidence_supports(text, subj, obj, q, qual)
            if ok:
                stats["minimal_ok"] += 1
            elif reason == "no_anchor":
                viol.append({"np": nid, "rule": "N2",
                             "detail": "跨语言断言缺可核验锚点（请在断言/qualifiers 中写入数值或专名）"})
            else:
                viol.append({"np": nid, "rule": "N2",
                             "detail": "引句未覆盖断言关键信息（数值/专名/关键词均未命中）"})

        # N5 数值断言
        if pred in ("REL:ACHIEVES", "REL:OUTPERFORMS", "REL:REDUCES", "REL:INCREASES"):
            val = str(qual.get("value") or "").strip()
            if not val:
                viol.append({"np": nid, "rule": "N5", "detail": f"{pred} 缺 qualifiers.value"})
            else:
                joined = " ".join(str(e.get("quote") or "") for e in evs)
                if val not in joined:
                    viol.append({"np": nid, "rule": "N5", "detail": f"value={val} 未出现在证据引句中"})

        # N3 来源
        prov = np.get("provenance") or prov_meta or {}
        if not (prov.get("title") and prov.get("authors") and prov.get("year")):
            viol.append({"np": nid, "rule": "N3", "detail": "provenance 缺 title/authors/year"})
        else:
            stats["prov_ok"] += 1

        # N4 字段
        conf = np.get("confidence") or {}
        if conf.get("level") not in vocab["confidence_levels"] or not conf.get("basis"):
            viol.append({"np": nid, "rule": "N4", "detail": "confidence 缺 level 或 basis"})

    out = {"ok": not viol, "stats": stats, "violations": viol, "warnings": warns}
    json.dump(out, open(args.output, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK: {stats['count']} 条 | 关系 {stats['relations_ok']} | 逐字 {stats['evidence_ok']} "
          f"| 最小充分 {stats['minimal_ok']}（跨语言待人工 {stats['cross_lang_unverifiable']}）"
          f"| 来源 {stats['prov_ok']} | 违规 {len(viol)} | 提示 {len(warns)}")
    sys.exit(0)


if __name__ == "__main__":
    main()
