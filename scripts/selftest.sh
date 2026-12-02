#!/usr/bin/env bash
# vigen 自检入口（V3.24）：文档 lint + 核心门 fixture + Node 委托/子集边界。
# 用法：bash scripts/selftest.sh   （在仓库根目录或任意目录运行均可）
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
PASS=0
FAIL=0

ok() { PASS=$((PASS + 1)); }
bad() { FAIL=$((FAIL + 1)); echo "FAIL: $1"; shift; for line in "$@"; do echo "  $line"; done; }

# ---------- 1. 文档 lint ----------
if python -I "$ROOT/scripts/lint_docs.py" > "$TMP/lint.txt" 2>&1; then
  ok
else
  bad "lint_docs" "$(cat "$TMP/lint.txt")"
fi

# ---------- 2. fixture：A19 正例 + K14 正例 ----------
mkdir -p "$TMP/fix"
cat > "$TMP/fix/01_方案与剧本.md" <<'EOF'
# t
## 整体方案
| 项 | 值 |
| --- | --- |
| 总时长 | 31.5s（预算口径） |
| 时长模式 | 上限档（≤31.5s） |
| 实际时间轴合计 | 30s |
| 时长容差 | ±15% |
| 节拍制 | on |

## 场次节拍表
| 场次 | 节拍号 | 类型 | 内容摘要 | 台词字数 | 估算秒 | 认领镜号 | 标记 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | B1 | 动作 | x | 0 | 10 | 镜S1 | 【钩子】 |
| 1 | B2 | 动作 | y | 0 | 10 | 镜S1 | — |
| 1 | B3 | 动作 | z | 0 | 10 | 镜S1 | 【悬念】 |

## 分镜总览表
| 镜号 | 运镜 | 生成时长 | 内容摘要 | 认领节拍 |
| --- | --- | --- | --- | --- |
| S1 | 固定 | 35s | x | B1-B3 |

## 时长预算
| 项 | 值 |
| --- | --- |
| 预计总时长 | 30s |
EOF
cat > "$TMP/fix/02_锚定表.md" <<'EOF'
# t
## 场景锚定表
### 山道（SC01）
#### 母版事实清单（SC01-9x16）
| 事实 | 冻结值（逐字） | 允许变体（ / 分隔） | 适用文件 | 母版事实标记 |
| --- | --- | --- | --- | --- |
| 机位高度 | 约7米高 | 7m / about 7 meters up | 04 | [MASTER:SC01-9x16] |
EOF
cat > "$TMP/fix/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-10s，生成10s）
```text
母版事实标记：[MASTER:SC01-9x16]
机位约7米高。
```
EOF
if python "$ROOT/scripts/check.py" "$TMP/fix" --gate K14,A19 --partial > "$TMP/gate.txt" 2>&1; then
  ok
else
  bad "K14/A19 fixture" "$(tail -3 "$TMP/gate.txt")"
fi

# ---------- 3. A20（原 K18）fixture ----------
mkdir -p "$TMP/k18"
cat > "$TMP/k18/01_方案与剧本.md" <<'EOF'
# t
## 整体方案
| 项 | 值 |
| --- | --- |
| 节拍制 | off |
EOF
cat > "$TMP/k18/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
动作锁：握着梢棒→挥动梢棒→收起梢棒
道具锁：梢棒｜完整｜右手｜共1件｜入画
0.0s–1.0s
武松握着梢棒。
1.0s–3.0s
武松挥动梢棒。
3.0s–5.0s
武松收起梢棒。
```
EOF
if python "$ROOT/scripts/check.py" "$TMP/k18" --gate A20 --partial > "$TMP/a20.txt" 2>&1; then
  ok
else
  bad "A20 fixture" "$(tail -3 "$TMP/a20.txt")"
fi

# ---------- 3b. A20 打斗段诊断（V3.26：抽象频率 / 中景90°侧拍） ----------
mkdir -p "$TMP/k18bad"
cat > "$TMP/k18bad/01_方案与剧本.md" <<'EOF'
# t
## 整体方案
| 项 | 值 |
| --- | --- |
| 节拍制 | off |
EOF
cat > "$TMP/k18bad/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
打斗段：是（交手账 R1）
动作锁：出拳→格挡→踢腿
道具锁：棍｜完整｜右手｜共1件｜入画
0.0s–2.0s
中景·侧面90°平视·跟拍跟镜，武松握着棍出拳，每秒攻击3次。
2.0s–5.0s
武松格挡后踢腿，棍仍在右手。
```
EOF
if python "$ROOT/scripts/check.py" "$TMP/k18bad" --gate A20 --partial > "$TMP/a20bad.txt" 2>&1; then
  bad "A20 打斗诊断 fixture 应失败" "$(tail -3 "$TMP/a20bad.txt")"
elif grep -q "抽象频率" "$TMP/a20bad.txt" && grep -q "90° 侧面正拍" "$TMP/a20bad.txt"; then
  ok
else
  bad "A20 打斗诊断未同时报两条" "$(tail -5 "$TMP/a20bad.txt")"
fi

# ---------- 3b2. A21 可拍摄性（V3.26：心理/比喻/旁白 词表） ----------
mkdir -p "$TMP/a21good" "$TMP/a21bad" "$TMP/a21soft" "$TMP/a21lock" "$TMP/a21lock2" "$TMP/a21lock3"
for d in a21good a21bad a21soft a21lock a21lock2 a21lock3; do
  cat > "$TMP/$d/01_方案与剧本.md" <<'EOF'
# t
## 整体方案
| 项 | 值 |
| --- | --- |
| 节拍制 | off |
EOF
done
cat > "$TMP/a21good/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
0.0s–2.0s
他把盖章页翻过去，只递出没签名的一面。
2.0s–5.0s
手在半空停 0.5 秒才落下。
```
EOF
cat > "$TMP/a21bad/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
0.0s–2.0s
他心里一沉，仿佛整个世界都安静下来。
2.0s–5.0s
他意识到自己不该多说。
```
EOF
cat > "$TMP/a21soft/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
0.0s–2.0s
门缝里透出一线光，仿佛有人在门外站了一会儿。
2.0s–5.0s
光移开了。
```
EOF
if python "$ROOT/scripts/check.py" "$TMP/a21good" --gate A21 --partial > "$TMP/a21good.txt" 2>&1; then
  ok
else
  bad "A21 可拍摄 fixture 应通过" "$(tail -3 "$TMP/a21good.txt")"
fi
if python "$ROOT/scripts/check.py" "$TMP/a21bad" --gate A21 --partial > "$TMP/a21bad.txt" 2>&1; then
  bad "A21 小说化 fixture 应失败" "$(tail -3 "$TMP/a21bad.txt")"
elif grep -q "心理/内省" "$TMP/a21bad.txt" && grep -q "整段重写" "$TMP/a21bad.txt"; then
  ok
else
  bad "A21 未按整段重写报出" "$(tail -5 "$TMP/a21bad.txt")"
fi
if python "$ROOT/scripts/check.py" "$TMP/a21soft" --gate A21 --partial > "$TMP/a21soft.txt" 2>&1 \
   && grep -q "建议：" "$TMP/a21soft.txt"; then
  ok
else
  bad "A21 单个词应只提醒不拦" "$(tail -5 "$TMP/a21soft.txt")"
fi
# 锁定清单不是正文：表演锁里的情绪弧线允许抽象词（0.14「弧线留在锁里」；审查反馈 2026-12-02）
cat > "$TMP/a21lock/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
【本段锁定清单】
表演锁：他心里一沉，仿佛丢了魂，命运要他开口。
0.0s–2.0s
他把盖章页翻过去，只递出没签名的一面。
2.0s–5.0s
手在半空停 0.5 秒才落下。
```
EOF
cat > "$TMP/a21lock2/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
PERFORMANCE LOCK
情绪弧线：从心里发虚到仿佛被命运按住，全程收着演。

