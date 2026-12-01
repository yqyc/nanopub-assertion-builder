#!/usr/bin/env python3
"""selfcheck.py — 断言导出闸门（零模型请求）。PASS(0)/FAIL(1)。

检查：
1. 断言数量 ≥ --min-count（默认 8），且 id 唯一
2. N1-N4 违规为零（粒度/证据/来源/字段）
3. 每条断言证据非空，且 evidence 的 sid/page 齐全
4. provenance 三要素齐全（缺项必须在 limits 中申报）
5. output_contract 字段齐全；status/limits 一致
"""
import argparse
import json
import os
import sys

STATUS_ENUM = ("success", "partial", "failed", "stuck")
BUILD_FIELDS = {"case_id", "verification", "violations", "nanopubs", "provenance",
                "validation_errors", "limits", "unreported", "uncertain_items", "conflicts", "changes"}



def _contract_fields(case):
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

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nanopubs_json")
    ap.add_argument("case_json")
    ap.add_argument("--report", default=None)
    ap.add_argument("--min-count", type=int, default=12)
    args = ap.parse_args()

    for label, path in (("result.json", args.nanopubs_json), ("case.json", args.case_json)):
        if not os.path.exists(path):
            print(f"错误：找不到 {label}（{path}）。请先运行 build_nanopubs.py 生成 result.json。", file=sys.stderr)
            sys.exit(2)
    data = json.load(open(args.nanopubs_json, encoding="utf-8"))
    items = data.get("nanopubs", data) if isinstance(data, dict) else data
    case = json.load(open(args.case_json, encoding="utf-8"))
    rep = json.load(open(args.report, encoding="utf-8")) if args.report else {}
    problems = []

    if len(items) < args.min_count:
        problems.append(f"断言数 {len(items)} < {args.min_count}")
    ids = [np.get("np_id") for np in items]
    if len(ids) != len(set(ids)):
        problems.append("np_id 有重复")

    if not args.report:
        problems.append("缺少 validate 报告（未校验）")
    else:
        v = rep.get("violations", [])
        for rule in ("N1", "N2", "N3", "N4"):
            hit = [x for x in v if x.get("rule") == rule]
            if hit:
                label = {"N1": "粒度/关系", "N2": "证据", "N3": "来源", "N4": "字段"}[rule]
                problems.append(f"{rule} {label} 违规 {len(hit)} 条")

    no_ev = [np.get("np_id") for np in items if not np.get("evidence")]
    if no_ev:
        problems.append(f"{len(no_ev)} 条断言无证据: {no_ev[:5]}")
    incomplete = [(np.get("np_id"), e.get("sid"), e.get("page"))
                  for np in items for e in np.get("evidence", [])
                  if not e.get("sid") or e.get("page") is None]
    if incomplete:
        problems.append(f"{len(incomplete)} 条证据缺 sid/page: {incomplete[:3]}")

    # 覆盖检查：至少一条断言来自前两页（摘要区），防止只抽结果段
    early = [np for np in items if any((e.get("page") or 99) <= 2 for e in np.get("evidence", []))]
    if not early:
        problems.append("没有来自前两页（摘要区）的断言，覆盖不完整")

    prov = (items[0].get("provenance") if items else {}) or {}
    missing = [k for k in ("title", "authors", "year") if not prov.get(k)]
    limits_text = json.dumps(data.get("limits", []) if isinstance(data, dict) else [], ensure_ascii=False)
    if missing and not any(m in limits_text for m in missing):
        problems.append(f"provenance 缺 {missing} 且 limits 未申报")

    placeholders = []
    for name, required in _contract_fields(case):
        if name in BUILD_FIELDS:
            continue
        val = (data if isinstance(data, dict) else {}).get(name, "__MISSING__")
        if val == "__MISSING__":
            if required:
                problems.append(f"output_contract 字段缺失: {name}")
        elif val is None:
            placeholders.append(name)   # build 自动补的 null 占位
    if placeholders:
        limits_text2 = json.dumps((data or {}).get("limits", []), ensure_ascii=False)
        unseen = [x for x in placeholders if x not in limits_text2]
        if unseen:
            problems.append(f"契约字段占位为 null 但 limits 未说明: {unseen}")
        else:
            print(f"WARN: 契约字段占位为 null（已在 limits 说明）: {placeholders}")
    status = data.get("status") if isinstance(data, dict) else None
    if status not in STATUS_ENUM:
        problems.append(f"status 非法: {status}")
    if status != "success" and isinstance(data, dict) and not data.get("limits"):
        problems.append("非 success 但 limits 为空")

    print(f"== 断言 {len(items)} | 违规 {len(rep.get('violations', []))} | 来源缺项 {missing} ==")
    if problems:
        print("FAIL:")
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print("PASS: 断言结构、证据与来源齐备，可导出")
    sys.exit(0)


if __name__ == "__main__":
    main()
