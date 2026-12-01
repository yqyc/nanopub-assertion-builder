# nanopub-assertion-builder — 断言级知识单元 Skill

Playground「阅读14｜Nanopublication」赛题作品。

**作品目录：`阅读14-github/`（入口 `阅读14-github/SKILL.md`）**&#8203;

把论文段落拆成**可独立判真的科研断言**，每条绑定最小证据片段与来源元数据，导出可机器读取的 Nanopublication（JSON-LD）。

- **拆得细**：单一关系、具名主体、单句、20–300 字 —— N1 机器校验
- **对得上**：引句逐字、≤400 字、须同时覆盖主体与客体关键词 —— N2 最小充分性
- **追得回**：title / authors / year + sid / page 全链路，元数据缺失时从首页版式与 arXiv 编号推断
- **读得懂**：固定 JSON-LD `@context`，下游 `json.load` 即可解析

## 快速开始

详见 `阅读14-github/README.md`；设计理由与已有方案的边界见 `阅读14-github/DESIGN.md`。

## 结构

- `SKILL.md` 技能主入口（五步流程）
- `vocab/predicates.json` 受控关系词表（18 个关系 + 限定键 + 置信级别）
- `scripts/` index_sources / paper_meta / validate_nanopubs / build_nanopubs / selfcheck
- `templates/` nanopub 与 result 字段模板
- `examples/sample_assertions.md` **20 条断言样例**（已用同一套规则校验通过）

## 说明

依赖 Python 3 + PyMuPDF；N1–N4 全部机器可判，闸门不过不交付。