0.0s–2.0s
他把盖章页翻过去，只递出没签名的一面。
2.0s–5.0s
手在半空停 0.5 秒才落下。
```
EOF
if python "$ROOT/scripts/check.py" "$TMP/a21lock" --gate A21 --partial > "$TMP/a21lock.txt" 2>&1; then
  ok
else
  bad "A21 不应扫中文锁定清单" "$(tail -4 "$TMP/a21lock.txt")"
fi
if python "$ROOT/scripts/check.py" "$TMP/a21lock2" --gate A21 --partial > "$TMP/a21lock2.txt" 2>&1; then
  ok
else
  bad "A21 不应扫 PERFORMANCE LOCK 块" "$(tail -4 "$TMP/a21lock2.txt")"
fi
# 无围栏提示词同样不扫锁（审查反馈第 2 轮：无围栏分支漏了锁过滤）
cat > "$TMP/a21lock3/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
【本段锁定清单】
表演锁：他心里一沉，仿佛丢了魂，命运要他开口。
0.0s–2.0s
他把盖章页翻过去，只递出没签名的一面。
2.0s–5.0s
手在半空停 0.5 秒才落下。
EOF
if python "$ROOT/scripts/check.py" "$TMP/a21lock3" --gate A21 --partial > "$TMP/a21lock3.txt" 2>&1; then
  ok
else
  bad "A21 无围栏也不应扫锁定清单" "$(tail -4 "$TMP/a21lock3.txt")"
fi

# ---------- 3c. K5 冲击帧/黑白闪纳入闪白家族（V3.26-D） ----------
mkdir -p "$TMP/k5bad" "$TMP/k5good"
for d in k5bad k5good; do
  cat > "$TMP/$d/01_方案与剧本.md" <<'EOF'
# t
## 情节点清单
| # | 情节点 | 覆盖镜号 |
| --- | --- | --- |
| 1 | 【峰】反击 | 镜头1 |
EOF
done
cat > "$TMP/k5bad/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
0.0s–2.0s
决定性一击命中，插入 1-2 帧冲击帧。
2.0s–5.0s
余波。
```
EOF
cat > "$TMP/k5good/04_视频提示词.md" <<'EOF'
# t
## 段落1（0-5s，生成5s）
```text
0.0s–2.0s
决定性一击命中，插入 1-2 帧冲击帧 ←峰值：情节点1。
2.0s–5.0s
余波。
```
EOF
if python "$ROOT/scripts/check.py" "$TMP/k5bad" --gate K5 --partial > "$TMP/k5bad.txt" 2>&1; then
  bad "K5 冲击帧无峰值标注应失败" "$(tail -3 "$TMP/k5bad.txt")"
elif grep -q "冲击帧" "$TMP/k5bad.txt"; then
  ok
else
  bad "K5 未把冲击帧纳入强调手段" "$(tail -5 "$TMP/k5bad.txt")"
fi
if python "$ROOT/scripts/check.py" "$TMP/k5good" --gate K5 --partial > "$TMP/k5good.txt" 2>&1; then
  ok
else
  bad "K5 冲击帧+峰值标注应通过" "$(tail -5 "$TMP/k5good.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/k5bad" --gate K5 --partial > "$TMP/k5bad-node.txt" 2>&1
if grep -q "冲击帧" "$TMP/k5bad-node.txt"; then
  ok
else
  bad "Node K5 未把冲击帧纳入强调手段" "$(tail -5 "$TMP/k5bad-node.txt")"
fi

# ---------- 4. Node 子集边界（强制本地） ----------
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/k18" --gate A20 --partial > "$TMP/node-a20.txt" 2>&1
if [ $? -eq 2 ] && grep -q "Node 子集不支持" "$TMP/node-a20.txt"; then
  ok
else
  bad "Node 子集应拒绝 A20" "$(cat "$TMP/node-a20.txt")"
fi

# ---------- 4b. 空门列表必须报用法错（不作为通过；审查反馈 2026-12-02） ----------
if python "$ROOT/scripts/check.py" "$TMP/fix" --partial --gate "," > "$TMP/empty-gate.txt" 2>&1; then
  bad "空门列表应 exit 2 而非报通过" "$(cat "$TMP/empty-gate.txt")"
else
  rc=$?
  if [ "$rc" -eq 2 ] && grep -q "门列表为空" "$TMP/empty-gate.txt"; then
    ok
  else
    bad "空门列表应 exit 2 并说明原因（实际 $rc）" "$(cat "$TMP/empty-gate.txt")"
  fi
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/fix" --partial --gate "," > "$TMP/empty-gate-node.txt" 2>&1
if [ $? -eq 2 ] && grep -q "门列表为空" "$TMP/empty-gate-node.txt"; then
  ok
else
  bad "Node 空门列表应 exit 2" "$(cat "$TMP/empty-gate-node.txt")"
fi
# 显式空值 --gate= 也必须拒绝（审查反馈第 2 轮：空串被当成未传参跑了默认门）
if python "$ROOT/scripts/check.py" "$TMP/fix" --partial --gate= > "$TMP/empty-gate-eq.txt" 2>&1; then
  bad "--gate= 应 exit 2 而非跑默认门" "$(tail -3 "$TMP/empty-gate-eq.txt")"
else
  rc=$?
  if [ "$rc" -eq 2 ] && grep -q "门列表为空" "$TMP/empty-gate-eq.txt"; then
    ok
  else
    bad "--gate= 应 exit 2 并说明原因（实际 $rc）" "$(cat "$TMP/empty-gate-eq.txt")"
  fi
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/fix" --partial --gate= > "$TMP/empty-gate-eq-node.txt" 2>&1
if [ $? -eq 2 ] && grep -q "门列表为空" "$TMP/empty-gate-eq-node.txt"; then
  ok
else
  bad "Node --gate= 应 exit 2" "$(cat "$TMP/empty-gate-eq-node.txt")"
fi

# ---------- 5. 委托模式与 Python 一致 ----------
if python "$ROOT/scripts/check.py" "$TMP/fix" --gate K14,A19 --partial > "$TMP/py.txt" 2>&1; then :; fi
if node "$ROOT/scripts/check.mjs" "$TMP/fix" --gate K14,A19 --partial > "$TMP/nd.txt" 2>&1; then :; fi
if diff --strip-trailing-cr "$TMP/py.txt" "$TMP/nd.txt" > /dev/null; then
  ok
else
  bad "委托模式与 Python 输出不一致" "$(diff --strip-trailing-cr "$TMP/py.txt" "$TMP/nd.txt" | head -5)"
fi

# ---------- 6. batch-list ----------
if python "$ROOT/scripts/check.py" --batch-list | grep -q "milestone"; then
  ok
else
  bad "batch-list 缺 milestone"
fi

if python - "$ROOT/scripts" "$TMP" > "$TMP/export.txt" 2>&1 <<'PY'
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import export

parent = Path(sys.argv[2]) / "export-guard"
project = parent / "group" / "project"
project.mkdir(parents=True)
source = project / "01_fixture.md"
source.write_bytes(b"# Source fixture\n")
with patch.object(export.shutil, "rmtree", side_effect=AssertionError("export attempted recursive deletion")):
    for ancestor in (project.parent, parent):
        code = export.main(["export.py", str(project), "--out", str(ancestor), "--overwrite"])
        assert code == 2, f"expected rejection for {ancestor}, got {code}"
        assert source.read_bytes() == b"# Source fixture\n"

destination = project.parent / "delivery"
code = export.main(["export.py", str(project), "--out", str(destination)])
assert code == 0, f"expected sibling export to succeed, got {code}"
assert (destination / source.name).read_bytes() == source.read_bytes()
assert (destination / "manifest.json").is_file()
PY
then
  ok
else
  bad "export ancestor guard" "$(cat "$TMP/export.txt")"
fi

if python - "$ROOT/scripts" "$TMP" > "$TMP/export-episode.txt" 2>&1 <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import export

base = Path(sys.argv[2]) / "export-episodes"
project = base / "project"
shared = "00_series.md"
by_episode = {
    episode: {f"{container}{episode}/01_script.md" for container in ("剧集/", "episodes/", "")}
    for episode in ("EP001", "EP002", "EP003")
}
all_paths = {shared}.union(*by_episode.values())
for relative in all_paths:
    source = project / relative
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(b"# Series fixture\n")

for label, chosen in (("single", ["EP001"]), ("multiple", ["EP001", "EP003"]), ("all", [])):
    destination = base / label
    args = ["export.py", str(project), "--out", str(destination)]
    for episode in chosen:
        args.extend(["--episode", episode])
    code = export.main(args)
    assert code == 0, f"{label}: export returned {code}"
    expected = {shared}.union(*(by_episode[episode] for episode in chosen)) if chosen else all_paths
    copied = {file.relative_to(destination).as_posix() for file in destination.rglob("*.md")}
    assert copied == expected, f"{label}: unexpected {sorted(copied - expected)}, missing {sorted(expected - copied)}"
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert {item["path"] for item in manifest["files"]} == expected
PY
then
  ok
else
  bad "export episode filter" "$(cat "$TMP/export-episode.txt")"
fi

# 轻量模式别名与变体必须进交付包（审查反馈 2026-12-02：只导出了 01）
if python - "$ROOT/scripts" "$TMP" > "$TMP/export-light.txt" 2>&1 <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import export

