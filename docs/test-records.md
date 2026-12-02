# 测试记录

### 范围

vigen 校验器与文档结构回归：K1-K17 + A16-A21 门、批次门、段任务包、导出、Node 委托/子集边界、拆卷逐行完整性、buildhelper 文档校验。

### 环境

Windows 11 · Python 3.15 · Node 26 · Git Bash（`C:\Program Files\Git\bin\bash.exe`）。命令与运行要求见 AGENTS.md。

### 方法与结果

| 测试 | 命令 | 结果（2026-12） |
| --- | --- | --- |
| 自检 | `bash scripts/selftest.sh` | 75 通过 / 0 失败 |
| e2e 全量 | `check.py tests/vigen-e2e` | 全部通过 |
| blind 全量 | `check.py tests/vigen-blind-run-4b684da` | 全部通过 |
| 可选门 | `--gate A21` / `--gate A18,A21` | 全部通过（全库夹具零误报） |
| 批次门 | `--batch milestone` | 通过（默认门全量） |
| 段任务包 | `pack.py segment 段1 --shots S1` | 骨架 A 全文自 prompt-video 抽出 |
| 导出 | `export.py --out` | 6 文件 + manifest + checksums（asserts_approval=false） |
| Node 委托 | `check.mjs`（委托 / `VIGEN_NODE_NO_DELEGATE=1`） | 委托输出与 Python 一致；子集拒绝 A21 退出码 2 |
| 拆卷完整性 | 逐行反向比对（bb587c7 原文件 vs 新卷拼回） | cinematography 0 缺失；prompt-rules 12、templates 38 条缺失逐条核实为有意改写 |
| buildhelper 校验 | `check_docs.py -root . -stage release` | 补缺前 1 FAIL（缺 docs/plan.md）；补缺后 0 FAIL |
| 外部审查复验（GPT） | 四轮共 12 项 FAIL 逐条复现→修复→回归 | 全修复；selftest 75→84 全过 |
| H3 官方 Context-IR | K1/K8/K17/A21 对 IR 结构化格式（含 `<d>` 台词）双端回归 | selftest 84→90 全过 |

### 已知缺陷

- `--batch 04` 对 e2e 夹具报 146 条 A17（缺段卡打斗判定 / 正文对象登记）：该夹具项目本就不满足 A17 批次留痕，用改动前旧 check.py 复跑同为 146 条——预存行为，非回归。
- README.md 253 行超 buildhelper 默认 40 行上限：按「存量项目不为过长度检查压缩 README」记已知，不处理。
- 提交 0b7eb30（质量门）的中间态 lint 有 5 条前向引用警告（A21 先于拆卷），下一提交 4c538f1 后归零。

### 本次结论

V3.26 性能与质量改动放行：逐行审计证明无静默能力丢失；唯一真丢的一句（templates 索引头）已补回并合入 4c538f1。留待真实项目实测的项见 docs/history/01-v326.md「风险与遗留问题」。
