---
name: nanopub-assertion-builder
description: "把论文段落拆成可独立判真的科研断言，并为每条绑定最小证据片段、原文位置与来源元数据，导出可机器读取的 Nanopublication（JSON-LD/flat JSON）。受控关系词表 + 断言粒度判据 + 证据最小充分性判据全部机器校验（N1-N4）。适用于把结论段、摘要、结果讨论转成知识单元。触发词：Nanopublication、断言拆解、证据绑定、知识单元、claim extraction、provenance。"
---

# Nanopub Assertion Builder — 断言级知识单元

**不是把整段塞进一个字段，而是一句话一条断言，一条断言一份证据，一份证据一个位置。**

四指标：**拆得细**（单一关系、独立可判）／**对得上**（最小充分证据片段 + 位置）／**追得回**（断言→证据→论文→作者→年份链路）／**读得懂**（字段与序列化固定，下游可直接解析）。

## 调用方式（Harness 执行流程）

输入：`/input/case.json` + `/input/task.md` + 论文 PDF。工作区 `/app/work`，产物 `/app/output`。

### 第 0 步 — 读题（任务书优先）

读 task.md/case.json：抽取范围（哪些章节/段落）、断言数量要求、目标读者、`output_contract`。
任务书要求覆盖本 Skill 默认值；`case.json` 缺失时用最小结构继续（case_id 记 unknown）。

### 第 1 步 — 建文献索引（机器，零请求）

```bash
python3 scripts/index_sources.py /input -o /app/work/sources.json
python3 scripts/paper_meta.py <PDF路径> -o /app/work/meta.json
```

`meta.json` 提供 provenance（title/authors/year，缺失时从首页版式推断，年份优先取 arXiv 编号）。
若推断仍缺项，用 `--title/--authors/--year` 手工指定，或在 limits 如实申报——**不许编造**。

每段得 `sid`（如 `d1-p012`）、`doc`、`page`、`text`。**证据引句只能逐字取自这些段。**

材料发现顺序：case.json 里声明的路径 → 递归扫描 `/input`（.pdf/.txt/.md，后缀大小写不敏感）。
两者都没有时脚本 **exit 2 并写 `no_material`**——此时按保底规则产出 failed 结果，不要继续空转。

### 第 2 步 — 拆断言（模型，2-3 批）

对目标段落逐句拆解，写 `/app/work/raw_nanopubs.json`：

```json
{"nanopubs": [
 {"assertion": {
    "subject": "Transformer", "predicate": "REL:PROPOSES", "object": "self-attention architecture",
    "text": "Transformer 是完全基于注意力机制的序列转录架构"},
  "qualifiers": {"task": "machine translation", "dataset": "WMT 2014"},
  "evidence": [{"sid": "d1-p002", "page": 1, "quote": "基于注意力的原文句，逐字", "type": "direct"}],
  "confidence": {"level": "high", "basis": "原文直接陈述，无推断"}}
]}
```

拆解规则（**N1 会机器校验**）：
1. **一条断言一个关系**：并列/因果复合句必须拆开（"A 优于 B 且训练更快" → 两条）；
2. **主体必须具名**：不许用 it/this/该/其 开头，把指代还原成名词；
3. **条件与范围进 qualifiers**：task / dataset / metric / condition / compared_to，不许把限定条件抹掉；
4. **关系取自受控词表** `vocab/predicates.json`（REL:PROPOSES / USES / OUTPERFORMS / ACHIEVES / REDUCES / REQUIRES / CONSISTS_OF / EVALUATED_ON / LIMITS …），表外关系必须在 `changes` 说明并扩展词表；
5. 断言长度 20-300 字符、单句；**不许整段照抄**；
6. 数值型断言（ACHIEVES/OUTPERFORMS）必须把数值写进 qualifiers.value，并在证据引句里出现。

### 第 3 步 — 绑定证据（模型 + 规则）