base = Path(sys.argv[2]) / "export-light"
project = base / "project"
project.mkdir(parents=True)
names = ["01_方案与剧本.md", "图片生成提示词.md", "视频生成提示词.md", "视频生成提示词_9x16.md"]
for name in names:
    (project / name).write_bytes(b"# Light fixture\n")
destination = base / "delivery"
code = export.main(["export.py", str(project), "--out", str(destination)])
assert code == 0, f"light export returned {code}"
manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
paths = {item["path"] for item in manifest["files"]}
assert paths == set(names), f"missing {sorted(set(names) - paths)}, extra {sorted(paths - set(names))}"
PY
then
  ok
else
  bad "export light aliases" "$(cat "$TMP/export-light.txt")"
fi

if python - "$ROOT/scripts" "$TMP" > "$TMP/export-overwrite.txt" 2>&1 <<'PY'
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import export

base = Path(sys.argv[2]).resolve() / "export-overwrite"
project = base / "project"
project.mkdir(parents=True)
source = project / "01_fixture.md"
source.write_bytes(b"# Initial fixture\n")

def run(out, *flags):
    return export.main(["export.py", str(project), "--out", str(out), *flags])

foreign = base / "foreign"
foreign.mkdir()
(foreign / "notes.md").write_bytes(b"# Keep these notes\n")
mixed = base / "mixed"
assert run(mixed) == 0
(mixed / "notes.md").write_bytes(b"# Keep these notes\n")
empty = base / "empty"
empty.mkdir()

with patch.object(export.shutil, "rmtree", side_effect=AssertionError("unexpected recursive deletion")):
    for unsafe in (foreign, mixed):
        assert run(unsafe, "--overwrite") == 2
        assert (unsafe / "notes.md").read_bytes() == b"# Keep these notes\n"
    assert run(empty, "--overwrite") == 0

snapshot = base / "snapshot"
assert run(snapshot) == 0
source.write_bytes(b"# Updated fixture\n")
remove = export.shutil.rmtree

def remove_snapshot(path, ignore_errors=False):
    # 只允许清理快照本身或本次独占的随机备份名（审查反馈第 3 轮：撞名目录不可删）
    assert path == snapshot.resolve() or path.name.startswith(".snapshot.bak-"), path
    remove(path)

with patch.object(export.shutil, "rmtree", side_effect=remove_snapshot):
    assert run(snapshot, "--overwrite") == 0
assert (snapshot / source.name).read_bytes() == source.read_bytes()
assert not list(snapshot.parent.glob(".snapshot.bak-*"))
assert not list(snapshot.parent.glob(".snapshot.staging-*"))

# 复制中断必须保留旧快照：先写 staging、成功才换位（审查反馈 2026-12-02）
source.write_bytes(b"# Interrupted update\n")
with patch.object(export.shutil, "copy2", side_effect=OSError("copy failed")):
    assert run(snapshot, "--overwrite") == 2
assert (snapshot / source.name).read_bytes() == b"# Updated fixture\n"
assert json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))["files"][0]["path"] == "01_fixture.md"
assert not list(snapshot.parent.glob(".snapshot.staging-*"))

# 换位失败必须自动恢复旧快照（审查反馈第 2 轮：删旧后再换位会丢旧档）
source.write_bytes(b"# Swap failure update\n")
real_replace = export.os.replace
state = {"failed": False}

def failing_replace(src, dst):
    if dst == snapshot.resolve() and not state["failed"]:
        state["failed"] = True
        raise PermissionError("target locked")
    return real_replace(src, dst)

with patch.object(export.os, "replace", side_effect=failing_replace):
    assert run(snapshot, "--overwrite") == 2
assert (snapshot / source.name).read_bytes() == b"# Updated fixture\n"
assert (snapshot / "manifest.json").is_file()
assert not list(snapshot.parent.glob(".snapshot.bak-*"))
assert not list(snapshot.parent.glob(".snapshot.staging-*"))
PY
then
  ok
else
  bad "export protects non-snapshot directories" "$(cat "$TMP/export-overwrite.txt")"
fi

# 撞名安全：staging/备份随机命名，绝不清理既有目录（审查反馈第 3 轮：可删源项目）
if python - "$ROOT/scripts" "$TMP" > "$TMP/export-collide.txt" 2>&1 <<'PY'
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import export

base = Path(sys.argv[2]) / "export-collide"
project = base / ".fresh.staging"   # 源项目名撞上旧版 staging 命名规则
project.mkdir(parents=True)
source = project / "01_fixture.md"
source.write_bytes(b"# Source survives\n")
outsider = base / ".fresh.bak-00000000"   # 预先存在的无关目录
outsider.mkdir()
keep = outsider / "keep.txt"
keep.write_bytes(b"# Keep these notes\n")
out = base / "fresh"
real_rmtree = export.shutil.rmtree

def safe_rmtree(path, ignore_errors=False):
    # 只允许清理本次运行随机生成的备份名；其余一律拦截
    assert path.name.startswith(".fresh.bak-") and path.name != ".fresh.bak-00000000", path
    return real_rmtree(path, ignore_errors=True)

with patch.object(export.shutil, "rmtree", side_effect=safe_rmtree):
    assert export.main(["export.py", str(project), "--out", str(out)]) == 0
    assert export.main(["export.py", str(project), "--out", str(out), "--overwrite"]) == 0
assert source.read_bytes() == b"# Source survives\n"
assert keep.read_bytes() == b"# Keep these notes\n"
assert {p.name for p in base.glob(".fresh.bak-*")} == {".fresh.bak-00000000"}
assert not list(base.glob(".fresh.staging-*"))
PY
then
  ok
else
  bad "export staging collision safety" "$(cat "$TMP/export-collide.txt")"
fi

mkdir -p "$TMP/offline-project"
cat > "$TMP/offline-project/01_方案与剧本.md" <<'EOF'
# 雨棚下的信
## 整体方案
| 项 | 值 |
| --- | --- |
| 叙事形态 | 电影化 |
| 节拍制 | on |
| 总时长 | 8s |
| 实际时间轴合计 | 8s |

## 分场剧本
### 第1场 · 站台雨棚 · 日
林青把湿信放到雨棚内侧的长椅上。
林青：信还没干。
雨水沿信纸折痕洇开，露出蓝色门牌号。

## 场次节拍表
| 场次 | 节拍号 | 类型 | 内容摘要 | 台词字数 | 估算秒 | 认领镜号 | 标记 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | B1 | 动作 | 将湿信放到长椅 | 0 | 2 | 镜S1 | 【钩子】 |
| 1 | B2 | 台词 | 提醒信纸仍湿 | 5 | 2 | 镜S1 | — |
| 1 | B3 | 动作 | 折痕洇开，出现门牌号 | 0 | 4 | 镜S2 | 【悬念】 |

## 时长预算
| 项 | 值 |
| --- | --- |
| 台词秒数 | 2s |
| 动作秒数 | 6s |
| 预计总时长 | 8s |

## 情节点清单
| # | 情节点 | 覆盖镜号 | 状态 |
| --- | --- | --- | --- |
| 1 | 林青在雨棚放下湿信并提醒 | 镜S1 | ✓ |
| 2 | 【峰】湿信折痕出现蓝色门牌号 | 镜S2 | ✓ |

## 分镜总览表
| 镜号 | 生成时长 | 运镜 | 运镜动机 | 认领节拍 |
| --- | --- | --- | --- | --- |
| S1 | 4s | 固定 | alignment(R7)：保留人物与长椅的相对位置 | B1,B2 |
| S2 | 4s | 短促推近 | pressure(R3)：让注意力落在信纸的蓝色门牌号上 | B3 |
EOF
cat > "$TMP/offline-project/02_锚定表.md" <<'EOF'
# 锚定表
## 目标模型
| 用途 | 模型 | 生成时长 |
| --- | --- | --- |
| 视频 | 离线测试模型 | 4s–12s |

## 角色锚定表
### 林青
| 项 | 值 |
| --- | --- |
| 锚定短语（中文） | 林青，齐耳黑发，灰蓝雨衣 |

