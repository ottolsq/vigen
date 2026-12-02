# 技术架构

## 一句话

一套 Markdown 规则库 + 模板 + 双实现校验器，由 agent 按 GATE 流程驱动；没有服务端，也没有构建产物。

## 组件

| 组件 | 职责 | 边界（不负责什么） | 代码位置 |
|---|---|---|---|
| `SKILL.md` | 触发条件、阶段总表与停点、意图路由、24 条硬规则（要点 + 指针）、规则归属表 | 不写规则全文，也不写逐阶段步骤 | 根目录 |
| `references/stage-*.md` | 六张阶段卡：每个阶段的「做什么 → 读什么 → 产出什么」 | 不写规则全文 | `references/` |
| `references/` | 规则的唯一「家」，38 份（26 条规则 + 6 张阶段卡 + 2 张提示词分卷 + 4 张运镜分卷） | 不放模板与脚本 | `references/` |
| `assets/` | 00–06 模板（按文档分卷 + 总索引）、评审表 | 不解释规则本身 | `assets/` |
| `scripts/check.py` | 机械校验 K1–K17 + opt-in A16–A21（权威实现） | 不改文件、不调 API | `scripts/` |
| `scripts/check.mjs` | 有 Python 时委托 `check.py`；否则跑子集 | 不实现 A16–A20 | `scripts/` |
| `scripts/pack.py` / `export.py` | 段任务包与冻结卡；交付快照 + 校验和 | 不判断内容质量、不代替审批 | `scripts/` |

## 数据流

```
用户创意 → SKILL.md 路由/停点 → 读当前阶段卡 → 读卡指向的 reference → 产出 00–06 Markdown → check.py 校验 → 修订
```

## 外部依赖

| 依赖 | 用途 | 不可用时的降级 |
|---|---|---|
| Python 3 | 权威校验（`check.py` / `pack.py` / `export.py`） | `check.mjs` 退化为 K1–K17 子集 |
| Node.js | 无 Python 时的校验入口 | 只能用 Python |
| Git Bash（Windows） | 执行 `selftest.sh` | 手动逐项跑测试 |

## 已知边界

- 只读项目 Markdown：不调用生成 API、不修改文件
- `tests/` 是本地归档、不入库；回归靠在真实项目上对照
- 模型能力按 2026-11 登记，平台更新后会过期
- 平台商业层（赛道 / 集数 / 付费墙）是规划参考，不是官方规则

## 演进方向

规则继续保持「单一事实源 + 指针」；触发时只装载 SKILL.md（约 34KB）与当阶段卡，其余按需。下一步候选：把 `prompt-rules.md`（126KB）按「图片 / 视频 / 校验」拆卷，进一步降低单阶段读取量。
