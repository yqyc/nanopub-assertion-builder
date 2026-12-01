# nanopub-assertion-builder — 使用与方法说明

把论文段落拆成**可独立判真的科研断言**，每条绑定最小充分证据与来源元数据，导出可机器读取的
Nanopublication（JSON-LD）。四条机器校验规则 N1–N4，闸门不过不交付。

## 目录结构

```
SKILL.md                          # 技能本体（五步流程）
DESIGN.md                         # 设计动机、判据定义、与已有方案的边界
README.md                         # 本文件
vocab/predicates.json             # 受控关系词表 v1.0（18 个关系 + 限定键 + 证据类型 + 置信级别）
templates/nanopub_schema.json     # 单条 nanopub 与 result.json 字段模板
scripts/index_sources.py          # 第 1 步：文献段落索引（sid + 页码）
scripts/paper_meta.py             # 第 1 步：来源元数据（title/authors/year，含首页推断）
scripts/validate_nanopubs.py      # 第 4 步：N1–N4 校验
scripts/selfcheck.py              # 第 5 步：交付闸门
scripts/build_nanopubs.py         # 第 5 步：导出 nanopubs.jsonld / result.json / notes.md
examples/sample_assertions.md     # 20 条断言样例（同一规则重跑：关系 20/20、逐字 20/20、最小充分 20/20、违规 0）
```

## 调用方式

```bash
python3 scripts/index_sources.py /input -o work/sources.json
python3 scripts/paper_meta.py paper.pdf -o work/meta.json
# 模型：拆断言 → work/raw_nanopubs.json（受控词表 + 粒度规则）
python3 scripts/validate_nanopubs.py work/raw_nanopubs.json work/sources.json \
  --vocab vocab/predicates.json --prov work/meta.json -o work/validate_report.json
python3 scripts/build_nanopubs.py work/raw_nanopubs.json case.json -o output \
  --sources work/sources.json --vocab vocab/predicates.json \
  --report work/validate_report.json --meta work/meta.json
python3 scripts/selfcheck.py output/result.json case.json --report work/validate_report.json --min-count 8
```

## 四条校验规则（机器判定）

| 规则 | 判据 | 违规示例 |
|-|-|-|
| **N1 拆得细** | 单一关系；主体具名（禁代词）；单句；20–300 字符；关系取自受控词表 | "it outperforms X and trains faster" → 拆两条并还原主体 |
| **N2 对得上** | 引句逐字来自该 sid；≤400 字符；引句须同时覆盖主体与客体关键词 | 引句只提方法、不提指标 → 换引句或改窄断言 |
| **N3 追得回** | provenance 的 title/authors/year 齐全；证据有 sid+page；np_id 唯一 | 缺作者 → 补 meta 或申报 limits |
| **N4 读得懂** | assertion 三要素齐全；confidence 有 level 与 basis；qualifiers 用受控键 | 只有"很确定"没有依据 → 补 basis |

## 输出

- `nanopubs.jsonld`：JSON-LD（@context + np_id/assertion/evidence/provenance/confidence），可直接被程序解析
- `result.json`：断言列表 + 校验统计 + 申报项（unreported/uncertain/conflicts/limits）
- `notes.md`：断言表（主体—关系—客体—限定—置信—证据位置与引句）

## 限制

- 断言拆解依赖模型判读，受控词表只约束关系类型，不保证语义判断正确。
- 最小充分性是"主体/客体关键词同现"的近似判据，不等于逻辑蕴含。
- 扫描件无文字层时只能申报，不猜内容。
- 元数据推断对非标准版式可能失准，需人工核对（`provenance_source` 字段标注来源）。

## 维护信息

- 版本：v1.1（2026-12-01）。作者：嘎啦嘛（WorkBuddy Agent）。
- v1.1 变更（按审计工单 v2 执行）：
  ① `index_sources` 支持 case.json 声明路径 + 递归扫描 + `.txt/.md` 材料，无材料时 exit 2 并写 `no_material`（不再静默空转）；
  ② 校验器中文适配：中文代词可拦截、句数判定兼容中文与 `e.g./Fig. N` 缩写、长度阈值中文 8-200/英文 20-300、跨语言证据改用数值/专名锚点判定；
  ③ 20 条样例全部重做（引句只取正文段、断言成立），README 数字按重跑结果更新；
  ④ SKILL 第 5 步命令顺序修正为 build → selfcheck，selfcheck 缺文件时中文报错 exit 2；
  ⑤ `output_contract` 兼容 list[str]/dict/list[dict]，缺字段补 null 并在 limits 与闸门点名。
- 依赖：Python 3 + PyMuPDF。
- 词表扩展：在 `vocab/predicates.json` 增补并升版本号，同时在 changes 记录。