## 色彩基调
| 角色 | 色号 | 落点 |
| --- | --- | --- |
| 环境底色 | #697A87 | 雨后站台 |
EOF
cat > "$TMP/offline-project/03_图片提示词.md" <<'EOF'
# 图片提示词
## 镜头S1 · 起点图
```
林青，齐耳黑发，灰蓝雨衣。雨棚内侧的木长椅在画面右下；窗外雨后站台落在 #697A87。平视中景，50mm，棚外漫射日光，椅面有细小水滴。
```
EOF
cat > "$TMP/offline-project/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0–8s，生成 8s）
```
SCENE CONTEXT
雨后站台，雨棚内从人物到长椅的距离约半米。林青，齐耳黑发，灰蓝雨衣。
ACTIVE REFERENCES
无；本段使用文字锚定。
CONTINUITY RULE
只有一封湿信，始终留在长椅内侧。
FORMAT
8 秒，横画幅，普通话，无字幕。
色调：#697A87 落在雨后站台。
CAMERA / EDITING
从人物中景硬切到信纸特写。
0.0s–4.0s｜镜头S1｜放信
平视固定机位，50mm，雨棚支架随风微振。林青将湿信放在长椅内侧，说：“信还没干。”信纸贴在椅面上。
4.0s–8.0s｜镜头S2｜墨迹现形
俯拍特写，85mm。雨滴在椅面形成小圈涟漪，蓝色墨迹沿折痕散开。短促推近，停在蓝色门牌号上。←峰值：情节点2
ENDING FRAME
蓝色门牌号位于画面中央，信纸仍贴着椅面。
PERFORMANCE LOCK
林青说完即停，不再补充。
FACE LOCK
保留林青的发型和面部轮廓。
AUDIO
只留林青的单句对白。没有第二种声音，也没有任何持续声底。
LIGHTING
雨棚外的漫射日光保持不变。
NO
不要字幕，不新增人物。
```
EOF
cat > "$TMP/offline-project/05_语音台词表.md" <<'EOF'
# 语音台词表
| # | 镜号/段落 | 角色 | 台词原文 | 朗读时长 | 所在镜头时长 |
| --- | --- | --- | --- | --- | --- |
| 1 | 镜S1 / 段1 | 林青 | 信还没干。 | 2s | 4s |
EOF

if python "$ROOT/scripts/check.py" "$TMP/offline-project" > "$TMP/offline.txt" 2>&1 &&
   python "$ROOT/scripts/export.py" "$TMP/offline-project" --out "$TMP/offline-delivery" --no-media >> "$TMP/offline.txt" 2>&1 &&
   python - "$TMP/offline-project" "$TMP/offline-delivery" >> "$TMP/offline.txt" 2>&1 <<'PY'
import hashlib
import json
import sys
from pathlib import Path

project, delivery = map(Path, sys.argv[1:])
source_names = {path.name for path in project.glob("*.md")}
expected = source_names | {"manifest.json", "checksums.sha256"}
assert len(source_names) == 5
assert {path.name for path in delivery.iterdir()} == expected
manifest = json.loads((delivery / "manifest.json").read_text(encoding="utf-8"))
assert manifest["asserts_approval"] is False
assert {entry["path"] for entry in manifest["files"]} == source_names
checksums = set((delivery / "checksums.sha256").read_text(encoding="utf-8").splitlines())
expected_checksums = set()
for entry in manifest["files"]:
    name = entry["path"]
    data = (delivery / name).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    assert data == (project / name).read_bytes()
    assert entry["sha256"] == digest and entry["size"] == len(data)
    expected_checksums.add(f"{digest}  {name}")
assert checksums == expected_checksums
PY
then
  ok
else
  bad "offline full-project check and export" "$(cat "$TMP/offline.txt")"
fi

# ---------- K8/K12：语言标签不改变提示词覆盖 ----------
mkdir -p "$TMP/fence-ok" "$TMP/fence-bad" "$TMP/fence-open" "$TMP/fence-single"
fence_doc='04_视频提示词.md'
sed '0,/^```$/s//```text/' "$TMP/offline-project/$fence_doc" > "$TMP/fence-ok/$fence_doc"
cp "$TMP/offline-project/$fence_doc" "$TMP/fence-bad/$fence_doc"
printf '\n## 段落2（8–16s，生成 8s）\n' >> "$TMP/fence-bad/$fence_doc"
sed -n '/^SCENE CONTEXT$/,$p' "$TMP/offline-project/$fence_doc" |
  sed '/^ENDING FRAME$/d;s/林青将湿信/她将湿信/' |
  { printf '%s\n' '```text'; cat; } >> "$TMP/fence-bad/$fence_doc"
sed '$d' "$TMP/fence-ok/$fence_doc" > "$TMP/fence-open/$fence_doc"
printf '%s\n' '# 分镜' '骨架 B 理由：一镜到底张力' > "$TMP/fence-single/01_方案与剧本.md"
printf '%s\n' '## 镜头S1（生成 8s）' '```text' '林青将湿信放到长椅上。' '```' > "$TMP/fence-single/$fence_doc"

for runtime in python node; do
  if [ "$runtime" = python ]; then
    checker=(python "$ROOT/scripts/check.py")
  else
    checker=(env VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs")
  fi
  if "${checker[@]}" "$TMP/fence-ok" --gate K8,K12 --partial > "$TMP/fence-ok.txt" 2>&1; then
    ok
  else
    bad "$runtime: valid tagged fence" "$(cat "$TMP/fence-ok.txt")"
  fi
  "${checker[@]}" "$TMP/fence-bad" --gate K8,K12 --partial > "$TMP/fence-bad.txt" 2>&1
  rc=$?
  if [ "$rc" -eq 1 ] && grep -q '\[K8\].*缺节：ENDING FRAME' "$TMP/fence-bad.txt" &&
     grep -q '\[K12\].*人物指代用了「她」' "$TMP/fence-bad.txt"; then
    ok
  else
    bad "$runtime: tagged block must not disappear behind a valid block (exit $rc)" "$(cat "$TMP/fence-bad.txt")"
  fi
  "${checker[@]}" "$TMP/fence-open" --gate K8,K12 --partial > "$TMP/fence-open.txt" 2>&1
  rc=$?
  if [ "$rc" -eq 1 ] && grep -q '\[K8\].*围栏未闭合' "$TMP/fence-open.txt" &&
     grep -q '\[K12\].*围栏未闭合' "$TMP/fence-open.txt"; then
    ok
  else
    bad "$runtime: unclosed prompt fence (exit $rc)" "$(cat "$TMP/fence-open.txt")"
  fi
  if "${checker[@]}" "$TMP/fence-single" --gate K8,K12 --partial > "$TMP/fence-single.txt" 2>&1; then
    ok
  else
    bad "$runtime: skeleton B requires no skeleton A" "$(cat "$TMP/fence-single.txt")"
  fi
done

# ---------- K9：剧本阶段允许先登记情节点，进入分镜后才核对覆盖 ----------
plot_doc='01_方案与剧本.md'
for fixture in script-only plot-draft story-empty plot-uncovered prompts-only plot-covered; do
  mkdir -p "$TMP/k9-$fixture"
  cat > "$TMP/k9-$fixture/$plot_doc" <<'EOF'
# 剧本
## 场次节拍表
| 节拍号 | 内容摘要 | 认领镜号 |
| --- | --- | --- |
| B1 | 林青把信放到长椅上 | |
EOF
done
for fixture in plot-draft story-empty plot-uncovered plot-covered; do
  cat >> "$TMP/k9-$fixture/$plot_doc" <<'EOF'

## 情节点清单
| 情节点 | 覆盖镜号 | 状态 |
| --- | --- | --- |
EOF
  if [ "$fixture" = plot-covered ]; then
    printf '%s\n' '| 林青交出信 | 镜S1 | ✓ |' >> "$TMP/k9-$fixture/$plot_doc"
  else
    printf '%s\n' '| 林青交出信 | | 待定稿 |' >> "$TMP/k9-$fixture/$plot_doc"
  fi
done
for fixture in story-empty plot-uncovered plot-covered; do
  printf '%s\n' '' '## 分镜总览表' '| 镜号 | 运镜 |' '| --- | --- |' >> "$TMP/k9-$fixture/$plot_doc"
  if [ "$fixture" != story-empty ]; then
    printf '%s\n' '| S1 | 固定 |' >> "$TMP/k9-$fixture/$plot_doc"
  fi
done
printf '# 图片提示词\n' > "$TMP/k9-prompts-only/03_图片提示词.md"

for runtime in python node; do
  if [ "$runtime" = python ]; then
    checker=(python "$ROOT/scripts/check.py")
  else
    checker=(env VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs")
  fi
  for fixture in script-only plot-draft plot-covered; do
    if "${checker[@]}" "$TMP/k9-$fixture" --gate K9 --partial > "$TMP/k9.txt" 2>&1; then
      ok
    else
      bad "$runtime: K9 $fixture should pass" "$(cat "$TMP/k9.txt")"
    fi
  done
  for fixture in story-empty plot-uncovered prompts-only plot-draft; do
    mode=(--partial)
    diagnostic='覆盖镜号列为空'
    if [ "$fixture" = prompts-only ]; then diagnostic='未解析到情节点清单'; fi
    if [ "$fixture" = plot-draft ]; then mode=(); fi
    "${checker[@]}" "$TMP/k9-$fixture" --gate K9 "${mode[@]}" > "$TMP/k9.txt" 2>&1
    rc=$?
    if [ "$rc" -eq 1 ] && grep -q "\[K9\].*$diagnostic" "$TMP/k9.txt"; then
      ok
    else
      bad "$runtime: K9 $fixture should preserve coverage check (exit $rc)" "$(cat "$TMP/k9.txt")"
    fi
  done
done

# ---------- K14：闭合短片收束、续接悬念、旧稿兼容 ----------
for fixture in closed closed-early closed-no-ending continue continue-early legacy legacy-no-ending; do
  mkdir -p "$TMP/k14-$fixture"
  mode=''
  middle='—'
  ending='【余韵】'
  case "$fixture" in
    closed*) mode='| 结尾模式 | 闭合 |' ;;
    continue*) mode='| 结尾模式 | 续接 |' ;;
  esac
  case "$fixture" in
    closed-early) middle='【收束】'; ending='—' ;;
    closed-no-ending) ending='—' ;;
    continue-early) middle='【悬念】'; ending='—' ;;
    legacy) ending='【悬念】' ;;
  esac
  cat > "$TMP/k14-$fixture/01_方案与剧本.md" <<EOF