- 每条断言的 `evidence.quote` 必须**逐字**来自该 `sid` 的段落，长度 ≤ 400 字符；
- 引句必须**同时出现主体与客体的关键词**（N2 会机器校验）——否则说明证据不是"最小充分"，
  要么换引句，要么把断言改窄；
- `type`：`direct`（原文直接陈述）/ `indirect`（需推断，此时 confidence 最高为 medium）。
- **跨语言时（中文断言 + 英文引句）**：断言或 qualifiers 里必须带**可核验锚点**（数值或专名），
  N2 会用锚点判定支撑关系；既无数值也无专名的跨语言断言会被判违规——这是刻意的，因为无法机器核验。

### 第 4 步 — 校验（机器，零请求）

```bash
python3 scripts/validate_nanopubs.py /app/work/raw_nanopubs.json /app/work/sources.json \
  --vocab vocab/predicates.json --prov /app/work/meta.json -o /app/work/validate_report.json
```

违规按 N1/N2/N3/N4 分类回改：拆句、还原主体、改窄断言、换引句、补 qualifiers、补 confidence.basis。
改不动的断言降级进 `uncertain_items`，**不许留着违规**。

### 第 5 步 — 闸门与导出（机器，零请求）

```bash
# ① 先导出（build 会生成 result.json，selfcheck 才能校验它）
python3 scripts/build_nanopubs.py /app/work/raw_nanopubs.json /input/case.json -o /app/output \
  --sources /app/work/sources.json --vocab vocab/predicates.json \
  --report /app/work/validate_report.json --meta /app/work/meta.json
# ② 再闸门（必须 PASS 才算交付完成；FAIL 则按提示回改后重跑 ①）
python3 scripts/selfcheck.py /app/output/result.json /input/case.json --report /app/work/validate_report.json
```

顺序固定为 **build → selfcheck**（selfcheck 校验 build 生成的 result.json）。产物：
- `nanopubs.jsonld`：JSON-LD，下游可直接解析（@context + np_id/assertion/evidence/provenance/confidence）
- `result.json`：断言 + 校验统计 + 申报项
- `notes.md`：断言表（主体—关系—客体—限定—置信—证据）

**契约字段**：`output_contract` 支持 `list[str]` / `dict` / `list[dict]` 三种形态；
缺失字段由 build 自动补 `null` 占位并写入 `limits`，闸门会点名——**占位不等于完成**，能改就改。

## 输出格式（单条 nanopub）

```
np_id          唯一标识（np:0001）
assertion      {id, subject, predicate, object, text}
qualifiers     {task, dataset, metric, value, condition, compared_to, section}
evidence[]     {id, sid, page, quote（逐字，≤400）, type(direct|indirect)}
provenance     {title, authors, year, source_pdf}
confidence     {level(high|medium|low), basis}
```

## 硬性保底规则

任何一步失败，都必须在 `/app/output/result.json` 写最小结果（status=failed + limits + changes），不得异常退出。

## 异常处理

| 情况 | 处置 |
|-|-|
| 无文字层/扫描件 | 断言无法取证 → status=partial/failed，unreported 写"材料无文字层" |
| 原文无法访问/加密 | 立即 failed 拒答 |
| 证据跨图表 | 用题注块作证据，type=indirect，confidence ≤ medium |
| 断言找不到支撑片段 | 降级 uncertain_items，不硬凑 |
| 断言与证据冲突 | 记 conflicts（给两处斜杠），正文断言改窄 |
| PDF 元数据缺作者/年份 | provenance 留空 + limits 申报，不编造 |
| 受控词表不够用 | changes 记录新增关系及定义 |

## 自查清单

- [ ] 每条断言单一关系、具名主体、单句、20-300 字
- [ ] 关系全部来自受控词表
- [ ] 每条断言 ≥1 条逐字证据，且引句同时含主体与客体关键词
- [ ] 数值型断言有 qualifiers.value 且出现在引句中
- [ ] provenance 的 title/authors/year 齐全（缺项已申报）
- [ ] nanopubs.jsonld 可被 json 直接解析，id 唯一
- [ ] selfcheck.py PASS