# 短片
## 整体方案
| 项 | 值 |
| --- | --- |
| 节拍制 | on |
| 总时长 | 9s |
$mode

## 场次节拍表
| 节拍号 | 类型 | 台词字数 | 估算秒 | 认领镜号 | 标记 |
| --- | --- | --- | --- | --- | --- |
| B1 | 动作 | 0 | 3 | | 【钩子】 |
| B2 | 动作 | 0 | 3 | | $middle |
| B3 | 动作 | 0 | 3 | | $ending |

## 时长预算
| 项 | 值 |
| --- | --- |
| 预计总时长 | 9s |
EOF
done

for runtime in python node; do
  if [ "$runtime" = python ]; then
    checker=(python "$ROOT/scripts/check.py")
  else
    checker=(env VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs")
  fi
  for fixture in closed closed-early closed-no-ending continue continue-early legacy legacy-no-ending; do
    expected=''
    case "$fixture" in
      closed-early) expected='须在末拍' ;;
      closed-no-ending) expected='须恰好一个【收束】或【余韵】' ;;
      continue|legacy-no-ending) expected='须恰好一个【悬念】' ;;
      continue-early) expected='须在末拍' ;;
    esac
    "${checker[@]}" "$TMP/k14-$fixture" --gate K14 --partial > "$TMP/k14.txt" 2>&1
    rc=$?
    if { [ -z "$expected" ] && [ "$rc" -eq 0 ]; } ||
       { [ -n "$expected" ] && [ "$rc" -eq 1 ] && grep -q "\[K14\].*$expected" "$TMP/k14.txt"; }; then
      ok
    else
      bad "$runtime: K14 $fixture (exit $rc)" "$(cat "$TMP/k14.txt")"
    fi
  done
done

# ---------- K1/K17：Seedance 原生台词、旧引号与静默段 ----------
dialogue_fixtures=(native changed quoted metadata metadata-changed single-quoted single-quoted-changed silent h3ir h3ir-changed)
for fixture in "${dialogue_fixtures[@]}"; do
  mkdir -p "$TMP/dialogue-$fixture"
  cat > "$TMP/dialogue-$fixture/01_方案与剧本.md" <<'EOF'
# 剧本
## 人物表
- 周姐：值班员

## 分场剧本
周姐：空袋搁这儿就行。
周姐：
"她刚才说：「搁这儿」。"
EOF
  case "$fixture" in
    native) line='周姐（中文，平声）轻扣「空袋」，以中文同期声说{空袋搁这儿就行。} 随后低声说道：{她刚才说：「搁这儿」。}' ;;
    changed) line='道具入画 → 周姐（中文，平声）以中文同期声说{空袋拿回去吧。}' ;;
    quoted) line='周姐（平声）：「空袋搁这儿就行。」' ;;
    metadata) line='周姐（中文，平声）：{她刚才说：「搁这儿」。}' ;;
    metadata-changed) line='周姐说{空袋搁这儿就行。} 随后，周姐（中文，平声）：{空袋拿回去吧。}' ;;
    single-quoted) line="周姐（中文，平声）说:'空袋搁这儿就行。'" ;;
    single-quoted-changed) line="周姐说{空袋搁这儿就行。} 随后，周姐（中文，平声）说:'空袋拿回去吧。'" ;;
    silent) line='用 {{ref 1}} 锁定木柜；{道具}留在原位；转写模板示例说{{ref 2}}。周姐（中文，平声）：{{ref 3}}。构图（近景）：{道具}。' ;;
    h3ir) line='<Subject 1> (S1) speaks softly, <d>[Chinese] 空袋搁这儿就行。</d> 随后 <Subject 1> (S1) adds, <d>[Chinese] 她刚才说：「搁这儿」。</d>' ;;
    h3ir-changed) line='<Subject 1> (S1) speaks softly, <d>[Chinese] 空袋拿回去吧。</d>' ;;
  esac
  cat > "$TMP/dialogue-$fixture/04_视频提示词.md" <<EOF
# 视频提示词
## 段1
CONTINUITY RULE
参照原样说{这是技术段的示例。}
0s–8s｜镜头S1 $line
EOF
done

for runtime in python node; do
  if [ "$runtime" = python ]; then
    checker=(python "$ROOT/scripts/check.py")
  else
    checker=(env VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs")
  fi
  for fixture in "${dialogue_fixtures[@]}"; do
    gates=K1,K17
    if [ "$fixture" = silent ]; then gates=K17; fi
    "${checker[@]}" "$TMP/dialogue-$fixture" --gate "$gates" --partial > "$TMP/dialogue.txt" 2>&1
    rc=$?
    if { [[ "$fixture" =~ ^(native|quoted|metadata|single-quoted|h3ir)$ ]] && [ "$rc" -eq 0 ] && ! grep -q '\[K[0-9]' "$TMP/dialogue.txt"; } ||
       { [[ "$fixture" == *changed ]] && [ "$rc" -eq 1 ] && grep -q '\[K1\].*台词与01定稿不一致.*空袋拿回去吧' "$TMP/dialogue.txt" && ! grep -q '\[K17\]' "$TMP/dialogue.txt"; } ||
       { [ "$fixture" = silent ] && [ "$rc" -eq 1 ] && grep -q '\[K17\].*无台词段缺' "$TMP/dialogue.txt"; }; then
      ok
    else
      bad "$runtime: K1/K17 $fixture (exit $rc)" "$(cat "$TMP/dialogue.txt")"
    fi
  done
done

# ---------- H3 官方 Context-IR：K1/K8/K17/A21 接受结构化格式（V3.26 H3 一律官方格式） ----------
mkdir -p "$TMP/h3ir"
cat > "$TMP/h3ir/01_方案与剧本.md" <<'EOF'
# 剧本
## 人物表
- 周姐：值班员

## 分场剧本
周姐：仿佛没这回事。
EOF
cat > "$TMP/h3ir/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
subject_definitions:
- <Picture 1> (from Shot 1)：首帧图——锁定开镜构图。

summary: ref2va 任务——图生视频，本段 5s。

integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位。周姐把空袋搁在台上；身后帘子在风里轻晃，光柱里尘埃漂浮；固定机位保持机体微振。
<Subject 1> (S1) speaks softly, <d>[Chinese] 仿佛没这回事。</d>

overall_soundscape: 只留纸袋摩擦声。没有第二种声音，也没有任何持续声底。
non_diegetic_music: N/A
retention_analysis:
- <Picture 1>：fully_preserved
```
EOF
python "$ROOT/scripts/check.py" "$TMP/h3ir" --gate K1,K7,K8,K17,A21 --partial > "$TMP/h3ir.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ] && ! grep -q '\[K[0-9]' "$TMP/h3ir.txt" && ! grep -q '\[A21\]' "$TMP/h3ir.txt"; then
  ok
else
  bad "H3 Context-IR 应通过 K1/K7/K8/K17/A21 (exit $rc)" "$(cat "$TMP/h3ir.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir" --gate K1,K7,K8,K17 --partial > "$TMP/h3ir-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ] && ! grep -q '\[K[0-9]' "$TMP/h3ir-node.txt"; then
  ok
else
  bad "Node H3 Context-IR 应通过 K1/K7/K8/K17 (exit $rc)" "$(cat "$TMP/h3ir-node.txt")"
fi

# H3-IR 负例：空 summary 不算骨架正文；overall_soundscape 缺收尾必拦（审查反馈）
mkdir -p "$TMP/h3ir-empty" "$TMP/h3ir-nosound" "$TMP/h3ir-emptyshot" "$TMP/h3ir-halfsound" \
         "$TMP/h3ir-shotinsound" "$TMP/h3ir-nocolon" "$TMP/h3ir-taildial" "$TMP/h3ir-tailextra" \
         "$TMP/h3ir-notefield" "$TMP/h3ir-4digits" "$TMP/h3ir-indent" "$TMP/h3ir-timeline" \
         "$TMP/h3ir-spacecolon" "$TMP/h3ir-k7sound" "$TMP/h3ir-k7indent" "$TMP/h3ir-cameralabel" \
         "$TMP/h3ir-notefield2" "$TMP/h3ir-spacefield" "$TMP/h3ir-k7sumlabel"
for d in h3ir-empty h3ir-nosound h3ir-emptyshot h3ir-halfsound h3ir-shotinsound h3ir-nocolon \
         h3ir-taildial h3ir-tailextra h3ir-notefield h3ir-4digits h3ir-indent h3ir-timeline \
         h3ir-spacecolon h3ir-k7sound h3ir-k7indent h3ir-cameralabel h3ir-notefield2 h3ir-spacefield \
         h3ir-k7sumlabel; do
  cp "$TMP/h3ir/01_方案与剧本.md" "$TMP/$d/01_方案与剧本.md"
done
cat > "$TMP/h3ir-empty/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
summary:
```
EOF
cat > "$TMP/h3ir-nosound/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。

overall_soundscape: 只留纸袋摩擦声。
non_diegetic_music: N/A
```
EOF
# 镜头行首没有正文：不能凭 [Shot 行] 冒充骨架正文（审查反馈）
cat > "$TMP/h3ir-emptyshot/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000
```
EOF
# 声音收尾只有半句：两个半句缺一不可（审查反馈）
cat > "$TMP/h3ir-halfsound/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。

overall_soundscape: 只留纸袋摩擦声。没有第二种声音。
non_diegetic_music: N/A
```
EOF
# [Shot] 行写在声音字段里：不能冒充镜头正文（审查反馈）
cat > "$TMP/h3ir-shotinsound/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
overall_soundscape: 只留纸袋摩擦声。没有第二种声音，也没有任何持续声底。
[Shot 1] At 00:00.000: 纸袋摩擦声。
```
EOF
# 官方样例的无冒号写法：时间码后直接接描述也是合法正文（审查反馈）
cat > "$TMP/h3ir-nocolon/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to the wide shot as the curtain sways.
overall_soundscape: 只留纸袋摩擦声。没有第二种声音，也没有任何持续声底。
non_diegetic_music: N/A
```
EOF
# 收尾句藏在台词里：不能替声音字段通过（审查反馈）
cat > "$TMP/h3ir-taildial/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。
<Subject 1> (S1) speaks softly, <d>[Chinese] 没有第二种声音，也没有任何持续声底。</d>

overall_soundscape: 纸袋摩擦声，随后钟声响起。
non_diegetic_music: N/A
```
EOF
# 收尾句之后再追加声源：必须是声音字段的结尾（审查反馈）
cat > "$TMP/h3ir-tailextra/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。

overall_soundscape: 只留纸袋摩擦声。没有第二种声音，也没有任何持续声底。随后钟声响起。
non_diegetic_music: N/A
```
EOF
# 同前缀的备注字段不算镜头正文字段（审查反馈）
cat > "$TMP/h3ir-notefield/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
overall_soundscape: 只留纸袋摩擦声。没有第二种声音，也没有任何持续声底。
integrated_multimodal_description_note:
[Shot 1] At 00:00.000: 纸袋摩擦声。
```
EOF
# 四位小数时间码：多出的「0」不是正文（审查反馈）
cat > "$TMP/h3ir-4digits/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.0000
```
EOF
# 缩进的 overall_soundscape 字段：双端必须一致地拦截（审查反馈）
cat > "$TMP/h3ir-indent/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。
<Subject 1> (S1) speaks softly, <d>[Chinese] 没有第二种声音，也没有任何持续声底。</d>

  overall_soundscape: 纸袋摩擦声，随后钟声响起。
non_diegetic_music: N/A
```
EOF
# 带时间标记的声音续行属于声音字段：收尾句后追加声源仍要拦（审查反馈）
cat > "$TMP/h3ir-timeline/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。

overall_soundscape: 只留纸袋摩擦声。没有第二种声音，也没有任何持续声底。
[00:02.000] 钟声响起。
non_diegetic_music: N/A
```
EOF
# 字段名与冒号之间有空格的写法：双端必须一致地拦截（审查反馈）
cat > "$TMP/h3ir-spacecolon/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 中近景，固定机位，身后帘子在风里轻晃；固定机位保持机体微振。
<Subject 1> (S1) speaks softly, <d>[Chinese] 没有第二种声音，也没有任何持续声底。</d>

overall_soundscape : 纸袋摩擦声。
non_diegetic_music: N/A
```
EOF
# 声音字段里的「风吹」不是画面环境动态：K7 只看镜头正文（审查反馈）
cat > "$TMP/h3ir-k7sound/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 她在固定机位内抬手。

overall_soundscape: 只听风吹声。
non_diegetic_music: N/A
```
EOF
# 缩进的声音字段同样不算画面动态：K7 双端一致（审查反馈）
cat > "$TMP/h3ir-k7indent/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 她在固定机位内抬手。

  overall_soundscape: 只听风吹声。没有第二种声音，也没有任何持续声底。
non_diegetic_music: N/A
```
EOF
# 镜头正文续行的标签（camera:）不算 IR 顶层字段：环境动态应计入 K7（审查反馈）
cat > "$TMP/h3ir-cameralabel/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 她在固定机位内抬手。
  camera: 风吹动窗帘，机体微振。

overall_soundscape: 只听风吹声。没有第二种声音，也没有任何持续声底。
non_diegetic_music: N/A
```
EOF
# 同前缀正文标签（summary_note:）也不截断镜头：K7 双端一致放行（审查反馈）
cat > "$TMP/h3ir-k7sumlabel/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 她在固定机位内抬手。
  summary_note: 风吹动窗帘，机体微振。

overall_soundscape: 只听风吹声。没有第二种声音，也没有任何持续声底。
non_diegetic_music: N/A
```
EOF
# 备注字段紧接空镜头字段：备注里的 [Shot] 行不算正式字段正文（审查反馈）
cat > "$TMP/h3ir-notefield2/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description:
integrated_multimodal_description_note:
[Shot 1] At 00:00.000, 她抬手。
```
EOF
# 字段名与冒号之间有空格：入口识别与正文扫描必须一致放行（审查反馈）
cat > "$TMP/h3ir-spacefield/04_视频提示词.md" <<'EOF'
# 视频提示词
## 段落1（0-5s，生成5s）
```text
integrated_multimodal_description :
[Shot 1] At 00:00.000, the camera cuts to <Picture 1>: 她在固定机位内抬手，风吹动窗帘，机体微振。

overall_soundscape: 只听风吹声。没有第二种声音，也没有任何持续声底。
non_diegetic_music: N/A
```
EOF
python "$ROOT/scripts/check.py" "$TMP/h3ir-empty" --gate K8 --partial > "$TMP/h3ir-empty.txt" 2>&1
rc=$?
if [ "$rc" -eq 1 ] && grep -q '无可核验' "$TMP/h3ir-empty.txt"; then
  ok
else
  bad "空 summary: 的 H3 段应被 K8 拦下 (exit $rc)" "$(cat "$TMP/h3ir-empty.txt")"
fi
python "$ROOT/scripts/check.py" "$TMP/h3ir-nosound" --gate K17 --partial > "$TMP/h3ir-nosound.txt" 2>&1
rc=$?
if [ "$rc" -eq 1 ] && grep -q '正向收尾' "$TMP/h3ir-nosound.txt"; then
  ok
else
  bad "overall_soundscape 缺收尾应被 K17 拦下 (exit $rc)" "$(cat "$TMP/h3ir-nosound.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-empty" --gate K8 --partial > "$TMP/h3ir-empty-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 1 ] && grep -q '无可核验' "$TMP/h3ir-empty-node.txt"; then
  ok
else
  bad "Node 空 summary: 的 H3 段应被 K8 拦下 (exit $rc)" "$(cat "$TMP/h3ir-empty-node.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-nosound" --gate K17 --partial > "$TMP/h3ir-nosound-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 1 ] && grep -q '正向收尾' "$TMP/h3ir-nosound-node.txt"; then
  ok
else
  bad "Node overall_soundscape 缺收尾应被 K17 拦下 (exit $rc)" "$(cat "$TMP/h3ir-nosound-node.txt")"
fi
for probe in emptyshot:K8:无可核验 halfsound:K17:正向收尾 shotinsound:K8:无可核验 taildial:K17:正向收尾 tailextra:K17:正向收尾 notefield:K8:无可核验 4digits:K8:无可核验 indent:K17:正向收尾 timeline:K17:正向收尾 spacecolon:K17:正向收尾 k7sound:K7:无环境动态 k7indent:K7:无环境动态 notefield2:K8:无可核验; do
  name="${probe%%:*}"; rest="${probe#*:}"; gate="${rest%%:*}"; word="${rest#*:}"
  python "$ROOT/scripts/check.py" "$TMP/h3ir-$name" --gate "$gate" --partial > "$TMP/h3ir-$name.txt" 2>&1
  rc=$?
  if [ "$rc" -eq 1 ] && grep -q "$word" "$TMP/h3ir-$name.txt"; then
    ok
  else
    bad "h3ir-$name 应被 $gate 拦下 (exit $rc)" "$(cat "$TMP/h3ir-$name.txt")"
  fi
  VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-$name" --gate "$gate" --partial > "$TMP/h3ir-$name-node.txt" 2>&1
  rc=$?
  if [ "$rc" -eq 1 ] && grep -q "$word" "$TMP/h3ir-$name-node.txt"; then
    ok
  else
    bad "Node h3ir-$name 应被 $gate 拦下 (exit $rc)" "$(cat "$TMP/h3ir-$name-node.txt")"
  fi
done
# 官方无冒号写法必须放行（双端）
python "$ROOT/scripts/check.py" "$TMP/h3ir-nocolon" --gate K8 --partial > "$TMP/h3ir-nocolon.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "官方无冒号镜头写法应通过 K8 (exit $rc)" "$(cat "$TMP/h3ir-nocolon.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-nocolon" --gate K8 --partial > "$TMP/h3ir-nocolon-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "Node 官方无冒号镜头写法应通过 K8 (exit $rc)" "$(cat "$TMP/h3ir-nocolon-node.txt")"
fi
# 镜头正文续行标签（camera:）应保留在镜头块内：K7 双端放行（审查反馈）
python "$ROOT/scripts/check.py" "$TMP/h3ir-cameralabel" --gate K7 --partial > "$TMP/h3ir-cameralabel.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "镜头正文续行标签应通过 K7 (exit $rc)" "$(cat "$TMP/h3ir-cameralabel.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-cameralabel" --gate K7 --partial > "$TMP/h3ir-cameralabel-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "Node 镜头正文续行标签应通过 K7 (exit $rc)" "$(cat "$TMP/h3ir-cameralabel-node.txt")"
fi
# 同前缀正文标签（summary_note:）双端一致：不截断镜头（审查反馈）
python "$ROOT/scripts/check.py" "$TMP/h3ir-k7sumlabel" --gate K7 --partial > "$TMP/h3ir-k7sumlabel.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "同前缀正文标签应通过 K7 (exit $rc)" "$(cat "$TMP/h3ir-k7sumlabel.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-k7sumlabel" --gate K7 --partial > "$TMP/h3ir-k7sumlabel-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "Node 同前缀正文标签应通过 K7 (exit $rc)" "$(cat "$TMP/h3ir-k7sumlabel-node.txt")"
fi
# 字段名与冒号间空格：入口识别与正文扫描一致（审查反馈）
python "$ROOT/scripts/check.py" "$TMP/h3ir-spacefield" --gate K8 --partial > "$TMP/h3ir-spacefield.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "冒号前空格的镜头字段应通过 K8 (exit $rc)" "$(cat "$TMP/h3ir-spacefield.txt")"
fi
VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs" "$TMP/h3ir-spacefield" --gate K8 --partial > "$TMP/h3ir-spacefield-node.txt" 2>&1
rc=$?
if [ "$rc" -eq 0 ]; then
  ok
else
  bad "Node 冒号前空格的镜头字段应通过 K8 (exit $rc)" "$(cat "$TMP/h3ir-spacefield-node.txt")"
fi

# 04 production contract, using real gates on minimal fixtures.
if python -B - "$ROOT/scripts" > "$TMP/segment-contract.txt" 2>&1 <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from check import Project, gate_a17, gate_k12
from vigen_md import iter_tables
from pack import build_segment_packet, _previous_ending_frame

execution_template = Path(sys.argv[1]).parent / 'assets' / 'templates-execution.md'
tables = list(iter_tables(execution_template.read_text(encoding='utf-8').splitlines()))
for column in ('打斗判定', '正文对象'):
    _, headers, rows = next(table for table in tables if column in table[1])
    assert rows and all(len(cells) == len(headers) for _, cells in rows)

# 可选能力台账 18 项防漂移：check.py 的 A17_LEDGER_NAMES 与 templates-execution 六节的表逐项一致
from check import A17_LEDGER_NAMES
tx = execution_template.read_text(encoding='utf-8').splitlines()
tx_start = next(i for i, ln in enumerate(tx) if ln.startswith('## 六、可选能力台账'))
tx_end = next((i for i in range(tx_start + 1, len(tx)) if tx[i].startswith('## ')), len(tx))
cap_rows = [ln.split('|')[1].strip() for ln in tx[tx_start:tx_end]
            if ln.startswith('| ') and '{' in ln]
assert len(cap_rows) == 18 and len(A17_LEDGER_NAMES) == 18, (len(cap_rows), len(A17_LEDGER_NAMES))
for name in A17_LEDGER_NAMES:
    hit = [r for r in cap_rows if name in r]
    assert len(hit) == 1, (name, hit)

ledger = ['## 打斗交手账', '| 回合 | 发起 | 应对 | 结果改变 |',
          '| --- | --- | --- | --- |', '| R1 | a | b | c |']
anchors = ['| 用途 | 模型 |', '| --- | --- |', '| 视频 | Seedance 2.5 |',
           '## 场景锚定表', '### 传达室', '| 参考图路径 | assets/room.png |']
lock = '本段锁定清单：身份锁 表情锁 表演锁 说话人锁 道具锁 空间锁 风格锁 声音锁 动作锁'
stages = ['起始状态：a', '意图：b', '攻击：c', '应对：d', '命中：e', '恢复：f', '结束状态：g']
refs = ['| 正文对象 | 语法 |', '| --- | --- |', '| 传达室 | {{ref 2}} |']

def project(decision, marker, body, *, table=refs, title='## 镜头 S1'):
    p = Project(Path('.'))
    p._cache = {f'{i:02}': None for i in range(7)}
    p._cache['01'] = ['## 批次生产卡', '| 段号 | 镜号 | 生成时长 | 打斗判定 |',
                      '| --- | --- | --- | --- |', f'| 段1 | S1 | 8s | {decision} |', '', *ledger]
    p._cache['02'] = anchors
    p._cache['04'] = [title, lock, *marker, *table, '```text', *body, '```']
    return p

def messages(p):
    return '\n'.join(f.message for f in gate_a17(p, partial=True))

good = ['传达室 {{ref 2}} 内，信封留在柜上。', *stages]
yes = ['打斗段：是（交手账 R1）']
no = '否（固定监控只记录环境）'
assert '缺打斗段标记' in messages(project('是（R1）', [], good))
assert '缺打斗段标记' in messages(project('是（R1）', [], good, title='## 段落1'))
assert '打斗段缺七段' in messages(project('是（R1）', yes, good[:-1]))
assert '未登记回合' in messages(project('是（R1-R2）', ['打斗段：是（交手账 R1-R2）'], good))
assert '与 01 不一致' in messages(project('是（R1）', ['打斗段：是（交手账 R2）'], good))
assert '打斗段' not in messages(project(no, [], good[:1]))
no_cut = project(no, [], good[:1])
no_cut._cache['01'][1] = '| 段号 | 镜号 | 生成时长 | 打斗判定 | 转场选型 |'
no_cut._cache['01'][2] = '| --- | --- | --- | --- | --- |'
no_cut._cache['01'][3] = f'| 段1 | S1 | 8s | {no} | — |'
assert '段卡「转场选型」为空或占位' not in messages(no_cut)
no_cut._cache['01'][3] = f'| 段1 | S1-S2 | 8s | {no} | — |'
assert '段卡「转场选型」为空或占位' in messages(no_cut)
assert '打斗段' not in messages(project('是（R1）', yes, good))
packet = build_segment_packet(project('是（R1）', yes, good), '段1', None, 'B')
assert '交手账回合（01）' in packet and 'R1｜a｜b｜c' in packet
assert '打斗段' not in messages(project('是（R1）', yes, good[:1] + [' → '.join(stages)]))
assert '七段顺序不符' in messages(project('是（R1）', yes, good[:1] + stages[::-1]))
assert '缺对应的打斗判定' in messages(project('', [], good[:1]))
assert '缺参考绑定' in messages(project(no, [], ['传达室 {{ref 2}} 的门对着传达室出口。']))
assert '参考编号不符' in messages(project(no, [], ['传达室 {{ref 1}} 的灯亮着。']))
assert '缺正文对象登记' in messages(project(no, [], ['传达室 {{ref 2}} 内没有人。'], table=[]))
assert '参考绑定' not in messages(project(no, [], ['信封留在柜上。'], table=[]))
no_image = project(no, [], ['小仓库里，信封留在柜上。'], table=[])
no_image._cache['02'] = [*anchors, '### 小仓库', '| 参考图路径 | 无（本段不出图） |']
assert '缺正文对象登记' not in messages(no_image)
assert '参考编号不符' not in messages(project(no, [], ['传达室 {{ref 2}} 内没有人。']))
zero_refs = [*refs[:2], '| 传达室 | {{ref 0}} |']
assert '参考契约语法无效' in messages(project(no, [], ['传达室 {{ref 0}} 内没有人。'], table=zero_refs))
assert '5000' not in messages(project(no, [], ['光' * 5000], table=[]))
assert '5000' in messages(project(no, [], ['光' * 5001], table=[]))
assert '超过 7000' not in messages(project(no, [], ['光' * 7000], table=[]))
assert '超过 7000' in messages(project(no, [], ['光' * 7001], table=[]))
soft = [f for f in gate_a17(project(no, [], ['光' * 5001], table=[]), True) if '5000' in f.message]
hard = [f for f in gate_a17(project(no, [], ['光' * 7001], table=[]), True) if '7000' in f.message]
assert len(soft) == 1 and not soft[0].blocking
assert len(hard) == 1 and hard[0].blocking
assert any('「它们」' in f.message for f in gate_k12(project(no, [], ['它们仍在桌面。']), True))
assert not gate_k12(project(no, [], ['陈芸说：{它们是旧的。}']), True)

# ENDING FRAME 分行写法（templates-04 格式）与同行写法都要带出描述（审查反馈 2026-12-02）
split_doc04 = [
    '## 段落1（0-5s，生成5s）', '```text', '0.0s–2.0s', '她把碗放回桌面。',
    'ENDING FRAME', '碗底磕出一声，右手停在桌沿。', '```',
    '## 段落2（5-10s，生成10s）', '```text', '0.0s–2.0s', '他转身。', '```',
]
assert '碗底磕出一声' in _previous_ending_frame(split_doc04, '段2', ['S2'])
assert '右手停在桌沿' in _previous_ending_frame(split_doc04, '段2', ['S2'])
inline_doc04 = [
    '## 段落1（0-5s，生成5s）', '```text', 'ENDING FRAME 门已关上。', '```',
    '## 段落2（5-10s，生成10s）', '```text', '0.0s–2.0s', '他转身。', '```',
]
assert '门已关上' in _previous_ending_frame(inline_doc04, '段2', ['S2'])

# 正文引用「上一段 ENDING FRAME」不算标题；只认行首（审查反馈第 2 轮）
mention_doc04 = [
    '## 段落1（0-5s，生成5s）', '```text', 'ENDING FRAME', '门开着。', '```',
    '## 段落2（5-10s，生成10s）', '```text',
    'SCENE CONTEXT', '延续上一段 ENDING FRAME：门开着。',
    'ENDING FRAME', '门完全合上。', '```',
    '## 段落3（10-15s，生成15s）', '```text', '0.0s–2.0s', '她抬头。', '```',
]
assert '门完全合上' in _previous_ending_frame(mention_doc04, '段3', ['S3'])
assert '门开着' not in _previous_ending_frame(mention_doc04, '段3', ['S3'])

# 目标段未写入 04 时，按 01 段卡顺序定位上一段（审查反馈第 2 轮）
missing_doc04 = mention_doc04[:12]
assert '门完全合上' in _previous_ending_frame(missing_doc04, '段3', ['S3'], order=['段1', '段2', '段3'])
assert '尚未写入 04' in _previous_ending_frame(missing_doc04, '段4', ['S4'], order=['段1', '段2', '段3', '段4'])

# 紧邻上一段缺失时不回退到更早的尾帧（审查反馈第 3 轮）
gap_doc04 = [
    '## 段落1（0-5s，生成5s）', '```text', 'ENDING FRAME', '门开着。', '```',
    '## 段落3（10-15s，生成15s）', '```text', '0.0s–2.0s', '她抬头。', '```',
]
gap_tail = _previous_ending_frame(gap_doc04, '段3', ['S3'], order=['段1', '段2', '段3'])
assert '上一段 段2 尚未写入 04' in gap_tail, gap_tail
assert '门开着' not in gap_tail

# 仅按镜号且 01 段序无法唯一确定目标段：明确提示，不猜尾帧（审查反馈第 4 轮）
ambiguous = _previous_ending_frame(gap_doc04, '', ['S3'], order=['段1', '段2', '段3'])
assert '请补 --segment' in ambiguous, ambiguous
assert '门开着' not in ambiguous

# 仅按镜号打包时，01 段卡能唯一确定目标段就沿用段序逻辑
p = Project(Path('.'))
p._cache = {f'{i:02}': None for i in range(7)}
p._cache['01'] = ['## 批次生产卡', '| 段号 | 镜号 | 生成时长 | 打斗判定 |',
                  '| --- | --- | --- | --- |',
                  '| 段1 | S1 | 8s | 否（无打斗） |', '| 段2 | S2 | 8s | 否（无打斗） |',
                  '| 段3 | S3 | 8s | 否（无打斗） |']
p._cache['02'] = anchors
p._cache['04'] = gap_doc04
shot_packet = build_segment_packet(p, '', 'S3', 'B')
assert '上一段 段2 尚未写入 04' in shot_packet
assert '门开着' not in shot_packet.split('## 5. 上一段结尾帧')[1].split('## 6.')[0]
PY
then
  ok
else
  bad "04 segment contract" "$(cat "$TMP/segment-contract.txt")"
fi

# K12: direct Python, delegated Node, and the Node-only subset.
mkdir -p "$TMP/k12-object" "$TMP/k12-spoken"
printf '%s\n' '## 镜头 S1' '```text' '它们仍在桌面。' '```' > "$TMP/k12-object/04_视频提示词.md"
printf '%s\n' '## 镜头 S1' '```text' '陈芸说：{它们是旧的。}' '```' > "$TMP/k12-spoken/04_视频提示词.md"
for runtime in python delegated node; do
  case "$runtime" in
    python) checker=(python "$ROOT/scripts/check.py") ;;
    delegated) checker=(node "$ROOT/scripts/check.mjs") ;;
    node) checker=(env VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs") ;;
  esac
  "${checker[@]}" "$TMP/k12-object" --gate K12 --partial > "$TMP/k12-object.txt" 2>&1
  rc=$?
  if [ "$rc" -eq 1 ] && grep -q '\[K12\].*「它们」' "$TMP/k12-object.txt" &&
     "${checker[@]}" "$TMP/k12-spoken" --gate K12 --partial > "$TMP/k12-spoken.txt" 2>&1; then
    ok
  else
    bad "$runtime: K12 object vs spoken pronouns" "$(cat "$TMP/k12-object.txt" "$TMP/k12-spoken.txt")"
  fi
done

# A deliberate silent project and a shot without emphasis need no K1/K5 waiver.
mkdir -p "$TMP/silent-no-emphasis"
printf '%s\n' '## 分场剧本' '全片无台词' '保管员停下脚步。' > "$TMP/silent-no-emphasis/01_方案与剧本.md"
printf '%s\n' '## 镜头 S1' '```text' '无台词、无旁白、无人声。保管员停下脚步。' '```' > "$TMP/silent-no-emphasis/04_视频提示词.md"
for runtime in python node; do
  if [ "$runtime" = python ]; then
    checker=(python "$ROOT/scripts/check.py")
  else
    checker=(env VIGEN_NODE_NO_DELEGATE=1 node "$ROOT/scripts/check.mjs")
  fi
  if "${checker[@]}" "$TMP/silent-no-emphasis" --gate K1,K5,K17 --partial > "$TMP/silent-no-emphasis.txt" 2>&1; then
    ok
  else
    bad "$runtime: silent project without emphasis" "$(cat "$TMP/silent-no-emphasis.txt")"
  fi
done

echo "selftest: $PASS 通过 / $FAIL 失败"
[ "$FAIL" -eq 0 ]
