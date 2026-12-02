#!/usr/bin/env python
"""vigen check.py — 项目文件机械校验（薄校验层，裁定 R1）。

只 enforce 机械可判定的门，不查审美。宁松勿滥：误拦的门比没有门更糟。
**「门没跑」与「门跑过且通过」必须是两种不同输出**——每个门在①文档存在②却找不到
任何可检查单位时，报一条「警告：…未执行」而不是静默通过。

纪律（SKILL.md 硬规则 15）：只 enforce 文档已写的门；改门必同步改脚本。

enforce 的条款（与 vigen_md 解析层配套）：
  K1  台词逐字            → 硬规则4 / prompt-rules A11
  K2  时长（模型上限/朗读≤镜头/4字每秒估算/段级14s/H3整数秒）→ A2 / A3
  K3  锚定逐字（色号全量 + 角色锚定短语，无 REF 绑定时）
                          → A1（色号、角色锚定；风格圣经/03/场景道具锚定见台账 V3.1 延后）
  K4  稳定镜号（唯一性/引用解析/作废行）→ SKILL 稳定镜号规则
  K5  强调手段（慢镜配额/峰值标注可解析）→ B3 / cinematography-rhythm「峰值与强调手段」
  K6  运镜条件门（剧情特征→族 + CT1 动机格式 + 固定须 R7）→ A12
  K7  环境动态层 + 固定机位微振来源 → B13
  K8  骨架槽位（11 节精确匹配 + 骨架 B 理由）→ prompt-video 第二节（「槽位单值」见台账 V3.1 延后）
  K9  情节点覆盖（双向）  → 硬规则7
  K10 PLAN/REF 闭环（禁模糊占位；REF 须在 03 登记）→ E2 / CT5（挂图清单一致性见台账 V3.1 延后）
  K11 设定间算术冲突（段内时长合计 vs 标题生成；平均镜长 vs 模型原生下限）→ 各设定单看合法的组合矛盾
  K12 指代与部位（人物禁代词/部位带主人与左右）→ prompt-video「指代与部位纪律」/ A13
  K13 节拍认领（每拍恰好一镜/双向一致/顺序/有台词镜不得 —）→ A14
  K14 钩子位置与时长预算（前3拍/末拍/±15%≥2.5s）→ A15
  K15 短剧立项单一致性（必填字段/档位集数/单元划分/付费墙落位）→ short-drama-market
  K16 短剧集结构（本集结算/断章/长档中段小钩 + 独白旁白配额与位置）
      → screenwriting-craft 一·九 / short-drama-market.md
      「叙事形态」缺失或为电影化时 K15/K16 静默跳过（旧项目零影响）；
      模板占位（含花括号/`第N集`）不算已填，K15/K16 报「未填」
  A16 先锁后写（opt-in）：风格圣经逐字/入画 REF/持续在场
  A17 执行契约留痕（opt-in）：批次生产卡 + 批次校验记录 A1-A16 逐项证据
      + 段状态账 + 参考契约 + 时间账 + 风格锁 + 人物/道具就地绑定（V3.19）
      → SKILL 执行契约（V3.16）
  K17 提示词卫生（V3.17）：04/03 正文禁音乐类词；无台词段须声明；
      声音节须有正向收尾「没有第二种声音，也没有任何持续声底」
      （V3.22：【负面提示词】节跳过——负向字段不是正向正文）
  A18 图片约束预算（opt-in，V3.22）：03 单张提示词 >260 汉字或约束词 >10 处
      → 警告约束过密（技术参考图/文字排版类豁免）
  A19 母版事实一致性（opt-in，V3.23）：02 母版事实清单逐字出现在
      01/03/04 带「母版事实标记」的块中；多语言/多画幅按标记区分
  A20 动作链诊断（opt-in，V3.23 原名 K18）：时间块连续（At/时间范围两种格式）+
      动作锁顺序（宽松前缀）+ 道具状态账；V3.26 打斗段另警告抽象频率写法与
      中景以上 90° 侧面正拍；改写措辞允许人工确认后忽略
  A21 可拍摄性（opt-in）：04 正文的心理/内省、文学比喻、旁白宿命、抽象氛围、
      评价性成语；同段 ≥3 个不同词判为小说化正文（整段重写）。规则全文
      prompt-video 0.14；词表只收高置信标记，宁可漏报不误拦

用法（CT6）：
    python check.py <项目目录> [--partial] [--gate K5[,K6]] [--video-variant 9x16]
    轻量 profile（V3.23）：03/04 可用 图片生成提示词.md / 视频生成提示词.md 别名；
    多个 视频生成提示词_<后缀>.md 变体用 --video-variant 选择，不自动合并；
    轻量项目全量校验只要求 01+03/04，02/05 可缺省。
exit: 0=全过 1=有findings 2=用法/IO错（含门内部错误）
输出： `[K1] 04_视频提示词.md:123: <具体缺什么>`
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from vigen_md import (  # noqa: F401 — Project/Finding 供测试与外部使用
    ACTION_PREFIXES,
    CHASE_RE,
    CT1_RE,
    DOC_FILES,
    DURATION_RE,
    EMPHASIS_OTHER,
    EMPHASIS_SLOW,
    EMPHASIS_WORDS,
    ENV_MOTION_WORDS,
    FOLLOW_FAMILY,
    HEX_RE,
    MINIMUM_PYTHON,
    MODEL_CAP,
    PEAK_RE,
    PLANREF_RE,
    strip_dialogue_content,
    REF_SHOT_RE,
    REVEAL_FAMILY,
    REVEAL_RE,
    SHOT_ID_RE,
    SKELETON_A_SECTIONS,
    SKIP_SECTIONS,
    VOIDED_RE,
    Finding,
    Project,
    Row,
    block_text,
    blocks,
    beat_ids,
    cell,
    sub_blocks,
    character_names,
    col_index,
    dialogue_quotes,
    dialogue_set_01,
    extract_dialogue_cell,
    model_native_min,
    time_range_seconds,
    is_dialogue_line,
    is_segment_heading,
    iter_tables,
    shot_blocks,
    round_ids,
    split_cells,
    table_rows,
)

GateFn = Callable[[Project, bool], List[Finding]]

# 兼容旧测试名（V3.0 内部 API：_is_dialogue_line）
_is_dialogue_line = is_dialogue_line

# 01 分镜表列别名（模板与真实历史项目表头不同）
STORY_ALIASES: Dict[str, Tuple[str, ...]] = {
    "镜号": ("镜号", "镜头"),
    "运镜": ("运镜",),
    "运镜动机": ("运镜动机", "动机"),
    "生成时长": ("生成时长",),
}


def _warn(gate: str, key: str, msg: str) -> Finding:
    return Finding(gate, DOC_FILES[key], 0, "警告：" + msg)


def _plot_rows(project: Project) -> Optional[List[Row]]:
    return table_rows(project.doc("01"), ("情节点", "覆盖镜号"),
                      aliases={"覆盖镜号": ("覆盖镜号", "覆盖")})


def _story_rows(project: Project) -> Optional[List[Row]]:
    rows = table_rows(project.doc("01"), ("镜号", "运镜"),
                      aliases=STORY_ALIASES)
    if rows is not None:
        return rows
    return table_rows(project.doc("01"), ("镜号",), aliases=STORY_ALIASES)


def _kv_lookup(block: List[Tuple[int, str]], key: str) -> Optional[str]:
    """竖排键值表取值：首列（去粗体/空格）== key 时返回第二列。"""
    for _no, header, body in iter_tables([t for _, t in block]):
        if len(header) < 2 and not body:
            continue
        for _ln, cells in body:
            if len(cells) >= 2 and cells[0].strip("* ").strip() == key:
                return cells[1].strip()
    return None


def _heading_seconds(block: List[Tuple[int, str]]) -> Tuple[int, Optional[float]]:
    """04 段落/镜头标题里的「生成 Xs」。"""
    head_no, head = block[0]
    m = re.search(r"生成\s*(\d+(?:\.\d+)?)\s*s", head)
    return head_no, (float(m.group(1)) if m else None)


# ------------------------------------------------------------------ K1 台词

def gate_k1(project: Project, partial: bool) -> List[Finding]:
    if project.doc("01") is None:
        return []
    findings: List[Finding] = []
    base = dialogue_set_01(project)
    silent = not base and any(line.strip() == "全片无台词"
                              for _, line in project.section("01", "分场剧本"))
    if not base and not silent:
        findings.append(_warn("K1", "01", "01 未解析到台词（缺「分场剧本」节或说话人行格式不同），K1 无法核对"))

    if project.doc("04") is not None:
        quotes = dialogue_quotes(project.doc("04"))
        if not quotes and not silent:
            findings.append(_warn("K1", "04", "未找到任何台词引号，K1 未执行"))
        for line_no, text in quotes:
            t = text.strip()
            if t and t not in base:
                findings.append(Finding(
                    "K1", DOC_FILES["04"], line_no,
                    "台词与01定稿不一致：「%s」（01 定稿中无此句——改写/修订后须从 01 逐字搬运）" % t))

    if project.doc("05") is not None:
        rows = table_rows(project.doc("05"), ("台词原文",))
        if rows is None:
            findings.append(_warn("K1", "05", "未找到含「台词原文」列的台词清单，K1 未核对 05"))
        else:
            for row in rows:
                t = extract_dialogue_cell(row.cells["台词原文"])
                if t and t not in base:
                    findings.append(Finding(
                        "K1", DOC_FILES["05"], row.line,
                        "台词与01定稿不一致：「%s」（05 台词总账须与 01 逐字一致）" % t))
    return findings


# ------------------------------------------------------------------ K2 时长

def _video_row(project: Project) -> Optional[Row]:
    """02 目标模型表里的「视频」行。"""
    rows = table_rows(project.doc("02"), ("用途", "模型"),
                      aliases={"用途": ("用途",), "模型": ("模型",)})
    if not rows:
        return None
    for row in rows:
        # 用 cell() 的子串匹配，兼容「用途（必填）」「模型（供应商）」等带后缀表头
        if "视频" in cell(row, "用途"):
            return row
    return None


def _video_model(project: Project) -> Optional[str]:
    """「视频」行的模型名单元格（只看模型名，不看备注，防备注里的 H3 误判）。"""
    row = _video_row(project)
    return cell(row, "模型").strip() if row else None


def _is_h3(project: Project) -> bool:
    """当前视频模型是否为 MiniMax-H3 系（网关 seconds 只收整数）。"""
    low = (_video_model(project) or "").lower()
    return "h3" in low or "minimax" in low


def _video_cap(project: Project) -> Optional[float]:
    row = _video_row(project)
    if row is None:
        return None
    cell = " ".join(row.cells.values())
    nums = [float(m) for m in DURATION_RE.findall(cell)]
    if nums:
        return max(nums)          # 区间 3s-15s → 取上限
    low = cell.lower()
    for key, cap in MODEL_CAP.items():
        if key in low:
            return cap
    return None


def gate_k2(project: Project, partial: bool) -> List[Finding]:
    findings: List[Finding] = []
    cap = _video_cap(project)
    h3 = _is_h3(project)

    # ① 04 标题里的生成时长 ≤ 模型上限；H3 还须为整数秒
    #    一行标题可能声明多段（「段1a（生成 8s）与 段1b（生成 7.5s）」）→ 逐个检查
    if project.doc("04") is not None and cap is not None:
        checked = 0
        for block in blocks(project.doc("04"), only_segments=True):
            head_no = block[0][0]
            secs_list = [float(x) for x in
                         re.findall(r"生成\s*(\d+(?:\.\d+)?)\s*s", block[0][1])]
            if not secs_list:
                continue
            checked += 1
            for secs in secs_list:
                if secs > cap:
                    findings.append(Finding(
                        "K2", DOC_FILES["04"], head_no,
                        "生成时长 %gs 超模型上限 %gs（超限须拆条+尾帧续接——A2）" % (secs, cap)))
                if h3 and abs(secs - round(secs)) > 1e-9:
                    findings.append(Finding(
                        "K2", DOC_FILES["04"], head_no,
                        "生成时长 %gs 不是整数秒（H3 网关 seconds 只收整数，9.5→10——A2）" % secs))
        if checked == 0:
            findings.append(_warn("K2", "04", "段落标题未写「生成 Xs」，K2 未核对生成时长"))

    # ② 01 分镜表若写了生成时长列，一并核对
    if project.doc("01") is not None and cap is not None:
        rows = table_rows(project.doc("01"), ("镜号", "生成时长"), aliases=STORY_ALIASES)
        for row in rows or []:
            m = DURATION_RE.search(cell(row, "生成时长"))
            if m and float(m.group(1)) > cap:
                findings.append(Finding(
                    "K2", DOC_FILES["01"], row.line,
                    "生成时长 %ss 超模型上限 %gs（超限须拆条+尾帧续接——A2）"
                    % (m.group(1), cap)))
            # 注：01 的「生成时长」在骨架 A 下是段内镜头的时间分配，不是网关 seconds；
            # 整数秒门只查 04 的段落生成时长，避免把 4.5s/5.5s 的镜头分配误报。

    # ③ 05 朗读时长 ≤ 所在镜头时长；4字/秒估算；段级 14s
    if project.doc("05") is not None:
        rows = table_rows(project.doc("05"), ("台词原文", "朗读时长", "所在镜头时长"))
        if rows is None:
            findings.append(_warn("K2", "05", "台词清单缺「朗读时长/所在镜头时长」列，K2 未核对台词时长"))
        else:
            seg_sum: Dict[str, float] = {}
            for row in rows:
                txt = extract_dialogue_cell(row.cells["台词原文"])
                try:
                    read = float(DURATION_RE.search(row.cells["朗读时长"]).group(1))
                    shot = float(DURATION_RE.search(row.cells["所在镜头时长"]).group(1))
                except (AttributeError, ValueError):
                    continue
                if read > shot:
                    findings.append(Finding(
                        "K2", DOC_FILES["05"], row.line,
                        "台词朗读超镜头时长：朗读 %gs > 镜头 %gs（延长时间码或拆多镜——A3）" % (read, shot)))
                if txt:
                    est = math.ceil(len(txt) / 4.0)
                    if est > shot:
                        findings.append(Finding(
                            "K2", DOC_FILES["05"], row.line,
                            "台词估算朗读 %ds（%d字÷4字/秒）> 镜头 %gs（A3 含标点估算）"
                            % (est, len(txt), shot)))
                m = re.search(r"段\s*(\d+)", cell(row, "镜号/段落", "镜号"))
                key = m.group(1) if m else "?"
                seg_sum[key] = seg_sum.get(key, 0.0) + read
            for seg, total in seg_sum.items():
                if total > 14.0:
                    findings.append(Finding(
                        "K2", DOC_FILES["05"], 0,
                        "段%s 台词朗读合计 %.1fs > 14s 必拆段（A3 段级预算）" % (seg, total)))
    return findings


# ------------------------------------------------------------------ K3 锚定

def _palette(project: Project) -> List[str]:
    """02 色彩基调里要求「每段都出现」的色号：环境底色/中间调/暗部色。

    装饰色（点缀色）与肤色基准按模板语义是「只给特定物体/人物皮肤」，
    空镜或无关段落不出现是合法的——不纳入逐段校验（宁松勿滥）。
    """
    out: List[str] = []
    for _no, header, body in iter_tables(project.doc("02") or []):
        if not any("色号" in h for h in header):
            continue
        role_i = 0
        hex_i = next((i for i, h in enumerate(header) if "色号" in h), -1)
        for _ln, cells in body:
            role = cells[role_i] if cells else ""
            # 白名单：只有「环境底色/中间调/暗部色」要求每段出现；
            # 点缀色、肤色基准、瞬时光效（如火星橙）按模板语义可缺（宁松勿滥）
            if not any(k in role for k in ("环境", "中间调", "暗部")):
                continue
            cell = cells[hex_i] if 0 <= hex_i < len(cells) else ""
            for m in HEX_RE.finditer(cell):
                if m.group(0) not in out:
                    out.append(m.group(0))
    return out


def _character_anchors(project: Project) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for block in sub_blocks(project.doc("02")):
        name = block[0][1][4:].strip()
        phrase = _kv_lookup(block, "锚定短语（中文）")
        if phrase:
            out.append((name, phrase))
    return out


def gate_k3(project: Project, partial: bool) -> List[Finding]:
    if project.doc("02") is None or project.doc("04") is None:
        return []
    findings: List[Finding] = []
    lines04 = project.doc("04")

    # ① 色号：每个 段落/段/镜头 块的「色调」行须含 02 登记的全部色号
    hexes = _palette(project)
    if hexes:
        checked = 0
        for block in blocks(lines04, only_segments=True):
            tone = [(no, t) for no, t in block if t.strip().startswith("色调")]
            if not tone:
                findings.append(Finding(
                    "K3", DOC_FILES["04"], block[0][0],
                    "段落缺「色调：」行，K3 无法核对色号（FORMAT 须写色号+落点——A1）"))
                continue
            checked += 1
            body = "\n".join(t for _, t in tone)
            for hx in hexes:
                if hx not in body:
                    findings.append(Finding(
                        "K3", DOC_FILES["04"], tone[0][0],
                        "色彩基调色号缺失：%s 未逐字出现（02 色板登记项——A1）" % hx))
        if checked == 0:
            findings.append(_warn("K3", "04", "未找到段落块，K3 色号检查未执行"))

    # ② 角色锚定：04 出现角色名且无 @REF 绑定 → 锚定短语须逐字出现
    anchors = _character_anchors(project)
    if not anchors:
        findings.append(_warn("K3", "02", "未解析到「锚定短语（中文）」，K3 角色锚定未核对"))
    doc_text = "\n".join(lines04)
    for name, phrase in anchors:
        if re.search(r"@\s*REF-[A-Z0-9-]+[^\n]*%s" % re.escape(name), doc_text):
            continue                      # REF 图承载外观 → 豁免
        if name not in doc_text or phrase in doc_text:
            continue
        line_no = next((i for i, ln in enumerate(lines04, start=1) if name in ln), 0)
        findings.append(Finding(
            "K3", DOC_FILES["04"], line_no,
            "角色「%s」锚定短语缺失：无 REF 图绑定，锚定短语须逐字出现（02 登记：%s…——A1）"
            % (name, phrase[:24])))
    return findings


# ------------------------------------------------------------------ K4 镜号

def _shot_ids(project: Project) -> Tuple[Dict[str, int], Dict[str, int]]:
    live: Dict[str, int] = {}
    voided: Dict[str, int] = {}
    rows = _story_rows(project)
    for row in rows or []:
        raw = row.cells.get("镜号", "").strip()
        vm = VOIDED_RE.match(raw)
        if vm:
            voided.setdefault(vm.group(1), row.line)
            continue
        m = SHOT_ID_RE.match(raw)
        if m:
            live.setdefault(m.group(1), row.line)
    return live, voided


def _shot_header_lines(lines: Optional[List[str]]) -> List[Tuple[int, str]]:
    """只取镜头块首行/标题行（K4 引用扫描范围）。"""
    if lines is None:
        return []
    out = []
    for i, ln in enumerate(lines, start=1):
        s = ln.strip()
        if re.match(r"^#{1,4}\s*镜头", s) or re.match(r"^\d+(?:\.\d+)?\s*s?\s*[–\-—~～至]", s):
            out.append((i, s))
    return out


def _storyboarding_started(project: Project) -> bool:
    # 按完整列名识别分镜表，避免将节拍表的「认领镜号」当成「镜号」。
    has_storyboard = any(
        name in header for _, header, _ in iter_tables(project.doc("01") or [])
        for name in STORY_ALIASES["镜号"]
    )
    has_prompts = any(project.doc(key) is not None for key in ("03", "04"))
    return has_storyboard or has_prompts


def gate_k4(project: Project, partial: bool) -> List[Finding]:
    doc01 = project.doc("01")
    if doc01 is None:
        return []
    findings: List[Finding] = []
    live, voided = _shot_ids(project)
    if not live and (not partial or _storyboarding_started(project)):
        findings.append(_warn("K4", "01", "未解析到分镜表镜号，K4 未执行"))

    seen: set = set()
    for row in _story_rows(project) or []:
        raw = row.cells.get("镜号", "").strip()
        if VOIDED_RE.match(raw):
            continue
        m = SHOT_ID_RE.match(raw)
        if not m:
            continue
        sid = m.group(1)
        if sid in seen:
            findings.append(Finding(
                "K4", DOC_FILES["01"], row.line,
                "镜号重复：%s 已分配（插入用后缀式 S3a，不重排已有镜号）" % sid))
        seen.add(sid)

    for key in ("03", "04"):
        for line_no, text in _shot_header_lines(project.doc(key)):
            for m in REF_SHOT_RE.finditer(text):
                ref = m.group(1)
                if ref in live:
                    continue
                if ref in voided:
                    findings.append(Finding(
                        "K4", DOC_FILES[key], line_no,
                        "引用了已作废镜号：镜%s（作废镜号仅供追溯，禁止再引用）" % ref))
                else:
                    findings.append(Finding(
                        "K4", DOC_FILES[key], line_no,
                        "引用了01分镜表不存在的镜号：镜%s" % ref))
    return findings


# ------------------------------------------------------------------ K5 强调手段

_SECTION_LABELS = frozenset(SKELETON_A_SECTIONS)
_TECH_LINE = re.compile(r"fps|快门|帧率|镜头运动|运镜库")
_NEG_LINE = re.compile(r"^\s*[*\-—·]?\s*(禁止|不要|不得|避免|无|没有|不)")


def _emphasis_spots(block: List[Tuple[int, str]]) -> List[Tuple[int, bool, str]]:
    """块内的强调手段处：[(行号, 是否慢镜族, 该行命中的词)]，每行最多 1 处。"""
    out: List[Tuple[int, bool, str]] = []
    section = ""
    for no, text in block:
        s = text.strip()
        if s in _SECTION_LABELS:
            section = s
            continue
        if section in ("FORMAT", "NO"):
            continue
        if not s or s.startswith("```"):
            continue
        if _TECH_LINE.search(s) or _NEG_LINE.search(s):
            continue
        hit_slow = next((w for w in EMPHASIS_SLOW if w in s), None)
        hit_other = next((w for w in EMPHASIS_OTHER if w in s), None)
        hit = hit_slow or hit_other
        if hit:
            out.append((no, bool(hit_slow), hit))
    return out


def _plot_peak_ids(project: Project) -> set:
    ids = set()
    for row in _plot_rows(project) or []:
        if "【峰】" in row.cells.get("情节点", ""):
            num = cell(row, "#").strip()
            if num.isdigit():
                ids.add(num)
    return ids


def _combat_star_rounds(project: Project) -> set:
    rounds = set()
    for _no, ln in project.section("01", "打斗交手账"):
        m = re.match(r"^\|\s*R(\d+)", ln)
        if m and "★" in ln:
            rounds.add(m.group(1))
    return rounds


def gate_k5(project: Project, partial: bool) -> List[Finding]:
    if project.doc("04") is None:
        return []
    findings: List[Finding] = []
    peak_ids = _plot_peak_ids(project)
    star_rounds = _combat_star_rounds(project)
    segs = blocks(project.doc("04"), only_segments=True)
    if not segs:
        return [_warn("K5", "04", "未找到段落块，K5 未执行")]
    for block in segs:
        slow = 0
        for line_no, is_slow, word in _emphasis_spots(block):
            if is_slow:
                slow += 1
            pm = PEAK_RE.search(next(t for n, t in block if n == line_no))
            if not pm:
                findings.append(Finding(
                    "K5", DOC_FILES["04"], line_no,
                    "强调手段无峰值标注：「%s」须标注 ←峰值：情节点N/交手账RN" % word))
                continue
            src = pm.group(1)
            if src.startswith("交手账R"):
                r = src[len("交手账R"):]
                if r not in star_rounds:
                    findings.append(Finding(
                        "K5", DOC_FILES["04"], line_no,
                        "峰值来源无法解析：%s（01 交手账该回合不存在或未标 ★ 胜负手）" % src))
            else:
                n = src[len("情节点"):]
                if n not in peak_ids:
                    findings.append(Finding(
                        "K5", DOC_FILES["04"], line_no,
                        "峰值来源无法解析：%s（01 情节点清单该编号不存在或未标【峰】）" % src))
        if slow > 2:
            findings.append(Finding(
                "K5", DOC_FILES["04"], block[0][0],
                "慢镜超配额：本段 %d 处慢镜 > 2（配额是上限不是任务）" % slow))
    return findings


# ------------------------------------------------------------------ K6 运镜条件

def gate_k6(project: Project, partial: bool) -> List[Finding]:
    if project.doc("01") is None:
        return []
    findings: List[Finding] = []
    plot_rows = _plot_rows(project) or []
    story = _story_rows(project) or []
    if not story:
        return [_warn("K6", "01", "未解析到分镜表，K6 未执行")]

    plot_text = "\n".join(r.cells.get("情节点", "") for r in plot_rows)
    cam_text = "\n".join(r.cells.get("运镜", "") for r in story)

    if plot_rows and CHASE_RE.search(plot_text) and not FOLLOW_FAMILY.search(cam_text):
        hit = next((r for r in plot_rows if CHASE_RE.search(r.cells.get("情节点", ""))), None)
        findings.append(Finding(
            "K6", DOC_FILES["01"], hit.line if hit else 0,
            "剧情含奔跑/追逐/逃（%s）但分镜运镜列无跟拍族（跟拍/横移/跟随 ≥1 且指认镜号——A12）"
            % (hit.cells.get("情节点", "")[:24] if hit else "")))
    if plot_rows and REVEAL_RE.search(plot_text) and not REVEAL_FAMILY.search(cam_text):
        hit = next((r for r in plot_rows if REVEAL_RE.search(r.cells.get("情节点", ""))), None)
        findings.append(Finding(
            "K6", DOC_FILES["01"], hit.line if hit else 0,
            "剧情含信息揭示（%s）但分镜运镜列无摇/后拉/俯仰族（揭示须停在新信息上——A12）"
            % (hit.cells.get("情节点", "")[:24] if hit else "")))
    if "【峰】" in plot_text and project.doc("04") is not None:
        doc04 = "\n".join(project.doc("04") or [])
        if not any(w in doc04 for w in EMPHASIS_WORDS):
            findings.append(Finding(
                "K6", DOC_FILES["01"], 0,
                "情节点含【峰】但 04 无任何强调手段（峰值须配手段）"))

    for row in story:
        cam = cell(row, "运镜").strip()
        motive = cell(row, "运镜动机", "动机").strip()
        if motive and not CT1_RE.match(motive):
            findings.append(Finding(
                "K6", DOC_FILES["01"], row.line,
                "运镜动机列不合CT1（需 五类词(R行号)：一句展开，如 pressure(R3)：台词正压到她身上）：%s"
                % motive[:30]))
        if "固定" in cam and "(R7)" not in motive:
            findings.append(Finding(
                "K6", DOC_FILES["01"], row.line,
                "运镜列写固定，但动机列未报 (R7)（固定=决策表最后一行，必须带 R7+理由）：%s"
                % (motive[:30] or "空")))
    return findings


# ------------------------------------------------------------------ K7 环境动态

def gate_k7(project: Project, partial: bool) -> List[Finding]:
    if project.doc("04") is None:
        return []
    blocks_ = shot_blocks(project.doc("04"))
    if not blocks_:
        return [_warn("K7", "04", "未找到任何镜头块，K7 未执行")]
    findings: List[Finding] = []
    for block in blocks_:
        text = block_text(block)
        m = re.search(r"镜头\s*((?:S|A)?\d+(?:v\d+)?[a-z]?)", block[0][1])
        sid = m.group(1) if m else "?"
        if not any(w in text for w in ENV_MOTION_WORDS):
            findings.append(Finding(
                "K7", DOC_FILES["04"], block[0][0],
                "镜头%s 无环境动态层元素（每镜 ≥1：风吹/衣摆/涟漪/雾/尘埃/微振——固定≠静止）" % sid))
        if "固定" in text and not any(w in text for w in ("微振", "风吹", "风在吹", "机体振动")):
            findings.append(Finding(
                "K7", DOC_FILES["04"], block[0][0],
                "镜头%s 写固定机位但未注明微振来源（机体振动/风吹——B13）" % sid))
    return findings


# ------------------------------------------------------------------ K8 骨架槽位

def _code_blocks(lines: List[str]) -> Tuple[List[Tuple[int, List[str]]], Optional[int]]:
    out: List[Tuple[int, List[str]]] = []
    cur: Optional[List[str]] = None
    start = 0
    width = 0
    for i, ln in enumerate(lines, start=1):
        marker = re.fullmatch(r"(`{3,})([^`]*)", ln.strip())
        if cur is None:
            if marker:
                cur, start = [], i
                width = len(marker[1])
        elif marker and not marker[2].strip() and len(marker[1]) >= width:
            out.append((start, cur))
            cur = None
        else:
            cur.append(ln)
    return out, start if cur is not None else None


# H3 官方 Context-IR：需「镜头正文字段 + 字段内至少一个带正文的 [Shot k] 行」才视为
# 骨架正文存在——空 summary:、空字段、只有 [Shot k] 行首没有正文、[Shot] 行写在
# 声音字段里，都不算（V3.26 H3 一律官方格式；审查反馈）
K8_IR_SECTIONS = frozenset(("integrated_multimodal_description",))
# IR 顶层字段只认官方已知字段名——镜头正文续行的标签（camera: 等）不算边界（审查反馈）
_IR_TOP_FIELDS = (
    "subject_definitions", "summary", "detailed_description",
    "integrated_multimodal_description", "overall_soundscape",
    "non_diegetic_music", "retention_analysis",
)
_IR_FIELD_RE = re.compile(r"^\s*(?:" + "|".join(_IR_TOP_FIELDS) + r")\s*[:：]")
# 字段边界按"各自关心的字段族"带后缀：K8 只认镜头字段族（…_note: 是同族备注，
# 必须截断）；其他已知字段只按完整名（summary_note: 是正文标签，不截断——审查反馈）
_IR_FIELD_BOUNDARY_RE_K8 = re.compile(
    r"^\s*(?:integrated_multimodal_description[a-z_]*|"
    + "|".join(f for f in _IR_TOP_FIELDS if f != "integrated_multimodal_description")
    + r")\s*[:：]")
_IR_FIELD_BOUNDARY_RE_K17 = re.compile(
    r"^\s*(?:overall_soundscape[a-z_]*|"
    + "|".join(f for f in _IR_TOP_FIELDS if f != "overall_soundscape")
    + r")\s*[:：]")
# 完整时间码边界：毫秒后不能再是数字（00:00.0000 的「0」不是正文——审查反馈）
_IR_SHOT_HEAD_RE = re.compile(r"^\[Shot\s*\d+\]\s*At\s*\d{2}:\d{2}\.\d{3}(?!\d)")


def _ir_shot_body_in_field(lines: List[str]) -> bool:
    """integrated_multimodal_description 字段内是否有带正文的 [Shot k] 行。

    字段名按完整名匹配（`…_note:` 等同前缀不算）；正文 = 时间戳之后的非空剩余，
    官方样例「At 00:04.500, the camera cuts to…」没有冒号也是合法正文。
    字段外（如声音字段里）的 [Shot] 行不算。
    """
    inside = False
    for ln in lines:
        s = ln.strip()
        if s == "integrated_multimodal_description" \
                or re.match(r"^integrated_multimodal_description\s*[:：]", s):
            inside = True
            continue
        if inside:
            m = _IR_SHOT_HEAD_RE.match(s)
            if m:
                rest = s[m.end():].strip(" ,.。:：—–-")
                if rest:
                    return True
                continue
            if _IR_FIELD_BOUNDARY_RE_K8.match(s):
                inside = False
    return False


def gate_k8(project: Project, partial: bool) -> List[Finding]:
    lines = project.doc("04")
    if lines is None:
        return []
    findings: List[Finding] = []
    prompt_blocks, unclosed = _code_blocks(lines)
    if unclosed is not None:
        findings.append(Finding("K8", DOC_FILES["04"], unclosed, "提示词代码围栏未闭合"))
    starts: List[int] = []
    for start, block in prompt_blocks:
        texts = {t.strip() for t in block}
        is_ir = any(
            any(t == sec or re.match(r"^%s\s*[:：]" % sec, t) for t in texts)
            for sec in K8_IR_SECTIONS
        ) and _ir_shot_body_in_field(block)
        if texts.isdisjoint(SKELETON_A_SECTIONS) and not is_ir:
            continue
        starts.append(start)
        if texts.isdisjoint(SKELETON_A_SECTIONS):
            # H3 官方 Context-IR 变体：结构由官方字段承载，不查 11 节
            continue
        for sec in SKELETON_A_SECTIONS:
            if sec not in texts:
                findings.append(Finding(
                    "K8", DOC_FILES["04"], start,
                    "骨架A缺节：%s（须单独成行——prompt-video 骨架槽位清单）" % sec))
    segments = blocks(lines, only_segments=True)
    single_heads = {segment[0][0] for segment in segments if re.match(r"^##\s*镜头", segment[0][1])}
    if not starts and not segments and unclosed is None:
        findings.append(Finding("K8", DOC_FILES["04"], 0, "无可核验的骨架 A 提示词正文"))
    for segment in segments:
        first = segment[0][0]
        if first in single_heads:
            if not any(first < start <= segment[-1][0] and any(line.strip() for line in block)
                       for start, block in prompt_blocks):
                findings.append(Finding("K8", DOC_FILES["04"], first, "本镜无可核验的骨架 B 提示词正文"))
        elif not any(first < start <= segment[-1][0] for start in starts):
            findings.append(Finding("K8", DOC_FILES["04"], first, "本段无可核验的骨架 A 提示词正文"))

    if single_heads:
        note = "\n".join(t for _, t in project.section("01", "分镜总览表"))
        ok = re.search(r"骨架\s*B[^\n]{0,40}(理由|：|—|-)", note) or re.search(
            r"骨架\s*B[^\n]{0,40}(理由|：|—|-)", "\n".join(project.doc("01") or []))
        negated = re.search(r"(不使用|不用|非|不需要)\s*骨架\s*B", "\n".join(project.doc("01") or []))
        if not ok or negated:
            findings.append(Finding(
                "K8", DOC_FILES["04"], 0,
                "04 含骨架 B 单镜块但 01 未正面标注骨架 B 理由（fl2va/一镜到底张力——特例须写明）"))
    return findings


# ------------------------------------------------------------------ K9 情节点覆盖

def gate_k9(project: Project, partial: bool) -> List[Finding]:
    if project.doc("01") is None:
        return []
    if partial and not _storyboarding_started(project):
        return []
    rows = _plot_rows(project)
    if not rows:
        return [_warn("K9", "01", "未解析到情节点清单，K9 未执行")]
    findings: List[Finding] = []
    live, _voided = _shot_ids(project)
    has_status = "状态" in (rows[0].cells if rows else {})
    if not has_status:
        findings.append(Finding(
            "K9", DOC_FILES["01"], rows[0].line if rows else 0,
            "情节点清单缺「状态」列——K9 无法核对覆盖状态"))
    for row in rows:
        label = cell(row, "情节点")[:20]
        cov = cell(row, "覆盖镜号", "覆盖").strip()
        status = cell(row, "状态")
        if not cov:
            findings.append(Finding(
                "K9", DOC_FILES["01"], row.line,
                "情节点%s未覆盖：覆盖镜号列为空（分镜必须 100%% 覆盖情节点——硬规则7）" % label))
            continue
        if has_status and "✓" not in status:
            findings.append(Finding(
                "K9", DOC_FILES["01"], row.line,
                "情节点%s状态未勾：状态列须 ✓" % label))
        for m in REF_SHOT_RE.finditer(cov):
            if m.group(1) not in live:
                findings.append(Finding(
                    "K9", DOC_FILES["01"], row.line,
                    "情节点%s覆盖镜号镜%s在01分镜表不存在" % (label, m.group(1))))
    return findings


# ------------------------------------------------------------------ K10 PLAN/REF

def gate_k10(project: Project, partial: bool) -> List[Finding]:
    lines = project.doc("04")
    if lines is None:
        return []
    findings: List[Finding] = []
    doc03 = project.doc("03")
    ref_ids = {m.group(0) for m in PLANREF_RE.finditer("\n".join(doc03 or []))}
    for i, ln in enumerate(lines, start=1):
        if "待补参考图" in ln:
            findings.append(Finding(
                "K10", DOC_FILES["04"], i,
                "模糊占位「待补参考图」：缺图须写 PLAN-<ID> 占位（CT5）"))
        for m in PLANREF_RE.finditer(ln):
            kind, oid = m.group(1), m.group(2)
            if kind == "REF" and doc03 is not None and m.group(0) not in ref_ids:
                findings.append(Finding(
                    "K10", DOC_FILES["04"], i,
                    "REF-%s 在03中无法解析（03 资产引用矩阵须登记同一 REF-id）" % oid))
    return findings



# ------------------------------------------------------------------ K11 算术冲突

def gate_k11(project: Project, partial: bool) -> List[Finding]:
    """K11 设定间算术冲突（profile_notes 式）：各自合法、合起来做不到的设定。

    ① 段内镜头时长合计 vs 标题生成时长（容差 1s：头尾各裁 0.5s 的成片/生成差）
    ② 平均生成时长 vs 模型原生下限（低于下限时多数镜头必须靠多镜容器承载）
    """
    findings: List[Finding] = []
    lines = project.doc("04")
    if lines is None:
        return []
    segs = blocks(lines, only_segments=True)
    if not segs:
        return [_warn("K11", "04", "未找到段落块，K11 未执行")]
    for block in segs:
        head_no, _first = _heading_seconds(block)
        # 标题可能一行声明多段（如「段1a（生成 8s）与 段1b（生成 7s）」）→ 取合计
        secs_list = [float(x) for x in re.findall(r"生成\s*(\d+(?:\.\d+)?)\s*s", block[0][1])]
        secs = sum(secs_list) if secs_list else None
        if secs is None:
            continue
        total, found = 0.0, 0
        for _no, text in block:
            rng = time_range_seconds(text)
            if rng:
                total += rng[1] - rng[0]
                found += 1
        if found and abs(total - secs) > 1.0:
            findings.append(Finding(
                "K11", DOC_FILES["04"], head_no,
                "段内镜头时长合计 %.1fs 与标题「生成 %gs」不符（容差 1s——改时长须同步标题与 01 分镜表）"
                % (total, secs)))

    minv = model_native_min(project)
    rows = table_rows(project.doc("01"), ("镜号", "生成时长"), aliases=STORY_ALIASES)
    if minv and rows:
        durs = []
        for row in rows:
            m = DURATION_RE.search(cell(row, "生成时长"))
            if m:
                durs.append(float(m.group(1)))
        if durs and sum(durs) / len(durs) < minv:
            findings.append(Finding(
                "K11", DOC_FILES["01"], 0,
                "平均生成时长 %.1fs 低于模型原生下限 %gs：多数镜头须由多镜容器（骨架 A）承载，"
                "否则模型会把每镜自行拉长到下限" % (sum(durs) / len(durs), minv)))
    return findings



# ------------------------------------------------------------------ K12 指代与部位

# 人物代词（"其他/其它/他人" 由 lookbehind/lookahead 排掉）
_PRONOUN_RE = re.compile(r"(?<!其)(对方|那个人|两人|二人|双方|[他她它]们?)(?!人)")
_HUMAN_ACTION = set("说看走站坐抬转拿握伸退冲停笑低靠盯望递接推拉蹲跪扑抓挥砍刺劈跳跑")
_BODY_RE = re.compile(r"(左手|右手|左臂|右臂|左肩|右肩|左腿|右腿|左脚|右脚|左腰侧|右腰侧|左脸颊|右脸颊)(?!边)")
# 「哪里」模糊：命中动词 + 身上/某处/要害（没写具体部位）
_VAGUE_HIT_RE = re.compile(r"(打在|踢在|砍在|刺在|击中|砸在|撞在|落在)[^。；\n]{0,8}(身上|某处|要害)")


def _prompt_lines(prompt_blocks: List[Tuple[int, List[str]]]) -> List[Tuple[int, str]]:
    """03/04 的 code block 正文行（跳过围栏、空行与骨架小节标签）。"""
    return [(i, ln) for start, block in prompt_blocks
            for i, ln in enumerate(block, start=start + 1)
            if ln.strip() and ln.strip() not in SKELETON_A_SECTIONS]


def gate_k12(project: Project, partial: bool) -> List[Finding]:
    """K12 指代与部位：人物写角色名（禁代词）；身体部位带主人与左右。"""
    findings: List[Finding] = []
    names = character_names(project)
    total_units = 0
    for key in ("03", "04"):
        lines = project.doc(key)
        if lines is None:
            continue
        prompt_blocks, unclosed = _code_blocks(lines)
        if unclosed is not None:
            findings.append(Finding("K12", DOC_FILES[key], unclosed, "提示词代码围栏未闭合"))
        prompt_lines = _prompt_lines(prompt_blocks)
        if key == "04" and not prompt_lines and unclosed is None:
            findings.append(Finding("K12", DOC_FILES[key], 0, "无可核验的视频提示词正文"))
        for line_no, ln in prompt_lines:
            text = strip_dialogue_content(ln)
            line_names = sorted(n for n in names if n in text)
            for m in _PRONOUN_RE.finditer(text):
                tok = m.group(1)
                if key == "03" and tok in ("它", "它们"):
                    nxt = text[m.end():m.end() + 1]
                    if not (nxt and nxt in _HUMAN_ACTION):
                        continue                 # 「它」指物（它映着/它连接）不判
                findings.append(Finding(
                    "K12", DOC_FILES[key], line_no,
                    "人物指代用了「%s」——改为角色名（本行角色：%s；台词引号内不受限）"
                    % (tok, "/".join(line_names) or "见 02 锚定表")))
            for m in _VAGUE_HIT_RE.finditer(text):
                findings.append(Finding(
                    "K12", DOC_FILES[key], line_no,
                    "命中位置模糊「%s%s」——写具体部位（<角色名>的<左/右><部位>，如「林枫的右侧肋下」）"
                    % (m.group(1), m.group(2))))
            for m in _BODY_RE.finditer(text):
                part = m.group(1)
                back = text[max(0, m.start() - 14):m.start()]
                owned = any(back.endswith(n) or back.endswith(n + "的") for n in names)
                if not owned and "自己的" in back:
                    owned = len(line_names) <= 1     # 「自己的」需本行只有一个角色
                if not owned:
                    findings.append(Finding(
                        "K12", DOC_FILES[key], line_no,
                        "部位「%s」未带主人与左右归属——写「<角色名>的%s」并写明位置/朝向/持握"
                        % (part, part)))
        total_units += len(prompt_lines)
    if total_units == 0 and project.doc("03") is not None and project.doc("04") is None and not findings:
        findings.append(Finding("K12", DOC_FILES["03"], 0, "无可核验的图片提示词正文"))
    return findings


# ------------------------------------------------------------------ K13 节拍认领

_BEAT_ID_RE = re.compile(r"^B([1-9]\d*)([a-z]?)$")


def _kv_value(project: Project, *keys: str) -> str:
    """在 01 的「项 | 值」类表格里按首列关键字取值。

    V3.23.1：优先「整体方案」「时长预算」节，其余表格排除「项目状态卡」快照——
    状态卡是变更入口，不能覆盖整体方案里的权威口径（实测：卡里的时长模式会翻转 K14）。
    """
    doc = project.doc("01") or []
    preferred = {n for n, _t in project.section("01", "整体方案")}
    preferred |= {n for n, _t in project.section("01", "时长预算")}
    excluded = {n for n, _t in project.section("01", "项目状态卡")}

    def scan(ranges, skip) -> Optional[str]:
        for head_no, header, body in iter_tables(doc):
            if len(header) < 2 or "项" not in header[0] or "值" not in header[1]:
                continue
            if ranges is not None and head_no not in ranges:
                continue
            if skip and head_no in skip:
                continue
            for _ln, cells in body:
                if len(cells) < 2:
                    continue
                if any(k in cells[0] for k in keys):
                    return cells[1].strip()
        return None

    value = scan(preferred, None)
    if value is not None:
        return value
    value = scan(None, excluded)
    return value if value is not None else ""


def _beat_enabled(project: Project) -> bool:
    """旧项目没有该字段 / off → 静默跳过；on → 启用。"""
    return _kv_value(project, "节拍制").lower().startswith("on")


def _beat_rows(project: Project) -> Optional[List[Row]]:
    return table_rows(project.doc("01"), ("节拍号", "认领镜号"))


def _shot_beat_rows(project: Project) -> Optional[List[Row]]:
    return table_rows(project.doc("01"), ("镜号", "认领节拍"))


def _norm_shot_id(raw: str) -> Optional[str]:
    m = REF_SHOT_RE.search(raw or "")
    if m:
        return m.group(1)
    m = SHOT_ID_RE.match((raw or "").strip())
    return m.group(1) if m else None


def _shot_beat_claims(project: Project) -> Optional[Dict[str, List[str]]]:
    rows = _shot_beat_rows(project)
    if rows is None:
        return None
    out: Dict[str, List[str]] = {}
    for row in rows:
        raw = row.cells.get("镜号", "").strip()
        if VOIDED_RE.match(raw):
            continue
        sid = _norm_shot_id(raw)
        if sid:
            out[sid] = beat_ids(row.cells.get("认领节拍", ""))
    return out


def _shot_order(project: Project) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for row in _story_rows(project) or []:
        raw = row.cells.get("镜号", "").strip()
        if VOIDED_RE.match(raw):
            continue
        m = SHOT_ID_RE.match(raw)
        if m and m.group(1) not in out:
            out[m.group(1)] = len(out)
    return out


def _shot_seconds(project: Project) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for row in _story_rows(project) or []:
        raw = row.cells.get("镜号", "").strip()
        if VOIDED_RE.match(raw):
            continue
        m = SHOT_ID_RE.match(raw)
        d = DURATION_RE.search(row.cells.get("生成时长", ""))
        if m and d:
            out.setdefault(m.group(1), float(d.group(1)))
    return out


def _parse_seconds(text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(s|秒|min|分钟)", text or "", re.I)
    if not m:
        return None
    value = float(m.group(1))
    return value * 60.0 if m.group(2).lower() in ("min", "分钟") else value


def _parse_float(text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)", text or "")
    return float(m.group(1)) if m else None


def gate_k13(project: Project, partial: bool) -> List[Finding]:
    if not _beat_enabled(project):
        return []
    rows = _beat_rows(project)
    if rows is None:
        return [Finding(
            "K13", DOC_FILES["01"], 0,
            "节拍制已启用但未建场次节拍表（表头须含「节拍号」「认领镜号」）")]
    findings: List[Finding] = []
    required = ("类型", "内容摘要", "台词字数", "估算秒", "标记")
    missing = [c for c in required
               if not any(c in key for key in (rows[0].cells if rows else {}))]
    if missing:
        findings.append(Finding(
            "K13", DOC_FILES["01"], rows[0].line if rows else 0,
            "节拍表缺列：%s" % "、".join(missing)))
    # 分镜总览表的签名列是「运镜」——节拍表只有「认领镜号」，不能拿它冒充分镜表
    has_storyboard = table_rows(
        project.doc("01"), ("镜号", "运镜"), aliases=STORY_ALIASES) is not None
    claims = _shot_beat_claims(project)
    claim_checks = has_storyboard and claims is not None
    if not has_storyboard:
        # 阶段1a：剧本+节拍表已产出、分镜尚未建——--partial 下这是正常状态。
        # 只查节拍号格式/唯一/连续；认领镜号是阶段1b 的产物，此处不查。
        if not partial:
            findings.append(Finding(
                "K13", DOC_FILES["01"], 0,
                "未建分镜总览表——K13 无法核对「认领镜号」"
                "（阶段1b 后必须存在；阶段1a 用 --partial）"))
        claims = {}
    elif claims is None:
        findings.append(Finding(
            "K13", DOC_FILES["01"], rows[0].line if rows else 0,
            "分镜总览表缺「认领节拍」列——K13 无法双向核对"))
        claims = {}
    live, _voided = _shot_ids(project)
    order = _shot_order(project)
    beat_to_shot: Dict[str, str] = {}
    seen = set()
    scene_bases: Dict[str, set] = {}
    prev_order = -1
    for row in rows:
        scene = cell(row, "场次").strip() or "?"
        bid = cell(row, "节拍号").strip()
        label = "%s/%s" % (scene, bid)
        m = _BEAT_ID_RE.match(bid)
        if not m:
            findings.append(Finding(
                "K13", DOC_FILES["01"], row.line,
                "节拍号「%s」格式非法（须 B1 / B2a）" % (bid or "空")))
            continue
        if bid in seen:
            findings.append(Finding(
                "K13", DOC_FILES["01"], row.line,
                "节拍号 %s 重复（每场节拍号须唯一）" % bid))
        seen.add(bid)
        scene_bases.setdefault(scene, set()).add(int(m.group(1)))
        if not claim_checks:
            continue
        claim = cell(row, "认领镜号").strip()
        ids = REF_SHOT_RE.findall(claim)
        if len(ids) != 1:
            findings.append(Finding(
                "K13", DOC_FILES["01"], row.line,
                "节拍%s 须恰好一个认领镜号（当前：%s）" % (label, claim or "空")))
            continue
        sid = ids[0]
        if sid not in live:
            findings.append(Finding(
                "K13", DOC_FILES["01"], row.line,
                "节拍%s 认领镜号镜%s在01分镜表不存在" % (label, sid)))
            continue
        beat_to_shot[bid] = sid
        if claims and bid not in claims.get(sid, []):
            findings.append(Finding(
                "K13", DOC_FILES["01"], row.line,
                "镜%s 的认领节拍未包含 %s（双向不一致：节拍表写镜%s）"
                % (sid, bid, sid)))
        pos = order.get(sid)
        if pos is not None:
            if pos < prev_order:
                findings.append(Finding(
                    "K13", DOC_FILES["01"], row.line,
                    "节拍%s 认领镜%s早于上一拍，节拍顺序与镜号顺序不一致"
                    % (label, sid)))
            prev_order = max(prev_order, pos)
    for scene, bases in scene_bases.items():
        if not bases:
            continue
        missing = [i for i in range(1, max(bases) + 1) if i not in bases]
        if missing:
            findings.append(Finding(
                "K13", DOC_FILES["01"], 0,
                "场%s 节拍号不连续，缺 %s"
                % (scene, "、".join("B%d" % i for i in missing))))
    for sid, bids in claims.items():
        for bid in bids:
            if bid not in beat_to_shot:
                findings.append(Finding(
                    "K13", DOC_FILES["01"], 0,
                    "镜%s 认领的 %s 不在场次节拍表" % (sid, bid)))
            elif beat_to_shot[bid] != sid:
                findings.append(Finding(
                    "K13", DOC_FILES["01"], 0,
                    "镜%s 认领 %s，但节拍表登记为镜%s（双向不一致）"
                    % (sid, bid, beat_to_shot[bid])))
    for row in _story_rows(project) or []:
        raw = row.cells.get("镜号", "").strip()
        if VOIDED_RE.match(raw):
            continue
        m = SHOT_ID_RE.match(raw)
        if not m:
            continue
        line = cell(row, "台词/字幕", "台词").strip()
        if line and line not in ("—", "-", "–") and not claims.get(m.group(1)):
            findings.append(Finding(
                "K13", DOC_FILES["01"], row.line,
                "镜%s 有台词但未认领节拍（认领节拍须写 B 编号，不能是 —）"
                % m.group(1)))
    return findings


# ------------------------------------------------------------------ K14 钩子 + 预算

def gate_k14(project: Project, partial: bool) -> List[Finding]:
    if not _beat_enabled(project):
        return []
    rows = _beat_rows(project)
    if rows is None:
        return []
    findings: List[Finding] = []
    hooks: List[Tuple[int, str]] = []
    endings: List[Tuple[int, str]] = []
    closed = _kv_lookup(project.section("01", "整体方案"), "结尾模式") == "闭合"
    ending_label = "【收束】或【余韵】" if closed else "【悬念】"
    for i, row in enumerate(rows):
        mark = cell(row, "标记")
        bid = cell(row, "节拍号").strip()
        if "钩子" in mark:
            hooks.append((i, bid))
        if closed:
            endings.extend((i, bid) for _ in re.finditer(r"【(?:收束|余韵)】", mark))
        elif "悬念" in mark:
            endings.append((i, bid))
    if len(hooks) != 1:
        findings.append(Finding(
            "K14", DOC_FILES["01"], 0,
            "须恰好一个【钩子】标记（当前 %d 个）" % len(hooks)))
    elif hooks[0][0] >= 3:
        findings.append(Finding(
            "K14", DOC_FILES["01"], 0,
            "钩子在第 %d 拍（%s），须落在前 3 拍"
            % (hooks[0][0] + 1, hooks[0][1])))
    if len(endings) != 1:
        findings.append(Finding(
            "K14", DOC_FILES["01"], 0,
            "须恰好一个%s标记（当前 %d 个）" % (ending_label, len(endings))))
    elif endings[0][0] != len(rows) - 1:
        index, bid = endings[0]
        findings.append(Finding(
            "K14", DOC_FILES["01"], 0,
            "%s在第 %d 拍（%s），须在末拍（第 %d 拍）"
            % (ending_label, index + 1, bid, len(rows))))

    target = _parse_seconds(_kv_value(project, "总时长", "目标时长"))
    if target is None:
        findings.append(Finding(
            "K14", DOC_FILES["01"], 0,
            "未找到「总时长/目标时长」——K14 无法核对时长预算"))
        return findings

    chars = 0
    action = 0
    beat_secs: Dict[str, float] = {}
    est_sum = 0.0
    action_est = 0.0
    est_ok = bool(rows)
    for row in rows:
        raw_chars = cell(row, "台词字数").strip()
        try:
            chars += int(float(raw_chars or 0))
        except ValueError:
            findings.append(Finding(
                "K14", DOC_FILES["01"], row.line,
                "节拍%s 的台词字数不是数字（%s）"
                % (cell(row, "节拍号").strip(), raw_chars)))
        is_action = "动作" in cell(row, "类型")
        if is_action:
            action += 1
        sec = _parse_float(cell(row, "估算秒"))
        if sec is None:
            est_ok = False
        else:
            est_sum += sec
            if is_action:
                action_est += sec
            sid = " ".join(REF_SHOT_RE.findall(cell(row, "认领镜号")))
            beat_secs[sid] = beat_secs.get(sid, 0.0) + sec
    has_est = est_ok and bool(rows)
    dialogue_sec = float(math.ceil(chars / 4.0))
    action_sec = action * 2.5
    formula_estimate = dialogue_sec + action_sec
    # 预算合计（核对「预计总时长」声明）：只按预算口径，不使用实际时间轴
    budget_estimate = est_sum if has_est else formula_estimate
    # 校验合计（上限/目标校验）：实际时间轴 > 估算秒合计 > 旧公式
    actual_timeline = _parse_seconds(_kv_value(project, "实际时间轴合计"))
    if actual_timeline is not None:
        check_estimate, estimate_source = actual_timeline, "实际时间轴"
    elif has_est:
        check_estimate, estimate_source = est_sum, "估算秒合计"
    else:
        check_estimate, estimate_source = formula_estimate, "公式"
    raw_tol = _kv_value(project, "时长容差")
    pct_m = re.search(r"(\d+(?:\.\d+)?)\s*%", raw_tol)
    pct = float(pct_m.group(1)) if pct_m else 15.0
    tolerance = max(target * pct / 100.0, 2.5)
    mode = _kv_value(project, "时长模式") or ""
    upper_only = ("上限" in mode) or ("范围" in mode)
    if upper_only:
        # 上限档（V3.16/V3.23）：只要求不超上限，不强制卡到目标值——防为凑时长删情节
        limit = _parse_seconds(_kv_value(project, "时长上限"))
        if limit is None:
            limit = target
        if check_estimate > limit + 1.0:
            findings.append(Finding(
                "K14", DOC_FILES["01"], 0,
                "时长超上限：%s %.1fs > 上限 %.1fs（上限档只查不超，不要求凑满）"
                % (estimate_source, check_estimate, limit)))
        final_sec = _parse_seconds(_kv_value(project, "成片时长"))
        forced_cap = _parse_seconds(_kv_value(project, "时长上限"))
        if final_sec is not None and forced_cap is not None and final_sec > forced_cap + 0.5:
            findings.append(Finding(
                "K14", DOC_FILES["01"], 0,
                "成片时长 %.1fs > 时长上限 %.1fs + 0.5s（上限档成片须不超上限）"
                % (final_sec, forced_cap)))
    elif abs(check_estimate - target) > tolerance:
        findings.append(Finding(
            "K14", DOC_FILES["01"], 0,
            "时长预算不通过：%s %.1fs，目标 %.1fs，差 %.1fs > 容差 %.1fs"
            % (estimate_source, check_estimate, target,
               abs(check_estimate - target), tolerance)))
    declared = {
        "台词秒数": _parse_float(_kv_value(project, "台词秒数")),
        "动作秒数": _parse_float(_kv_value(project, "动作秒数")),
        "预计总时长": _parse_float(_kv_value(project, "预计总时长")),
    }
    actual = {
        "台词秒数": dialogue_sec,
        "动作秒数": action_est if has_est else action_sec,
        "预计总时长": budget_estimate,
    }
    for key, value in declared.items():
        if value is not None and abs(value - actual[key]) > 1.0:
            findings.append(Finding(
                "K14", DOC_FILES["01"], 0,
                "时长预算表「%s」写 %.1fs，按节拍表重算 %.1fs（差 >1s）"
                % (key, value, actual[key])))

    shot_secs = _shot_seconds(project)
    for sid, total in beat_secs.items():
        cap = shot_secs.get(sid)
        if cap is not None and total > cap + 2.5:
            findings.append(Finding(
                "K14", DOC_FILES["01"], 0,
                "镜%s 认领的节拍合计 %.1fs > 生成时长 %.1fs + 2.5s（须拆镜或减拍）"
                % (sid, total, cap)))
    return findings


# ------------------------------------------------------------------ K15/K16 竖屏短剧

SHORT_FORM = "竖屏"

# 付费墙落位区间（与 short-drama-market.md 一致；自定义集数不做区间校验）
WALL_RANGES: Dict[int, List[Tuple[int, int]]] = {
    60: [(8, 11), (21, 24), (41, 44)],
    80: [(10, 15), (28, 32), (55, 58)],
    100: [(13, 19), (35, 40), (68, 73)],
    30: [(4, 6), (10, 12), (20, 22)],
    40: [(5, 8), (14, 16), (27, 29)],
    50: [(7, 10), (17, 20), (34, 37)],
}
FORMAT_TOTALS: Dict[str, set] = {
    "standard": {60, 80, 100},
    "long": {30, 40, 50},
    "manju": {60, 80, 100},
}
UNIT_CAP: Dict[str, int] = {"standard": 30, "long": 15, "manju": 30}
OS_CAP: Dict[str, int] = {"standard": 1, "long": 2, "manju": 1}
OS_LEN: Dict[str, int] = {"standard": 25, "long": 30, "manju": 20}
VO_CAP = 1
VO_LEN = 12

_UNIT_RE = re.compile(
    r"([A-Za-z])\s*[（(]\s*(\d+)\s*[-–—~至]\s*(\d+)\s*[)）]")
_SPAN_RE = re.compile(r"(\d+)\s*[-–—~至]\s*(\d+)")
_VO_LINE_RE = re.compile(
    r"^(内心独白|独白|心声|旁白|画外音|画面字幕|字幕)"
    r"(（[^）]*）|\([^)]*\))?\s*[:：]\s*(.+)$")
# vigen 既有 [VO] 记法：不区分独白/旁白，按内心独白口径计（更宽松，防误伤）
_VO_BRACKET_RE = re.compile(r"^\[VO\]\s*[:：]?\s*(.+)$", re.I)


def _parent_series_doc(project: Project) -> Optional[List[str]]:
    """系列项目：ep01/ 的上一级是 00_剧情状态.md（check 在单集目录跑）。"""
    p = project.root.resolve().parent / DOC_FILES["00"]
    if not p.is_file():
        return None
    try:
        return p.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def _meta_value(project: Project, *keys: str) -> str:
    """在 00/01 的「项 | 值」表里按首列关键字取值。

    查找顺序：本目录 00 → 上一级系列 00（单集目录跑 check）→ 本目录 01。
    """
    docs = [project.doc("00"), _parent_series_doc(project), project.doc("01")]
    for lines in docs:
        for _no, header, body in iter_tables(lines or []):
            if len(header) < 2 or "项" not in header[0] or "值" not in header[1]:
                continue
            for _ln, cells in body:
                if len(cells) < 2:
                    continue
                name = cells[0].strip("* ").strip()
                if any(k in name for k in keys):
                    value = cells[1].strip()
                    if value:
                        return value
    return ""


def _has_series_meta(project: Project) -> bool:
    return (project.doc("00") is not None
            or _parent_series_doc(project) is not None)


_PLACEHOLDER_RE = re.compile(r"[{}]")
_MENU_FIELDS = ("平台", "档位", "流派", "备案类别")


def _is_placeholder(value: str) -> bool:
    """模板占位（含花括号）不算已填；`—` 也不算。"""
    v = (value or "").strip()
    return bool(_PLACEHOLDER_RE.search(v)) or v in ("—", "-", "–")


def _filled(value: Optional[str]) -> bool:
    return bool(value) and not _is_placeholder(value)


def _form_state(project: Project) -> str:
    """叙事形态三态：short / film / ambiguous / auto。

    - 未填 / — → auto（旧项目与电影化项目静默跳过）
    - 「非竖屏短剧（电影化）」→ film（否定写法不误判）
    - 同时含「竖屏短剧」与「电影化」→ ambiguous（模板菜单未选定，K15 报错）
    """
    raw = _meta_value(project, "叙事形态").strip()
    if not raw:
        return "auto"
    if _is_placeholder(raw):
        if "竖屏" in raw and "电影化" in raw:
            return "ambiguous"
        if "竖屏" in raw:
            return "short"
        if "电影化" in raw:
            return "film"
        return "auto"
    if re.search(r"(非|不是|不用|不要)\s*竖屏", raw):
        return "film"
    has_short = "竖屏" in raw
    has_film = "电影化" in raw
    if has_short and has_film:
        return "ambiguous"
    if has_short:
        return "short"
    if has_film:
        return "film"
    return "auto"


def _short_form(project: Project) -> bool:
    return _form_state(project) == "short"


def _format_state(project: Project) -> str:
    """档位三态：standard / long / manju / ambiguous / bad / 空。"""
    raw = _meta_value(project, "档位").strip()
    if not raw:
        return ""
    hits = [k for k in ("标准档", "长档", "漫剧档") if k in raw]
    if len(hits) > 1:
        return "ambiguous"
    if _is_placeholder(raw):
        return ""
    if not hits:
        return "bad"
    return {"标准档": "standard", "长档": "long", "漫剧档": "manju"}[hits[0]]


def _short_format(project: Project) -> str:
    state = _format_state(project)
    return state if state in ("standard", "long", "manju") else ""


def _parse_int(text: str) -> Optional[int]:
    m = re.search(r"(\d+)", text or "")
    return int(m.group(1)) if m else None


def _parse_units(text: str) -> List[Tuple[str, int, int]]:
    """'A(1-25) / B(26-52)' → [('A',1,25),('B',26,52)]；无字母标签时按出现顺序编号。"""
    out = [(m.group(1), int(m.group(2)), int(m.group(3)))
           for m in _UNIT_RE.finditer(text or "")]
    if out:
        return out
    return [("单元%d" % (i + 1), int(m.group(1)), int(m.group(2)))
            for i, m in enumerate(_SPAN_RE.finditer(text or ""))]


_WALL_SPLIT = re.compile(r"(一级|二级|三级)")


def _parse_walls(text: str) -> Dict[int, int]:
    """'一级墙 第12集 / 二级墙 第30集' → {1:12, 2:30}。

    按层级词切段逐段取首个数字——禁止跨层吞数（「一级墙 无 / 二级墙 第10集」
    不能把 10 算成一级墙）。
    """
    level = {"一级": 1, "二级": 2, "三级": 3}
    parts = _WALL_SPLIT.split(text or "")
    out: Dict[int, int] = {}
    for i in range(1, len(parts) - 1, 2):
        m = re.search(r"(\d+)", parts[i + 1])
        if m:
            out[level[parts[i]]] = int(m.group(1))
    return out


def _is_no_wall(text: str) -> bool:
    """「无」「无付费墙」「无（广告分账）」→ 无墙；含墙位数字或「一级…」不算。"""
    v = (text or "").strip()
    return v.startswith("无") and not re.search(r"\d", v) and "第" not in v


def _wall_bounds(total: int, variant: str) -> Optional[List[Tuple[int, int]]]:
    """按变体放宽付费墙区间：投流前置只放宽一级墙；治愈系后置整体 +3 集。"""
    base = WALL_RANGES.get(total)
    if not base:
        return None
    out = list(base)
    if variant == "投流前置":
        out[0] = (3, 8)
    elif variant == "治愈系后置":
        out = [(lo + 2, hi + 3) for lo, hi in out]
    return out


def _vo_kind_body(line: str) -> Optional[Tuple[str, str]]:
    """独白/旁白行 → ('os'|'vo', 内容)；兼容 [VO] 记法（按 os 计）。"""
    s = line.strip()
    m = _VO_LINE_RE.match(s)
    if m:
        return ("os" if m.group(1) in ("内心独白", "独白", "心声") else "vo",
                m.group(3))
    m = _VO_BRACKET_RE.match(s)
    if m:
        return ("os", m.group(1))
    return None


def _field_body(lines: List[str], *names: str) -> Optional[str]:
    """【字段】同行的值；值在下一行时取首个非空行。字段不存在返回 None。"""
    for i, ln in enumerate(lines):
        s = ln.strip()
        for name in names:
            marker = "【%s】" % name
            if marker not in s:
                continue
            body = s.split(marker, 1)[1].lstrip("：: ").strip()
            if body:
                return body
            for nxt in lines[i + 1:]:
                t = nxt.strip()
                if not t:
                    continue
                return "" if t.startswith("【") else t
            return ""
    return None


def gate_k15(project: Project, partial: bool) -> List[Finding]:
    """短剧立项单一致性：必填字段 / 档位集数 / 单元划分 / 付费墙落位。"""
    state = _form_state(project)
    if state in ("auto", "film"):
        return []
    key = "00" if _has_series_meta(project) else "01"
    file_name = DOC_FILES[key]
    findings: List[Finding] = []

    if state == "ambiguous":
        findings.append(Finding(
            "K15", file_name, 0,
            "叙事形态未选定：值同时含「竖屏短剧」与「电影化」（不要保留模板菜单）"))

    base_fields = ("平台", "档位", "总集数", "赛道", "流派", "情绪契约", "备案类别")
    for name in base_fields:
        value = _meta_value(project, name)
        if not value or _is_placeholder(value):
            findings.append(Finding(
                "K15", file_name, 0,
                "短剧立项单缺「%s」或仍是模板占位" % name))
        elif name in _MENU_FIELDS and " / " in value:
            findings.append(Finding(
                "K15", file_name, 0,
                "「%s」未选定（值含多个选项：%s）" % (name, value)))

    fmt_state = _format_state(project)
    if fmt_state == "ambiguous":
        findings.append(Finding(
            "K15", file_name, 0,
            "档位未选定：值同时含多个档位（%s）"
            % _meta_value(project, "档位")))
    elif fmt_state == "bad":
        findings.append(Finding(
            "K15", file_name, 0,
            "档位「%s」无法识别（须含 标准档/长档/漫剧档）"
            % _meta_value(project, "档位")))

    raw_total = _meta_value(project, "总集数")
    total = None if _is_placeholder(raw_total) else _parse_int(raw_total)
    if total is None or total <= 0:
        findings.append(Finding(
            "K15", file_name, 0, "总集数不是正整数或仍是模板占位"))
        return findings

    fmt = _short_format(project)
    if fmt:
        known = FORMAT_TOTALS[fmt]
        all_known = set().union(*FORMAT_TOTALS.values())
        if total in all_known and total not in known:
            findings.append(Finding(
                "K15", file_name, 0,
                "总集数 %d 不属于「%s」的集数档（%s）"
                % (total, {"standard": "标准档", "long": "长档",
                           "manju": "漫剧档"}[fmt],
                   "/".join(str(x) for x in sorted(known)))))

    if total <= 1:
        return findings

    emotion_flow = "情绪流" in _meta_value(project, "流派")
    raw_units = _meta_value(project, "单元划分")
    if not raw_units or _is_placeholder(raw_units):
        if emotion_flow:
            findings.append(Finding(
                "K15", file_name, 0,
                "情绪流项目缺「单元划分」（剧情流可写「—」）"))
    else:
        units = _parse_units(raw_units)
        if not units:
            findings.append(Finding(
                "K15", file_name, 0,
                "单元划分无法解析（写法：A(1-25) / B(26-52)）"))
        else:
            cap = UNIT_CAP.get(fmt, 30)
            prev_end = 0
            for label, start, end in units:
                if start != prev_end + 1:
                    findings.append(Finding(
                        "K15", file_name, 0,
                        "单元划分不连续：单元%s 起点第%d集，上一单元终点第%d集"
                        % (label, start, prev_end)))
                if end < start:
                    findings.append(Finding(
                        "K15", file_name, 0,
                        "单元%s 区间 %d-%d 非法" % (label, start, end)))
                if end - start + 1 > cap:
                    findings.append(Finding(
                        "K15", file_name, 0,
                        "单元%s 跨 %d 集 > 上限 %d（单矛盾硬帽）"
                        % (label, end - start + 1, cap)))
                prev_end = max(prev_end, end)
            if prev_end != total:
                findings.append(Finding(
                    "K15", file_name, 0,
                    "单元划分止于第%d集，与总集数 %d 不一致"
                    % (prev_end, total)))

    raw_variant = _meta_value(project, "付费墙变体")
    variant = "标准"
    if _is_placeholder(raw_variant):
        findings.append(Finding(
            "K15", file_name, 0,
            "付费墙变体未选定（仍是模板占位）"))
    elif "投流" in raw_variant:
        variant = "投流前置"
    elif "后置" in raw_variant or "治愈" in raw_variant:
        variant = "治愈系后置"
    elif "无墙" in raw_variant or "广告" in raw_variant:
        variant = "无墙"

    raw_walls = _meta_value(project, "付费墙落位")
    if not raw_walls or _is_placeholder(raw_walls):
        findings.append(Finding(
            "K15", file_name, 0,
            "短剧立项单缺「付费墙落位」或仍是模板占位"))
    elif variant == "无墙":
        if not _is_no_wall(raw_walls):
            findings.append(Finding(
                "K15", file_name, 0,
                "付费墙变体=无墙，但「付费墙落位」填了具体墙位"))
    elif _is_no_wall(raw_walls):
        pass  # 广告分账无付费墙
    else:
        walls = _parse_walls(raw_walls)
        ranges = _wall_bounds(total, variant)
        for level, label in ((1, "一级"), (2, "二级"), (3, "三级")):
            if level not in walls:
                findings.append(Finding(
                    "K15", file_name, 0,
                    "付费墙落位缺「%s墙 第N集」" % label))
                continue
            if not (1 <= walls[level] <= total):
                findings.append(Finding(
                    "K15", file_name, 0,
                    "%s墙 第%d集 超出总集数 %d"
                    % (label, walls[level], total)))
                continue
            if ranges and not (ranges[level - 1][0] <= walls[level]
                               <= ranges[level - 1][1]):
                findings.append(Finding(
                    "K15", file_name, 0,
                    "%s墙 第%d集 不在总集数 %d 的允许区间 %d~%d（变体：%s）"
                    % (label, walls[level], total,
                       ranges[level - 1][0], ranges[level - 1][1], variant)))
    return findings


def gate_k16(project: Project, partial: bool) -> List[Finding]:
    """短剧集结构：结算/断章/长档中段小钩 + 独白旁白配额与位置。"""
    if not _short_form(project):
        return []
    lines = project.doc("01")
    if lines is None:
        # --partial：缺文档静默跳过（与 K1/K13 同口径）；全量校验才报缺文件
        if partial:
            return []
        return [Finding(
            "K16", DOC_FILES["01"], 0,
            "叙事形态=竖屏短剧但缺 01 文件，无法核对本集结构")]
    fmt = _short_format(project) or "standard"
    findings: List[Finding] = []

    settlement = _field_body(lines, "本集结算")
    if not _filled(settlement):
        findings.append(Finding(
            "K16", DOC_FILES["01"], 0,
            "【本集结算】缺失或未填（空/模板占位）——须写主角可见反将 + 反派为本次施压付代价"))

    break_body = _field_body(lines, "本集断章卡点", "本集断章")
    if not _filled(break_body):
        findings.append(Finding(
            "K16", DOC_FILES["01"], 0,
            "【本集断章卡点】缺失或未填（空/模板占位）——每集末拍必须是断章公式之一"))

    if fmt == "long":
        mid = _field_body(lines, "本集中段小钩", "中段小钩")
        if not _filled(mid):
            findings.append(Finding(
                "K16", DOC_FILES["01"], 0,
                "【本集中段小钩】缺失或未填（空/模板占位）——长档 ≈90 秒处必设新信息/新威胁"))

    os_cap = OS_CAP.get(fmt, 1)
    os_len = OS_LEN.get(fmt, 25)
    os_count = 0
    vo_count = 0
    prev_vo = False
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        entry = _vo_kind_body(s)
        if entry is None:
            prev_vo = False
            continue
        kind, body = entry
        clean = re.sub(r"[\s，。！？；：、…—\-·“”\"'‘’（）()《》!?.,]", "", body)
        if kind == "os":
            os_count += 1
            if len(clean) > os_len:
                findings.append(Finding(
                    "K16", DOC_FILES["01"], 0,
                    "内心独白单处 %d 字 >%d（只写具体的账）"
                    % (len(clean), os_len)))
        else:
            vo_count += 1
            if len(clean) > VO_LEN:
                findings.append(Finding(
                    "K16", DOC_FILES["01"], 0,
                    "旁白/字幕单处 %d 字 >%d" % (len(clean), VO_LEN)))
        if prev_vo:
            findings.append(Finding(
                "K16", DOC_FILES["01"], 0,
                "连续两条独白/旁白（禁连排）"))
        prev_vo = True

    if os_count > os_cap:
        findings.append(Finding(
            "K16", DOC_FILES["01"], 0,
            "内心独白 %d 处 > %d（%s配额）"
            % (os_count, os_cap, fmt)))
    if vo_count > VO_CAP:
        findings.append(Finding(
            "K16", DOC_FILES["01"], 0,
            "旁白/字幕 %d 处 > %d" % (vo_count, VO_CAP)))

    break_idx = next((i for i, ln in enumerate(lines)
                      if "【本集断章" in ln), None)
    if break_idx is not None:
        for j in range(break_idx - 1, -1, -1):
            s = lines[j].strip()
            if not s:
                continue
            if _vo_kind_body(s):
                findings.append(Finding(
                    "K16", DOC_FILES["01"], 0,
                    "独白/旁白紧贴断章收尾（断章必须落在画面/事件上）"))
            break
    return findings


# ------------------------------------------------------------------ K17 提示词卫生

MUSIC_WORDS_RE = re.compile(
    r"音乐|配乐|旋律|节拍|和声|音符|伴奏|演唱|哼唱|吟唱|节奏性|节奏点|BGM",
    re.I)
_QUOTE_STRIP_RE = re.compile(r'"[^"]*"|“[^”]*”|「[^」]*」|『[^』]*』')
_TIME_RANGE_ANY_RE = re.compile(
    r"^\s*\d+(?:\.\d+)?\s*s?\s*[–\-—~～至]\s*\d+(?:\.\d+)?\s*s?\s*(?:[｜|]|\s+镜头)")
_CUT_LINE_RE = re.compile(
    r"^\s*\d+(?:\.\d+)?\s*s?\s*"
    r"(HARD CUT|硬切|相似动作|前景遮挡|形状匹配|甩镜|闪白|匹配剪辑|"
    r"叠化|淡入淡出|闪黑|缩放|划像|转场)(?:\s|（|\()", re.I)
_CONTINUITY_NEG_RE = re.compile(
    r"瞬移|换位|消失|重复|状态|teleport|swapp|disappear|duplicate|continuity",
    re.I)
_WALK_STOPS = (
    "\nACTIVE REFERENCES", "\n**ACTIVE REFERENCES",
    "\nCONTINUITY RULE", "\n**CONTINUITY",
    "\n出场人物", "\n**出场人物",
    "\nFORMAT", "\n**FORMAT",
    "\n【", "\n## ",
)


def _drop_negative_section(items: List[Tuple[int, str]]) -> List[Tuple[int, str]]:
    """K17 跳过明确标记的【负面提示词】节（V3.22：负向字段不是正向正文）。"""
    out: List[Tuple[int, str]] = []
    inside = False
    for no, ln in items:
        s = ln.strip()
        if s.startswith("【负面提示词】") or s.upper().startswith("NEGATIVE PROMPT"):
            inside = True
            continue
        if inside:
            if s.startswith("【") or s.startswith("## "):
                inside = False
            else:
                continue
        out.append((no, ln))
    return out


def _k17_prompt_lines(lines: Optional[List[str]]) -> List[Tuple[int, str]]:
    """只取提示词正文：有代码围栏时取围栏内；否则排除 > 说明、# 标题、| 表格。

    V3.22.1：负向节按**每个围栏块**单独丢弃——否则一个段落的【负面提示词】
    会把同一文件后续段落的正文全部吞掉。
    """
    if lines is None:
        return []
    text = "\n".join(lines)
    if "```" in text:
        out: List[Tuple[int, str]] = []
        current: List[Tuple[int, str]] = []
        inside = False
        for no, ln in enumerate(lines, start=1):
            if ln.strip().startswith("```"):
                if inside and current:
                    out.extend(_drop_negative_section(current))
                    current = []
                inside = not inside
                continue
            if inside:
                current.append((no, ln))
        if inside and current:
            out.extend(_drop_negative_section(current))
        if out:
            return out
    return _drop_negative_section([
        (no, ln) for no, ln in enumerate(lines, start=1)
        if not ln.strip().startswith((">", "#", "|"))])


def _prompt_body_lines(lines: Optional[List[str]]) -> List[Tuple[int, str]]:
    """A17 参考契约用：只取提示词正文，但不丢弃负向节（与 check.mjs 对齐）。"""
    if lines is None:
        return []
    if "```" in "\n".join(lines):
        out: List[Tuple[int, str]] = []
        inside = False
        for no, ln in enumerate(lines, start=1):
            if ln.strip().startswith("```"):
                inside = not inside
                continue
            if inside:
                out.append((no, ln))
        if out:
            return out
    return [(no, ln) for no, ln in enumerate(lines, start=1)
            if not ln.strip().startswith((">", "#", "|"))]


def _ir_soundscape_tail(prompt_text: str) -> Optional[str]:
    """IR 块 overall_soundscape 字段的末尾内容；非 IR 块返回 None。

    行内写法（overall_soundscape: xxx）与分行写法都支持；字段名按完整名匹配
    （`…_note:` 等同前缀不算），可带缩进；字段止于下一个顶层字段或 [Shot] 行，
    **带时间标记的声音续行（[00:02.000] …）属于本字段**（审查反馈）。
    台词 <d> 里的收尾句不属于本字段。
    """
    if not re.search(r"(?m)^\s*overall_soundscape\s*[:：]", prompt_text):
        return None
    body: List[str] = []
    inside = False
    for ln in prompt_text.splitlines():
        s = ln.strip()
        if s == "overall_soundscape" or re.match(r"^overall_soundscape\s*[:：]", s):
            inside = True
            rest = re.sub(r"^overall_soundscape\s*[:：]?\s*", "", s)
            if rest:
                body.append(rest)
            continue
        if inside:
            if _IR_FIELD_BOUNDARY_RE_K17.match(s) or s.startswith("[Shot"):
                break
            if s:
                body.append(s)
    return " ".join(body)


def gate_k17(project: Project, partial: bool) -> List[Finding]:
    """K17 提示词卫生（V3.17，默认门）。

    ① 04/03 正文不出现音乐类词（台词引号内除外）
    ② 04 无台词段须含「无台词/无旁白/无人声」声明
    ③ 04 有声音节的段落须有正向收尾「没有第二种声音，也没有任何持续声底」
    """
    findings: List[Finding] = []
    for key in ("04", "03"):
        lines = project.doc(key)
        if lines is None:
            continue
        for no, ln in _k17_prompt_lines(lines):
            stripped = _QUOTE_STRIP_RE.sub("", ln)
            m = MUSIC_WORDS_RE.search(stripped)
            if m:
                findings.append(Finding(
                    "K17", DOC_FILES[key], no,
                    "提示词正文出现音乐类词「%s」——改为正向声音白名单"
                    "（V3.16：写音乐词会诱导音乐层）" % m.group(0)))

    lines = project.doc("04")
    if lines is not None:
        for block in blocks(lines, only_segments=True):
            block_lines = [t for _, t in block]
            prompt_text = "\n".join(t for _, t in _k17_prompt_lines(block_lines))
            has_dialogue = bool(dialogue_quotes(block_lines))
            if not has_dialogue and not re.search(r"无台词|无旁白|无人声", prompt_text):
                findings.append(Finding(
                    "K17", DOC_FILES["04"], block[0][0],
                    "无台词段缺「无台词/无旁白/无人声」首行声明（V3.16）"))
            has_ir_sound = bool(re.search(r"(?m)^\s*overall_soundscape\s*[:：]", prompt_text))
            if has_ir_sound or re.search(r"AUDIO|声音", prompt_text):
                tail = _ir_soundscape_tail(prompt_text)
                if has_ir_sound:
                    # 声音字段存在就必须按字段末尾核验，不回退全文搜索
                    ok = tail is not None and tail.rstrip("。. \t").endswith(
                        "没有第二种声音，也没有任何持续声底")
                else:
                    ok = ("没有第二种声音" in prompt_text
                          and "没有任何持续声底" in prompt_text)
                if not ok:
                    findings.append(Finding(
                        "K17", DOC_FILES["04"], block[0][0],
                        "声音节缺正向收尾「没有第二种声音，也没有任何持续声底」"
                        "（V3.16——两个半句缺一不可，且须是声音字段的结尾）"))
    return findings


# ------------------------------------------------------------------ A21 可拍摄性（opt-in 审计）
# 词表是「地板」不是「天花板」：只收高置信的文学化标记，宁可漏报也不误拦。
# 实测校准：全库 04 夹具 0 命中；「只见」因白名单句「画面只见…」被剔除。
A21_GROUPS: List[Tuple[str, Tuple[str, ...]]] = [
    ("心理/内省", (
        "心里", "心中", "内心", "心底", "心头", "脑海", "思绪", "念头", "心情",
        "潜意识", "意识到", "明白过来", "心想", "暗想", "回忆起", "感到", "感觉到")),
    ("文学比喻", (
        "仿佛", "宛如", "犹如", "好似", "宛若", "如同", "像是")),
    ("旁白/宿命", (
        "殊不知", "不禁", "此时此刻", "命运", "灵魂", "宿命", "注定")),
    ("抽象氛围", (
        "气氛", "弥漫", "笼罩", "涌上", "袭来", "充斥着", "五味杂陈", "难以言说")),
    ("评价性成语", (
        "若有所思", "意味深长", "表情复杂", "眼神复杂", "百感交集")),
]
A21_THRESHOLD = 3  # 同一段内 ≥3 个不同词 = 正文已被文学化叙述占领，按整段问题处理


_A21_SECTION_RE = re.compile(
    r"^(SCENE CONTEXT|ACTIVE REFERENCES|CONTINUITY RULE|FORMAT|CAMERA / EDITING|"
    r"AUDIO|LIGHTING|NO|PERFORMANCE LOCK|FACE LOCK|ENDING FRAME)\b")
_A21_LOCK_RE = re.compile(r"^[^：:]{0,8}锁[：:]")


def _a21_body_lines(block: List[Tuple[int, str]]) -> List[Tuple[int, str]]:
    """段内提示词正文（保留文件绝对行号）。

    跳过：负面提示词节、元信息块（【…】与表格行）、锁定清单（X锁：字段与
    PERFORMANCE LOCK / FACE LOCK 块）——情绪弧线按规则留在锁里，锁不是正文
    （prompt-video 0.14），A21 不扫。有围栏时只取围栏内；无围栏时整块按正文，
    但锁与元信息过滤两条路径共用（审查反馈 2026-12-02 第 2 轮）。
    """
    out: List[Tuple[int, str]] = []
    cur: List[Tuple[int, str]] = []
    in_lock = False  # PERFORMANCE LOCK / FACE LOCK 块（内容不是拍摄指令）
    has_fence = any(t.strip().startswith("```") for _no, t in block)
    inside = not has_fence  # 无围栏：整块都算正文
    for no, text in block:
        s = text.strip()
        if s.startswith("```"):
            if inside and cur:
                out.extend(_drop_negative_section(cur))
                cur = []
            inside = not inside
            in_lock = False
            continue
        if not inside:
            continue
        if not has_fence and s.startswith((">", "#", "|")):
            continue
        if _A21_SECTION_RE.match(s) and s.split()[0] in ("PERFORMANCE", "FACE"):
            in_lock = True
            continue
        if in_lock:
            if not s or _A21_SECTION_RE.match(s) or s.startswith(("【", "#")) \
                    or _TIME_RANGE_ANY_RE.match(s):
                in_lock = False
            else:
                continue
        if s.startswith(("【", "|")) or _A21_LOCK_RE.match(s):
            continue
        cur.append((no, text))
    if inside and cur:
        out.extend(_drop_negative_section(cur))
    return out


def gate_a21(project: Project, partial: bool) -> List[Finding]:
    """A21 可拍摄性（opt-in）：04 正文里的心理描写 / 文学比喻 / 旁白口吻。

    判据是「摄影机拍不拍得到」：`心里一沉`、`仿佛`、`殊不知` 没有对应画面，
    模型只能自行脑补——这是提示词写成小说、生成结果跑偏的主要来源。
    规则全文在 prompt-video 0.14；本门只是它的机械地板。
    """
    findings: List[Finding] = []
    lines = project.doc("04")
    if lines is None:
        return findings
    units = blocks(lines, only_segments=True)
    if not units:  # 骨架 B 单镜项目没有「段落」标题，按整篇当一段查
        units = [[(no, text) for no, text in enumerate(lines, start=1)]]
    for block in units:
        hits: List[Tuple[int, str, str]] = []
        for no, text in _a21_body_lines(block):
            stripped = strip_dialogue_content(text)
            for label, words in A21_GROUPS:
                for word in words:
                    if word in stripped:
                        hits.append((no, label, word))
        distinct = {word for _no, _label, word in hits}
        if not distinct:
            continue
        blocking = len(distinct) >= A21_THRESHOLD
        prefix = "" if blocking else "建议："  # 1-2 个词只提醒，不拦
        for no, label, word in hits[:4]:
            findings.append(Finding(
                "A21", DOC_FILES["04"], no,
                prefix + "正文出现%s词「%s」——改写成摄影机拍得到的动作/物件/声音"
                "（可拍摄三问见 prompt-video 0.14）" % (label, word),
                blocking=blocking))
        if blocking:
            findings.append(Finding(
                "A21", DOC_FILES["04"], block[0][0],
                "本段命中 %d 个文学化词，按小说化正文处理——整段重写成可见动作链，"
                "不做逐词替换" % len(distinct)))
    return findings


# ------------------------------------------------------------------ A16 先锁后写（opt-in 审计）
def _style_bible(project: Project) -> str:
    parts = []
    for _no, ln in project.section("02", "风格圣经"):
        s = ln.strip()
        if not s or s.startswith((">", "|", "#")):
            continue
        parts.append(s)
    text = " ".join(parts).strip()
    return "" if "{" in text or "}" in text else text


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _scene_persistent(project: Project) -> str:
    for _no, _header, body in iter_tables(project.doc("02") or []):
        for _ln, cells in body:
            if len(cells) >= 2 and "持续在场要素" in cells[0]:
                value = cells[1].strip()
                if value and not _is_placeholder(value):
                    return value
    return ""


def gate_a16(project: Project, partial: bool) -> List[Finding]:
    """A16 先锁后写（opt-in 审计）：只做机械可判定的子集。

    ① 04 每个段落须含 02 风格圣经逐字（风格三件套之一）
    ② 01「入画道具」列的 REF-id 须在 03/02 登记
    ③ 02 有持续在场要素时，04 须出现「始终在场」或「全程不出现」
    技术动作/朝向三要素仍为人工核对。
    """
    findings: List[Finding] = []
    bible = _style_bible(project)
    if bible and project.doc("04") is not None:
        target = _norm_ws(bible)
        for block in blocks(project.doc("04"), only_segments=True):
            body = _norm_ws("\n".join(t for _, t in block))
            if target not in body:
                findings.append(Finding(
                    "A16", DOC_FILES["04"], block[0][0],
                    "段落缺风格圣经逐字句（A16 风格三件套——02 已登记：%s…）"
                    % bible[:30]))

    if project.doc("01") is not None:
        rows = table_rows(project.doc("01"), ("镜号",), aliases=STORY_ALIASES)
        if rows and any("入画道具" in key for key in rows[0].cells):
            doc03 = "\n".join(project.doc("03") or [])
            doc02 = "\n".join(project.doc("02") or [])
            for row in rows:
                raw = cell(row, "入画道具").strip()
                if not raw or raw in ("—", "-", "–"):
                    continue
                ids = re.findall(r"REF-[A-Z0-9-]+", raw)
                if not ids:
                    findings.append(Finding(
                        "A16", DOC_FILES["01"], row.line,
                        "入画道具列有内容但未写 REF-id（A16 入画即登记）：%s"
                        % raw[:20]))
                    continue
                for rid in ids:
                    if rid not in doc03 and rid not in doc02:
                        findings.append(Finding(
                            "A16", DOC_FILES["01"], row.line,
                            "入画道具 %s 未在 03 资产矩阵登记（A16 入画即登记）" % rid))

    persistent = _scene_persistent(project)
    if persistent and project.doc("04") is not None:
        doc04 = "\n".join(project.doc("04") or [])
        if "始终在场" not in doc04 and "全程不出现" not in doc04:
            findings.append(Finding(
                "A16", DOC_FILES["04"], 0,
                "02 已登记持续在场要素，但 04 未复述「始终在场/全程不出现」（A16）"))
    return findings


def _has_reference_path(value: str) -> bool:
    return _filled(value) and not re.match(r"^(?:无|不适用|未登记|未定|none|n/a)(?:[（(，,：:]|$)", value, re.I)


def _characters_with_refs(project: Project) -> set:
    """02 角色锚定表里登记了参考图路径的角色名（A17 就地绑定检查用）。"""
    lines = project.doc("02")
    if lines is None:
        return set()
    names = set()
    in_section = False
    current: Optional[List[Tuple[int, str]]] = None
    blocks_: List[List[Tuple[int, str]]] = []
    for no, ln in enumerate(lines, start=1):
        if ln.startswith("## "):
            in_section = ln[3:].strip().startswith("角色锚定表")
            current = None
            continue
        if not in_section:
            continue
        if ln.startswith("### "):
            current = [(no, ln)]
            blocks_.append(current)
        elif current is not None:
            current.append((no, ln))
    for block in blocks_:
        head = block[0][1][4:].strip()
        name = re.split(r"[（(]", head)[0].strip()
        if not name:
            continue
        for _no, text in block:
            if "参考图路径" not in text:
                continue
            cells = [c.strip() for c in text.strip().strip("|").split("|")]
            value = cells[1] if len(cells) > 1 else ""
            if _has_reference_path(value):
                names.add(name)
            break
    return names


def _props_with_refs(project: Project) -> set:
    """02 道具锚定表里登记了参考图路径的道具名（A17 就地绑定检查用）。"""
    lines = project.doc("02")
    if lines is None:
        return set()
    names = set()
    in_section = False
    current: Optional[List[Tuple[int, str]]] = None
    blocks_: List[List[Tuple[int, str]]] = []
    for no, ln in enumerate(lines, start=1):
        if ln.startswith("## "):
            in_section = ln[3:].strip().startswith("道具锚定表")
            current = None
            continue
        if not in_section:
            continue
        if ln.startswith("### "):
            current = [(no, ln)]
            blocks_.append(current)
        elif current is not None:
            current.append((no, ln))
    for block in blocks_:
        name = block[0][1][4:].strip()
        if not name:
            continue
        for _no, text in block:
            if "参考图路径" not in text:
                continue
            cells = [c.strip() for c in text.strip().strip("|").split("|")]
            value = cells[1] if len(cells) > 1 else ""
            if _has_reference_path(value):
                names.add(name)
            break
    return names


# ------------------------------------------------------------------ A17 执行契约留痕（opt-in 审计）

def _extract_between(text: str, start: str, stops: Tuple[str, ...]) -> str:
    idx = text.find(start)
    if idx < 0:
        return ""
    rest = text[idx + len(start):]
    cut = len(rest)
    for stop in stops:
        j = rest.find(stop)
        if j >= 0:
            cut = min(cut, j)
    return rest[:cut]


def _groups_with_refs(project: Project) -> set:
    """02 群像锚定表里登记了参考图路径的群像名（A17 就地绑定检查用）。"""
    lines = project.doc("02")
    if lines is None:
        return set()
    names = set()
    in_section = False
    current: Optional[List[Tuple[int, str]]] = None
    group_blocks: List[List[Tuple[int, str]]] = []
    for no, ln in enumerate(lines, start=1):
        if ln.startswith("## "):
            in_section = ln[3:].strip().startswith("群像锚定表")
            current = None
            continue
        if not in_section:
            continue
        if ln.startswith("### "):
            current = [(no, ln)]
            group_blocks.append(current)
        elif current is not None:
            current.append((no, ln))
    for block in group_blocks:
        name = re.split(r"[（(]", block[0][1][4:].strip())[0].strip()
        if not name:
            continue
        for _no, text in block:
            if "参考图路径" not in text:
                continue
            cells = [c.strip() for c in text.strip().strip("|").split("|")]
            value = cells[1] if len(cells) > 1 else ""
            if _has_reference_path(value):
                names.add(name)
            break
    return names


def _negative_section_text(text: str) -> str:
    """04 的【负面提示词】节（V3.22）；没有返回空串。大小写不敏感，与 K17 对齐。"""
    m = re.search(r"【负面提示词】|NEGATIVE\s+PROMPTS?", text, re.I)
    if not m:
        return ""
    return _extract_between(text, m.group(0), ("\n【", "\n## ", "\n```"))


def _model_negative_support(project: Project) -> str:
    """02 目标模型表「负向字段」= 支持/不支持；未登记/仍是占位返回空串。"""
    rows = table_rows(project.doc("02"), ("用途", "模型"))
    for row in rows or []:
        purpose = cell(row, "用途")
        if "负向" not in purpose and "负面" not in purpose:
            continue
        value = cell(row, "模型").strip()
        if not value or _is_placeholder(value):
            continue
        if "不支持" in value:
            return "不支持"
        if "支持" in value:
            return "支持"
    return ""


def _has_full_negative_list(project: Project) -> bool:
    """02 是否有已填的「全片负面清单」节（V3.22；支持表格与散文两种写法）。"""
    lines = project.section("02", "全片负面清单")
    if not lines:
        return False
    for _no, ln in lines:
        s = ln.strip()
        if not s or s.startswith((">", "#", "```")):
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) < 2:
                continue
            if all(not c or re.fullmatch(r":?-{2,}:?", c) for c in cells):
                continue
            if cells[0] == "组" or "条目" in cells[1]:
                continue
            if any(c and not _is_placeholder(c) for c in cells[1:]):
                return True
            continue
        if not _is_placeholder(s):
            return True
    return False


# ------------------------------------------------------------------ A17 执行契约留痕（opt-in 审计）

def _header_index(header: List[str], *names: str) -> int:
    for name in names:
        for i, h in enumerate(header):
            if name in h:
                return i
    return -1


_COMBAT_MARKER = re.compile(r"^\s*(?:[-*]\s*)?打斗段[：:]\s*是(.*)$", re.M)
_REF_TAG = re.compile(r"\s*(?:@?\s*\{\{\s*ref\s*([1-9]\d*)\s*\}\}|@(?:图|Ref)\s*([1-9]\d*)|"
                      r"<(?:Picture|Subject)\s+([1-9]\d*)>|[（(]参考图\s*([1-9]\d*)[）)])", re.I)


def _segment_key(text: str) -> str:
    match = re.match(r"^\s*(?:段(?:落)?\s*(\d+)|(?:镜头\s*)?([SA]?\d+(?:v\d+)?[a-z]?))", text, re.I)
    if not match:
        return text.strip()
    return "段" + match[1] if match[1] else match[2].upper()


def _a17_segment_contract(project: Project, segments: list, cards: dict) -> List[Finding]:
    findings = []
    registered_rounds = set()
    ledger = [line for _, line in project.section("01", "打斗交手账")]
    for _, headers, rows in iter_tables(ledger):
        if "回合" in headers:
            for _, cells in rows:
                if all(c.strip() and not _is_placeholder(c) for c in cells[:4]) and len(cells) >= 4:
                    registered_rounds.update(round_ids(cells[headers.index("回合")]))

    model = (_video_model(project) or "").lower()
    count_seedance = "seedance" in model or "即梦" in model
    anchors = _characters_with_refs(project) | _props_with_refs(project) | _groups_with_refs(project)
    scene_lines = [line for _, line in project.section("02", "场景锚定表")]
    for scene in sub_blocks(scene_lines):
        for _, line in scene[1:]:
            match = re.match(r"\s*\|\s*参考图路径\s*\|\s*([^|]+)", line)
            if match and _has_reference_path(match[1].strip()):
                anchors.add(re.split(r"[（(]", scene[0][1][4:].strip())[0])
                break

    for segment in segments:
        head_no, head = segment[0]
        lines = [line for _, line in segment[1:]]
        text = "\n".join(lines)
        decision = cards.get(_segment_key(head[3:]))
        marker = _COMBAT_MARKER.search(text)
        body = [(head_no + no, line) for no, line in _prompt_body_lines(lines)]
        declared = bool(decision and re.match(r"^是(?:[\s（(：:]|$)", decision))
        if decision is None or not re.fullmatch(r"(?:是|否)[（(].+[）)]", decision):
            findings.append(Finding("A17", DOC_FILES["04"], head_no, "01 段卡缺对应的打斗判定（是+回合 / 否+依据）"))
        if declared and not marker:
            findings.append(Finding("A17", DOC_FILES["04"], head_no, "01 已判为打斗段，04 缺打斗段标记"))
        if marker and decision and not declared:
            findings.append(Finding("A17", DOC_FILES["04"], head_no, "打斗段标记与 01 不一致"))
        if declared or marker:
            expected = round_ids(decision or "")
            actual = round_ids(marker[1]) if marker else set()
            if declared and marker and expected != actual:
                findings.append(Finding("A17", DOC_FILES["04"], head_no, "打斗段回合与 01 不一致"))
            if not (expected or actual) or (expected | actual) - registered_rounds:
                findings.append(Finding("A17", DOC_FILES["01"], 0, "打斗段引用未登记回合（检查 01 交手账）"))
            stages = (("Start State", "起始状态"), ("Intent", "意图"), ("Attack", "攻击"), ("Response", "应对"),
                      ("Impact", "命中"), ("Recovery", "恢复"), ("End State", "结束状态"))
            prompt = "\n".join(line for _, line in body)
            positions = [re.search(
                rf"(?:^|→)\s*(?:[-*]\s*)?(?:\*\*)?(?:{en}|{zh})(?:\*\*)?\s*[：:（(]\s*[^→\s）)]",
                prompt, re.M | re.I) for en, zh in stages]
            missing = [zh for (_, zh), position in zip(stages, positions) if position is None]
            if missing:
                findings.append(Finding("A17", DOC_FILES["04"], head_no, "打斗段缺七段：" + "、".join(missing)))
            elif any(left.start() >= right.start() for left, right in zip(positions, positions[1:])):
                findings.append(Finding("A17", DOC_FILES["04"], head_no, "打斗段七段顺序不符"))

        if count_seedance:
            count = len("\n".join(line for _, line in body))
            if count > 7000:
                findings.append(Finding("A17", DOC_FILES["04"], head_no, f"Seedance 发送正文 {count} 字符，超过 7000"))
            elif count > 5000:
                findings.append(Finding("A17", DOC_FILES["04"], head_no,
                                        f"建议：Seedance 发送正文 {count} 字符，目标为 5000 以内",
                                        blocking=False))

        bindings = {}
        for _, headers, rows in iter_tables(lines):
            if "正文对象" not in headers or "语法" not in headers:
                continue
            for no, cells in rows:
                if len(cells) < len(headers):
                    continue
                name = cells[headers.index("正文对象")].strip(" `")
                tag = cells[headers.index("语法")].strip(" `")
                if not name or name in ("—", "-", "无"):
                    continue
                if not _REF_TAG.fullmatch(tag) or (name in bindings and bindings[name] != tag):
                    findings.append(Finding("A17", DOC_FILES["04"], head_no + no, f"「{name}」参考契约语法无效或不唯一"))
                    continue
                bindings[name] = tag
        if not (anchors or bindings):
            continue
        names = re.compile("|".join(map(re.escape, sorted(anchors | bindings.keys(), key=lambda name: (-len(name), name)))))
        for no, line in body:
            if line.lstrip().startswith(("|", "@", ">", "#")):
                continue
            # 台词原文保留，发声者及其参考仍查。
            line = strip_dialogue_content(line)
            for mention in names.finditer(line):
                name = mention[0]
                expected_tag = bindings.get(name)
                actual_tag = _REF_TAG.match(line, mention.end())
                if not expected_tag:
                    message = "缺正文对象登记"
                elif not actual_tag:
                    message = "缺参考绑定"
                elif re.sub(r"\s+", "", actual_tag[0]).lower() != re.sub(r"\s+", "", expected_tag).lower():
                    message = "参考编号不符或语法不符"
                else:
                    continue
                findings.append(Finding("A17", DOC_FILES["04"], no, f"「{name}」{message}"))
    return findings


# 可选能力台账 18 项（唯一源：assets/templates-execution.md 六节的表；
# selftest.sh 逐项比对两份，改任何一份必须同步另一份——见 AGENTS.md 改门纪律）
A17_LEDGER_NAMES = ("运镜库", "转场库", "场景镜头序列", "FACS", "身体姿态",
                    "情绪反向", "打斗七段", "近景对招", "防守三态", "空气反馈",
                    "武学招式库", "导演风格", "VFX", "方向锚", "群像参考",
                    "负面清单", "短剧市场", "内容合规")


def gate_a17(project: Project, partial: bool) -> List[Finding]:
    """A17 执行契约留痕（opt-in）：只查留痕完整性，不查内容质量。

    - 01 必须有「批次生产卡」表（表头含 段号/镜号/生成时长）且至少一行数据
    - 01 必须有「批次校验记录」表（表头含 门/结果/证据），A1-A16 逐项出现，
      每行结果非空、证据非空（OPEN 也必须有回填时点说明）
    """
    findings: List[Finding] = []
    doc = project.doc("01")
    if doc is None:
        return [_warn("A17", "01", "01 缺失，A17 未执行")]

    audit_head: Optional[int] = None
    card_head: Optional[int] = None
    state_head: Optional[int] = None
    combat_cards: Dict[str, str] = {}
    for head_no, header, body in iter_tables(doc):
        gate_i = _header_index(header, "门")
        res_i = _header_index(header, "结果")
        ev_i = _header_index(header, "证据")
        if gate_i >= 0 and res_i >= 0 and ev_i >= 0:
            audit_head = head_no
            seen = set()
            has_check_row = False
            for no, cells in body:
                if gate_i >= len(cells):
                    continue
                gate_text = cells[gate_i].strip()
                if "K17" in gate_text or "check" in gate_text.lower():
                    has_check_row = True
                m = re.search(r"A\s*(\d+)", gate_text)
                if not m:
                    continue
                n = int(m.group(1))
                if n < 1 or n > 16:
                    continue
                seen.add(n)
                res = cells[res_i].strip() if res_i < len(cells) else ""
                ev = cells[ev_i].strip() if ev_i < len(cells) else ""
                if "{" in res or "}" in res:
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no,
                        "A%d 结果仍是模板占位（填 PASS/OPEN/NA）" % n))
                elif res.upper() not in ("PASS", "OPEN", "NA"):
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no,
                        "A%d 结果须为 PASS/OPEN/NA（当前：%s）" % (n, res)))
                if not ev or ev in ("—", "-", "–"):
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no, "A%d 证据为空（写文件:行/镜号）" % n))
                elif "{" in ev or "}" in ev:
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no,
                        "A%d 证据仍是模板占位（填文件:行/镜号）" % n))
            missing = [n for n in range(1, 17) if n not in seen]
            if missing:
                findings.append(Finding(
                    "A17", DOC_FILES["01"], audit_head,
                    "批次校验记录缺 A%d（A1-A16 必须逐项留痕）" % missing[0]
                    if len(missing) == 1 else
                    "批次校验记录缺 %d 项（首个 A%d；A1-A16 必须逐项留痕）"
                    % (len(missing), missing[0])))
            if not has_check_row:
                findings.append(Finding(
                    "A17", DOC_FILES["01"], audit_head,
                    "批次校验记录缺 K17/check 结果行（该批是否跑过 check.py）"))
        card_i = _header_index(header, "段号")
        shot_i = _header_index(header, "镜号")
        dur_i = _header_index(header, "生成时长")
        if card_i >= 0 and shot_i >= 0 and dur_i >= 0:
            card_head = head_no
            combat_i = _header_index(header, "打斗判定")
            if combat_i >= 0:
                for no, cells in body:
                    if len(cells) <= max(card_i, combat_i, shot_i):
                        findings.append(Finding("A17", DOC_FILES["01"], no, "段卡缺打斗判定"))
                        continue
                    combat_cards[_segment_key(cells[card_i])] = cells[combat_i]
                    if re.fullmatch(r"(?:镜头\s*)?[SA]?\d+(?:v\d+)?[a-z]?", cells[shot_i], re.I):
                        combat_cards[_segment_key(cells[shot_i])] = cells[combat_i]
            if not body:
                findings.append(Finding(
                    "A17", DOC_FILES["01"], head_no, "批次生产卡没有数据行（每段一行）"))
            else:
                # V3.17：段卡必须含时间账与状态三问
                required = {
                    "台词朗读(s)": ("台词朗读", "朗读"),
                    "动作(s)": ("动作",),
                    "镜头(s)": ("镜头时长", "镜头"),
                    "帽": ("帽",),
                    "须": ("须",),
                    "道具": ("道具",),
                    "运镜选型": ("运镜选型", "运镜"),
                    "转场选型": ("转场选型",),
                    "表演依据": ("表演依据",),
                }
                col_idx: Dict[str, int] = {}
                for name, aliases in required.items():
                    idx = _header_index(header, *aliases)
                    col_idx[name] = idx
                    if idx < 0:
                        findings.append(Finding(
                            "A17", DOC_FILES["01"], head_no,
                            "批次生产卡缺列「%s」（V3.17 段卡必填）" % name))
                optional_missing = []
                for name, aliases in (("单镜理由", ("单镜理由",)),
                                      ("峰值归属", ("峰值",))):
                    if _header_index(header, *aliases) < 0:
                        optional_missing.append(name)
                if optional_missing:
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], head_no,
                        "批次生产卡缺列 %s（建议补：单镜理由/峰值归属）"
                        % "、".join(optional_missing)))

                for no, cells in body:
                    if any("{" in c or "}" in c for c in cells):
                        findings.append(Finding(
                            "A17", DOC_FILES["01"], no,
                            "批次生产卡仍是模板占位（从 02/01/05 复制填写）"))
                        break
                    shot_id = cells[shot_i].strip() if shot_i < len(cells) else ""
                    single_shot = bool(re.fullmatch(r"(?:镜头\s*)?[SA]?\d+(?:v\d+)?[a-z]?", shot_id, re.I))
                    for name in ("帽", "须", "道具", "运镜选型", "转场选型", "表演依据"):
                        idx = col_idx[name]
                        if idx >= 0:
                            value = cells[idx].strip() if idx < len(cells) else ""
                            if name == "转场选型" and single_shot and value == "—":
                                continue
                            if not value or _is_placeholder(value):
                                findings.append(Finding(
                                    "A17", DOC_FILES["01"], no,
                                    "段卡「%s」为空或占位（必填）" % name))
                    read_i = col_idx["台词朗读(s)"]
                    act_i = col_idx["动作(s)"]
                    shot_i = col_idx["镜头(s)"]
                    if min(read_i, act_i, shot_i) >= 0:
                        raw = [
                            cells[i].strip() if i < len(cells) else ""
                            for i in (read_i, act_i, shot_i)
                        ]
                        nums = []
                        for value in raw:
                            m = re.search(r"(\d+(?:\.\d+)?)", value)
                            nums.append(float(m.group(1)) if m else None)
                        if any(v is None for v in nums):
                            findings.append(Finding(
                                "A17", DOC_FILES["01"], no,
                                "时间账不是数字（台词朗读/动作/镜头：%s）"
                                % " / ".join(raw)))
                        elif nums[0] + nums[1] > nums[2] + 0.5:
                            findings.append(Finding(
                                "A17", DOC_FILES["01"], no,
                                "时间账不通过：台词 %.1fs + 动作 %.1fs > 镜头 %.1fs"
                                % (nums[0], nums[1], nums[2])))

        # 段状态账：段号/帽/须/道具/依据
        state_i = _header_index(header, "帽")
        sui_i = _header_index(header, "须")
        prop_i = _header_index(header, "道具")
        basis_i = _header_index(header, "依据")
        version_i = _header_index(header, "服装版本")
        if state_i >= 0 and sui_i >= 0 and prop_i >= 0 and basis_i >= 0 and version_i >= 0:
            state_head = head_no
            if not body:
                findings.append(Finding(
                    "A17", DOC_FILES["01"], head_no,
                    "段状态账没有数据行（每段一行）"))
            for no, cells in body:
                for name, idx in (("帽", state_i), ("须", sui_i),
                                  ("道具", prop_i), ("依据", basis_i)):
                    value = cells[idx].strip() if idx < len(cells) else ""
                    if not value or _is_placeholder(value):
                        findings.append(Finding(
                            "A17", DOC_FILES["01"], no,
                            "段状态账「%s」为空或占位（跨段状态必填）" % name))

    # 01 分镜表运镜列必须写 Mxx（V3.20）
    rows = table_rows(project.doc("01"), ("镜号", "运镜"), aliases=STORY_ALIASES)
    if rows:
        for row in rows:
            value = cell(row, "运镜").strip()
            if not value or value in ("—", "-", "–"):
                continue
            if not re.search(r"M\d{2}", value):
                findings.append(Finding(
                    "A17", DOC_FILES["01"], row.line,
                    "运镜列缺 Mxx 编号（V3.20——写不出编号=没有选）：%s" % value[:24]))
    # P0-3 转场选型：01 转场列必须是 8 种生成端或 5 种剪辑端之一；硬切带理由（V3.21/V3.22）
    transitions = ("硬切", "相似动作", "前景遮挡", "形状匹配", "甩镜",
                   "闪白", "视线", "匹配剪辑",
                   "叠化", "淡入淡出", "淡出", "闪黑", "缩放", "划像")
    trans_rows = table_rows(project.doc("01"), ("镜号", "转场"), aliases=STORY_ALIASES)
    if trans_rows:
        for row in trans_rows:
            value = cell(row, "转场").strip()
            if not value or value in ("—", "-", "–"):
                continue
            if "硬切" in value:
                if not re.search(r"硬切\s*[（(].+[）)]", value):
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], row.line,
                        "转场写「硬切」须带理由（硬切（理由）——V3.21）：%s" % value[:24]))
                continue
            if "匹配剪辑" in value and not re.search(r"匹配剪辑\s*[（(].+[）)]", value):
                findings.append(Finding(
                    "A17", DOC_FILES["01"], row.line,
                    "匹配剪辑须写对应对象（匹配剪辑（对应：A→B）——V3.22）：%s"
                    % value[:24]))
                continue
            if not any(t in value for t in transitions):
                findings.append(Finding(
                    "A17", DOC_FILES["01"], row.line,
                    "转场不在库内（生成端 8 种：硬切/相似动作/前景遮挡/形状匹配/甩镜/闪白/视线/匹配剪辑；"
                    "剪辑端 5 种：叠化/淡入淡出/闪黑/缩放/划像）：%s" % value[:24]))

    # P0-4 可选能力台账：每项 使用/不适用/待定 + 证据（V3.21 / V3.22 扩项 / V3.26 扩项）
    ledger_names = A17_LEDGER_NAMES
    ledger_found = False
    for head_no, header, body in iter_tables(doc):
        cap_i = _header_index(header, "能力")
        status_i = _header_index(header, "使用")
        reason_i = _header_index(header, "证据", "理由")
        if cap_i >= 0 and status_i >= 0 and reason_i >= 0:
            ledger_found = True
            seen_names = set()
            for no, cells in body:
                cap = cells[cap_i].strip() if cap_i < len(cells) else ""
                status = cells[status_i].strip() if status_i < len(cells) else ""
                reason = cells[reason_i].strip() if reason_i < len(cells) else ""
                for name in ledger_names:
                    if name in cap:
                        seen_names.add(name)
                if _is_placeholder(status) or not status:
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no,
                        "可选能力台账「%s」未填使用/不适用/待定" % cap[:20]))
                elif status not in ("使用", "不适用", "待定"):
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no,
                        "可选能力台账「%s」状态须为 使用/不适用/待定（当前：%s）"
                        % (cap[:20], status)))
                if _is_placeholder(reason) or not reason:
                    findings.append(Finding(
                        "A17", DOC_FILES["01"], no,
                        "可选能力台账「%s」缺证据/理由" % cap[:20]))
            missing_names = [n for n in ledger_names if n not in seen_names]
            if missing_names:
                findings.append(Finding(
                    "A17", DOC_FILES["01"], head_no,
                    "可选能力台账缺项：%s" % "、".join(missing_names)))
    if not ledger_found:
        findings.append(_warn("A17", "01",
                              "未找到可选能力台账（表头含 能力/使用/证据），A17 未核对"))

    if audit_head is None:
        findings.append(_warn("A17", "01", "未找到批次校验记录（表头含 门/结果/证据），A17 未执行"))
    if card_head is None:
        findings.append(_warn("A17", "01", "未找到批次生产卡（表头含 段号/镜号/生成时长），A17 未执行"))
    if state_head is None:
        findings.append(_warn("A17", "01",
                              "未找到段状态账（表头含 帽/须/道具/依据），A17 状态三问未核对"))

    # 04 参考契约：@ REF 声明须写「锁定/只取」+「不复刻」
    if project.doc("04") is not None:
        for no, ln in _prompt_body_lines(project.doc("04")):
            s = ln.strip()
            if not s.startswith("@") or "=" not in s:
                continue
            if "Ref" not in s and "REF" not in s:
                continue
            if "锁定" not in s and "只取" not in s and "仅参考" not in s:
                findings.append(Finding(
                    "A17", DOC_FILES["04"], no,
                    "参考声明缺「锁定/只取/仅参考」：%s" % s[:24]))
            if "不复刻" not in s and "不复制" not in s:
                findings.append(Finding(
                    "A17", DOC_FILES["04"], no,
                    "参考声明缺「不复刻/不复制」：%s" % s[:24]))

    # 04 只允许段/镜头标题；修正说明/变更记录应写 01
    if project.doc("04") is not None:
        for no, ln in enumerate(project.doc("04") or [], start=1):
            s = ln.strip()
            if s.startswith("## ") and re.search(r"修正说明|修正记录|变更记录|附录", s):
                findings.append(Finding(
                    "A17", DOC_FILES["04"], no,
                    "04 出现非段落标题（修正说明/变更记录应写 01）：%s" % s[:30]))

    # 04 每段段首必须有「本段锁定清单」九项（硬规则 19）
    lock_keys = ("身份锁", "表情锁", "表演锁", "说话人锁", "道具锁",
                 "空间锁", "风格锁", "声音锁", "动作锁")
    seg_char_names = _characters_with_refs(project)
    seg_group_names = _groups_with_refs(project)
    if project.doc("04") is not None:
        segs = blocks(project.doc("04"), only_segments=True)
        findings.extend(_a17_segment_contract(project, segs, combat_cards))
        if not segs:
            findings.append(Finding("A17", DOC_FILES["04"], 0, "未找到段落块，无法验收 04"))
        for block in segs:
            head_no = block[0][0]
            text = "\n".join(t for _no, t in block)
            if "本段锁定清单" not in text:
                findings.append(Finding(
                    "A17", DOC_FILES["04"], head_no,
                    "段落缺「本段锁定清单」（硬规则 19：九项锁定缺一不可）"))
                continue
            missing = [k for k in lock_keys if k not in text]
            if missing:
                findings.append(Finding(
                    "A17", DOC_FILES["04"], head_no,
                    "锁定清单缺 %s（九项缺一不可——硬规则 19）" % "、".join(missing)))
            else:
                # 风格锁必须与 02 风格圣经逐字一致
                bible = _style_bible(project)
                if bible:
                    m = re.search(r"风格锁[：:]\s*(.+)", text)
                    if m and _norm_ws(bible) not in _norm_ws(m.group(1)):
                        findings.append(Finding(
                            "A17", DOC_FILES["04"], head_no,
                            "风格锁未逐字复制 02 风格圣经（A1/A17）"))
            # V3.22 段走位总谱：段内出现 ≥2 个有参考图的角色（或群像）→ 走位总谱 + 连续性铁律
            present_chars = sorted(n for n in seg_char_names if n in text)
            present_groups = sorted(g for g in seg_group_names if g in text)
            has_group = bool(present_groups)
            shot_lines = [ln for _no, ln in block if _TIME_RANGE_ANY_RE.match(ln.strip())]
            if len(present_chars) >= 2 or has_group:
                if "走位总谱" not in text:
                    findings.append(Finding(
                        "A17", DOC_FILES["04"], head_no,
                        "多角色段缺【走位总谱】（硬规则22：每角色位置/坐站走/朝向——防瞬移/换位/消失）"))
                else:
                    walk = _extract_between(
                        text, "走位总谱", _WALK_STOPS)
                    if "连续性铁律" not in walk and "连续性铁律" not in text:
                        findings.append(Finding(
                            "A17", DOC_FILES["04"], head_no,
                            "走位总谱缺「连续性铁律」（本段承接上段结尾；不得瞬移/换位/消失/离席）"))
                    missing_walk = [n for n in present_chars if n not in walk]
                    if missing_walk:
                        findings.append(Finding(
                            "A17", DOC_FILES["04"], head_no,
                            "走位总谱缺角色位置：%s（每个在场角色都要写场景锚点+坐站走+朝向）"
                            % "、".join(missing_walk)))
                    missing_groups = [g for g in present_groups if g not in walk]
                    if missing_groups:
                        findings.append(Finding(
                            "A17", DOC_FILES["04"], head_no,
                            "走位总谱缺群像位置：%s（群像写场景锚点+流动范围）"
                            % "、".join(missing_groups)))
                    if len(shot_lines) >= 2 and "逐镜动线" not in walk:
                        findings.append(Finding(
                            "A17", DOC_FILES["04"], head_no,
                            "多镜段走位总谱缺「逐镜动线」（每镜位置变化：镜头1→镜头2→…）"))
                    if (len(present_chars) >= 3 or has_group) and len(shot_lines) >= 2 and "背景动作线" not in walk:
                        findings.append(Finding(
                            "A17", DOC_FILES["04"], head_no,
                            "≥3 人或群像段走位总谱缺「背景动作线」（焦点不在也不停/不消失/不换人）"))

            # V3.22 动作桥：多镜段的每个切点须写「动作桥：上镜结尾→本镜开头」
            if len(shot_lines) >= 2:
                if "光影演变" not in text:
                    findings.append(Finding(
                        "A17", DOC_FILES["04"], head_no,
                        "多镜段缺「光影演变」线（起点光→中段变化→收束光——防切镜后光色跳变）"))
                cut_points = [(i, ln) for i, (_no, ln) in enumerate(block)
                              if _CUT_LINE_RE.match(ln.strip())]
                if cut_points:
                    for i, ln in cut_points:
                        window = ln + "\n" + "\n".join(t for _no, t in block[i + 1:i + 3])
                        if "动作桥" not in window:
                            findings.append(Finding(
                                "A17", DOC_FILES["04"], block[i][0],
                                "切点缺「动作桥：上镜结尾→本镜开头」（硬规则22）"))
                elif "动作桥" not in text:
                    findings.append(Finding(
                        "A17", DOC_FILES["04"], head_no,
                        "多镜段未写「动作桥」（硬规则22：每个切点写动作/视线/声音承接）"))

            # V3.22 负面提示词两段式：有【负面提示词】节时查 02 闭环与连续性条目
            neg_text = _negative_section_text(text)
            neg_support = _model_negative_support(project)
            if neg_text:
                if neg_support == "不支持":
                    findings.append(Finding(
                        "A17", DOC_FILES["04"], head_no,
                        "02 标记「负向字段=不支持」，04 仍写【负面提示词】节（负面只进 NO）"))
                if not _has_full_negative_list(project):
                    findings.append(Finding(
                        "A17", DOC_FILES["04"], head_no,
                        "有【负面提示词】节但 02 无可用的「全片负面清单」（先登记再引用）"))
                if not _CONTINUITY_NEG_RE.search(neg_text):
                    findings.append(Finding(
                        "A17", DOC_FILES["04"], head_no,
                        "【负面提示词】缺本段连续性条目（不瞬移/不换位/不消失/不重复道具/状态不跳变）"))
            elif neg_support == "支持":
                findings.append(Finding(
                    "A17", DOC_FILES["04"], head_no,
                    "02 标记「负向字段=支持」但本段无【负面提示词】节（有负向能力未使用——硬规则21/22）"))

    # 镜头块摄影字段（运镜编号与焦段）
    if project.doc("04") is not None:
        for shot in shot_blocks(project.doc("04")):
            content: List[str] = []
            for _no, t in shot:
                s = t.strip()
                if s.upper() in ("ENDING FRAME", "PERFORMANCE LOCK", "FACE LOCK",
                                 "AUDIO", "LIGHTING", "NO"):
                    break
                if s.startswith(("表演：", "表演注", "自检",
                                  "走位总谱", "连续性铁律", "动作桥")):
                    continue
                if "（动作桥" in s or "(动作桥" in s:
                    continue
                content.append(t)
            text = "\n".join(content)
            if not re.search(r"运镜\s*[:：]\s*M\d{2}", text):
                findings.append(Finding(
                    "A17", DOC_FILES["04"], shot[0][0],
                    "镜头块缺「运镜：Mxx 库名（R行号）」（V3.20——写不出编号=没有选）"))
            if not re.search(r"\d+\s*mm|焦段|等效视角", text):
                findings.append(Finding(
                    "A17", DOC_FILES["04"], shot[0][0],
                    "镜头块缺焦段（写 {N}mm 或等效视角；与 01 分镜表一致——V3.22.1）"))

    return findings


# ------------------------------------------------------------------ A18 图片提示词约束预算（opt-in 审计，V3.22）

_CJK_RE = re.compile(r"[一-鿿]")
_IMAGE_EXEMPT_RE = re.compile(
    r"三视图|四视图|设计表|设定图|参考图|人物设定|道具设定|场景设定|文字排版|字体设计|"
    r"reference sheet|character sheet|prop reference|pattern sheet|"
    r"图案特写|图案板|typography|text layout|info sheet",
    re.I)
_CONSTRAINT_WORD_RE = re.compile(r"禁止|不要|不得|不能|必须|严禁|no\s+", re.I)


def gate_a18(project: Project, partial: bool) -> List[Finding]:
    """A18 图片提示词约束预算（V3.22，opt-in）。

    GPT-image 提示词不是越全越好：约束过密/过长会压制想象力。
    - 叙事图/情景图正文 >260 汉字 → 警告（技术参考图/文字排版类豁免）
    - 约束词 >10 处 → 警告（改意图句+关键视觉）
    """
    lines = project.doc("03")
    if lines is None:
        return [_warn("A18", "03", "03 缺失，A18 未执行")]
    blocks_: List[List[Tuple[int, str]]] = []
    current: Optional[List[Tuple[int, str]]] = None
    for no, ln in enumerate(lines, start=1):
        if ln.strip().startswith("```"):
            if current is None:
                current = []
            else:
                blocks_.append(current)
                current = None
            continue
        if current is not None:
            current.append((no, ln))
    if not blocks_:
        return [_warn("A18", "03", "未找到代码围栏提示词，A18 未执行")]
    findings: List[Finding] = []
    for block in blocks_:
        if not block:
            continue
        text = "\n".join(t for _no, t in block)
        if not text.strip() or _IMAGE_EXEMPT_RE.search(text):
            continue
        cjk = len(_CJK_RE.findall(text))
        if cjk > 260:
            findings.append(Finding(
                "A18", DOC_FILES["03"], block[0][0],
                "图片提示词正文 %d 汉字（>260）：约束过密可能压制 GPT-image 想象力；"
                "按 prompt-images 0.12 先删无关装饰→再删重复维度→最后才动风格/光线锚" % cjk))
        constraints = len(_CONSTRAINT_WORD_RE.findall(text))
        if constraints > 10:
            findings.append(Finding(
                "A18", DOC_FILES["03"], block[0][0],
                "图片提示词约束词 %d 处（>10）：改成「意图句+2-3 关键视觉」，负面只留承重项"
                % constraints))
    return findings


# ------------------------------------------------------------------ A19 母版一致性（opt-in 审计，V3.23）


def _norm_ws_lower(text: str) -> str:
    return re.sub(r"\s+", "", text or "").lower()


def _fenced_blocks(lines: List[str]) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    cur: Optional[List[str]] = None
    start = 0
    for no, ln in enumerate(lines, start=1):
        if ln.strip().startswith("```"):
            if cur is None:
                cur = []
                start = no
            else:
                out.append((start, "\n".join(cur)))
                cur = None
            continue
        if cur is not None:
            cur.append(ln)
    if cur is not None:
        out.append((start, "\n".join(cur)))
    return out


def _contains_any(text: str, values: List[str]) -> bool:
    norm = _norm_ws_lower(text)
    return any(_norm_ws_lower(v) in norm for v in values if _norm_ws_lower(v))


def _strip_master_marker(text: str) -> str:
    """去掉母版标记与其标签行，防止「9x16」这类值从标记本身命中。"""
    text = re.sub(r"\[MASTER:[^\]]+\]", "", text)
    return re.sub(r"母版事实标记\s*[：:]\s*", "", text)


def gate_a19(project: Project, partial: bool) -> List[Finding]:
    """A19 母版事实一致性（V3.23，opt-in）。

    02「母版事实清单」是唯一事实源；01/03/04 中带「母版事实标记」的块必须逐字出现。
    只查带标记的块，避免角色/道具参考块误报；多语言/多画幅由不同标记区分。
    允许变体列用「 / 」（带空格）分隔，避免把 1/14 这类比例切断。
    """
    doc02 = project.doc("02")
    if doc02 is None:
        return [_warn("A19", "02", "02 缺失，A19 未执行")]
    rules: List[Tuple[str, List[str], List[str], str, int]] = []
    bad_files: List[Tuple[str, str]] = []
    for _head_no, header, body in iter_tables(doc02):
        i_fact = col_index(header, "事实")
        i_val = col_index(header, "冻结值")
        i_mark = col_index(header, "母版事实标记")
        if i_fact < 0 or i_val < 0 or i_mark < 0:
            continue
        i_var = col_index(header, "允许变体")
        i_files = col_index(header, "适用文件")
        for no, cells in body:
            fact = (cells[i_fact] if i_fact < len(cells) else "").strip()
            value = (cells[i_val] if i_val < len(cells) else "").strip()
            marker = (cells[i_mark] if i_mark < len(cells) else "").strip()
            if not fact or not value or not marker:
                continue
            variants = [value]
            if i_var >= 0 and i_var < len(cells):
                variants += [v.strip() for v in re.split(r"\s+/\s+", cells[i_var]) if v.strip()]
            files = ["01", "03", "04"]
            if i_files >= 0 and i_files < len(cells):
                raw = cells[i_files].strip()
                if raw:
                    files = []
                    for f in re.split(r"[,，]", raw):
                        f = f.strip()
                        if not f:
                            continue
                        if f in DOC_FILES:
                            files.append(f)
                        else:
                            bad_files.append((fact, f))
            rules.append((fact, variants, files, marker, no))
    if not rules:
        return [_warn("A19", "02",
                      "未找到母版事实清单（表头含 事实/冻结值/母版事实标记），A19 未执行")]

    findings: List[Finding] = []
    for fact, bad in bad_files:
        findings.append(Finding(
            "A19", DOC_FILES["02"], 0,
            "母版事实「%s」的适用文件「%s」不是 01/02/03/04/05/06 之一，已跳过该文件" % (fact, bad)))
    warned: set = set()

    def check_block(key: str, line: int, text: str, fact: str, variants: List[str]) -> None:
        text = _strip_master_marker(text)
        if not _contains_any(text, variants):
            findings.append(Finding(
                "A19", DOC_FILES[key], line,
                "母版事实「%s」应为「%s」，但该块未出现（母版-提示词不一致）"
                % (fact, variants[0])))

    for fact, variants, files, marker, _rule_line in rules:
        for key in files:
            doc = project.doc(key)
            if doc is None:
                continue
            if key == "01":
                rows = table_rows(doc, ("镜号", "运镜"), aliases=STORY_ALIASES)
                if rows is None:
                    if (key, marker) not in warned:
                        findings.append(_warn("A19", key, "未找到分镜总览表（镜号+运镜），A19 未核对"))
                        warned.add((key, marker))
                    continue
                matched = [r for r in rows if marker in " ".join(r.cells.values())]
                if not matched:
                    if (key, marker) not in warned:
                        findings.append(_warn("A19", key, "未找到母版事实标记 %s，A19 未核对" % marker))
                        warned.add((key, marker))
                    continue
                for r in matched:
                    check_block(key, r.line, " ".join(r.cells.values()), fact, variants)
            elif key == "03":
                blocks_ = _fenced_blocks(doc)
                if not blocks_:
                    blocks_ = [(1, "\n".join(doc))]
                matched = [(no, text) for no, text in blocks_ if marker in text]
                if not matched:
                    if (key, marker) not in warned:
                        findings.append(_warn("A19", key, "未找到母版事实标记 %s，A19 未核对" % marker))
                        warned.add((key, marker))
                    continue
                for no, text in matched:
                    check_block(key, no, text, fact, variants)
            elif key == "04":
                segs = blocks(doc, only_segments=True)
                if segs:
                    units = [(b[0][0], block_text(b)) for b in segs]
                else:
                    units = _fenced_blocks(doc)
                    if not units:
                        units = [(1, "\n".join(doc))]
                matched = [(no, text) for no, text in units if marker in text]
                if not matched:
                    if (key, marker) not in warned:
                        findings.append(_warn("A19", key, "未找到母版事实标记 %s，A19 未核对" % marker))
                        warned.add((key, marker))
                    continue
                for no, text in matched:
                    check_block(key, no, text, fact, variants)
    return findings


# ------------------------------------------------------------------ A20 动作链（opt-in 诊断，V3.23 原名 K18）

_K18_AT_RE = re.compile(r"^\s*(?:[-*]\s*)?At\s+(\d{1,3}):(\d{2})(?:\.(\d{1,3}))?\s*[：:,]?")
_K18_RANGE_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)\s*s?\s*[–\-—~～至]\s*(\d+(?:\.\d+)?)\s*s?\s*(?:[｜|]\s*)?(.*)$")
_K18_DUR_RE = re.compile(r"生成\s*(\d+(?:\.\d+)?)\s*s")
_K18_ACTION_LOCK_RE = re.compile(r"^\s*[-*]?\s*(自然)?动作锁\s*[：:]\s*(.+)$")
_K18_PROP_LOCK_RE = re.compile(r"^\s*[-*]?\s*道具锁\s*[：:]\s*(.+)$")
_K18_NEG_HDR_RE = re.compile(r"^\s*(禁止|NO|【负面提示词】)")
_K18_PUNCT_RE = re.compile(r"[\s，。；、：:,.!?！？（）()\"'“”「」\-—…]+")


def _k18_norm(text: str) -> str:
    return _K18_PUNCT_RE.sub("", text or "")


def _k18_units(doc: List[str]) -> List[Tuple[int, str]]:
    segs = blocks(doc, only_segments=True)
    if segs:
        return [(b[0][0], block_text(b)) for b in segs]
    fenced = _fenced_blocks(doc)
    if fenced:
        return fenced
    return [(1, "\n".join(doc))]


def _k18_match_action_chain(body: str, items: List[str]) -> Tuple[List[str], List[Tuple[int, int]], int]:
    """返回 (缺失项, [(精确命中位置, 长度)], 命中数)。

    存在性用宽松前缀（最短 2 字）；**顺序只在整项逐字命中时判定**——
    改写措辞的动作锁不做顺序判定，避免"老虎"这类高频词造成误报。
    """
    norm_body = _k18_norm(body)
    missing: List[str] = []
    positions: List[Tuple[int, int]] = []
    hits = 0
    for raw in items:
        item = re.split(r"[（(]", raw, maxsplit=1)[0].strip()
        if "：" in item or ":" in item:
            item = re.split(r"[：:]", item)[-1].strip()
        key = _k18_norm(item)
        if len(key) < 2:
            missing.append(item)
            continue
        pos = norm_body.find(key)
        if pos >= 0:
            hits += 1
            positions.append((pos, len(key)))
            continue
        found = False
        for size in range(len(key) - 1, 1, -1):
            if norm_body.find(key[:size]) >= 0:
                found = True
                break
        if found:
            hits += 1
        else:
            missing.append(item)
    return missing, positions, hits


def gate_a20(project: Project, partial: bool) -> List[Finding]:
    """A20 动作链自检（V3.23，opt-in 诊断门；原名 K18）。

    - 时间块连续性：`At 0:03.600：` 与 `0.0s–1.4s` 两种格式都识别
    - 动作锁顺序：宽松前缀匹配；>50% 缺失只报一条警告（防改写措辞刷屏）
    - 道具状态账：入画未出现 → finding；不入画出现 → 警告
    """
    doc = project.doc("04")
    if doc is None:
        return [_warn("A20", "04", "04 缺失，A20 未执行")]
    findings: List[Finding] = []
    warned: set = set()
    units = _k18_units(doc)
    for unit_line, text in units:
        lines = text.splitlines()
        dur_m = _K18_DUR_RE.search(text)
        duration = float(dur_m.group(1)) if dur_m else None

        # ---- 时间块 ----
        at_blocks: List[Tuple[float, str]] = []
        for ln in lines:
            m = _K18_AT_RE.search(ln)
            if m:
                sec = int(m.group(1)) * 60 + int(m.group(2)) + (int(m.group(3) or 0) / 1000.0)
                content = ln[m.end():].strip()
                at_blocks.append((sec, content))
        range_blocks: List[Tuple[float, float, str]] = []
        for i, ln in enumerate(lines):
            m = _K18_RANGE_RE.match(ln)
            if m:
                start, end = float(m.group(1)), float(m.group(2))
                content = m.group(3).strip()
                if not content:
                    look = i + 1
                    while look < len(lines) and not _K18_RANGE_RE.match(lines[look]) and not _K18_AT_RE.search(lines[look]):
                        if lines[look].strip():
                            content = lines[look].strip()
                            break
                        look += 1
                range_blocks.append((start, end, content))
        if at_blocks:
            if at_blocks[0][0] > 0.5:
                findings.append(Finding(
                    "A20", DOC_FILES["04"], unit_line,
                    "首个时间块起始 %.1fs > 0.5s（时间轴须从 0 附近开始）" % at_blocks[0][0]))
            prev = -1.0
            for sec, content in at_blocks:
                if sec <= prev:
                    findings.append(Finding(
                        "A20", DOC_FILES["04"], unit_line,
                        "时间块 %.1fs 未严格递增（上一块 %.1fs）" % (sec, prev)))
                if not content:
                    findings.append(Finding(
                        "A20", DOC_FILES["04"], unit_line,
                        "时间块 %.1fs 后无内容（空时间块）" % sec))
                prev = sec
            if duration is not None and at_blocks[-1][0] > duration + 0.2:
                findings.append(Finding(
                    "A20", DOC_FILES["04"], unit_line,
                    "末个时间块 %.1fs > 生成时长 %.1fs + 0.2s" % (at_blocks[-1][0], duration)))
        elif range_blocks:
            if range_blocks[0][0] > 0.5:
                findings.append(Finding(
                    "A20", DOC_FILES["04"], unit_line,
                    "首个时间块起始 %.1fs > 0.5s（时间轴须从 0 附近开始）" % range_blocks[0][0]))
            prev_start, prev_end = -1.0, -1.0
            for start, end, content in range_blocks:
                if start < prev_start:
                    findings.append(Finding(
                        "A20", DOC_FILES["04"], unit_line,
                        "时间块 %.1fs–%.1fs 乱序（前一拍从 %.1fs 开始）" % (start, end, prev_start)))
                elif prev_end >= 0 and start > prev_end + 1.0:
                    findings.append(Finding(
                        "A20", DOC_FILES["04"], unit_line,
                        "时间块断档：%.1fs–%.1fs 之后下一拍从 %.1fs 开始（>%.1fs 间隙）"
                        % (prev_start, prev_end, start, prev_end + 1.0)))
                if not content:
                    findings.append(Finding(
                        "A20", DOC_FILES["04"], unit_line,
                        "时间块 %.1fs–%.1fs 后无内容（空时间块）" % (start, end)))
                prev_start, prev_end = start, end
            if duration is not None and range_blocks[-1][1] > duration + 0.2:
                findings.append(Finding(
                    "A20", DOC_FILES["04"], unit_line,
                    "末个时间块 %.1fs > 生成时长 %.1fs + 0.2s"
                    % (range_blocks[-1][1], duration)))
        else:
            if "k18-no-time" not in warned:
                findings.append(_warn("A20", "04", "本块无时间块（At/时间范围），A20 时间连续性未核对"))
                warned.add("k18-no-time")

        # ---- 动作锁 ----
        lock_line = -1
        lock_items: List[str] = []
        for i, ln in enumerate(lines):
            m = _K18_ACTION_LOCK_RE.match(ln)
            if m:
                lock_line = i
                lock_items = [x.strip() for x in m.group(2).split("→") if x.strip()]
                break
        prop_body_lines: List[str] = []
        neg = False
        for ln in lines:
            if _K18_ACTION_LOCK_RE.match(ln) or _K18_PROP_LOCK_RE.match(ln):
                continue
            if _K18_NEG_HDR_RE.match(ln):
                neg = True
            if not neg:
                prop_body_lines.append(ln)
        prop_body = _k18_norm("\n".join(prop_body_lines))
        action_body_lines: List[str] = []
        if lock_line >= 0:
            lock_label_re = re.compile(
                r"^\s*(身份锁|表情锁|表演锁|说话人锁|道具锁|空间锁|风格锁|声音锁|动作锁)\s*[：:]")
            start_idx = lock_line + 1
            for i, ln in enumerate(lines):
                if lock_label_re.match(ln):
                    start_idx = max(start_idx, i + 1)
                elif ln.strip().startswith("detailed_description"):
                    start_idx = max(start_idx, i + 1)
            neg = False
            for ln in lines[start_idx:]:
                if re.match(r"^\s*(overall_soundscape|non_diegetic_music|CONTINUITY RULE)", ln, re.I):
                    break
                if _K18_NEG_HDR_RE.match(ln):
                    neg = True
                if not neg:
                    action_body_lines.append(ln)
            if not any(ln.strip() for ln in action_body_lines):
                action_body_lines = prop_body_lines
        if lock_items and len(lock_items) >= 2:
            missing, positions, hits = _k18_match_action_chain("\n".join(action_body_lines), lock_items)
        if lock_items and len(lock_items) >= 2:
            missing, positions, hits = _k18_match_action_chain("\n".join(action_body_lines), lock_items)
            miss_ratio = len(missing) / float(len(lock_items))
            if miss_ratio > 0.5:
                findings.append(_warn(
                    "A20", "04",
                    "动作锁与正文措辞差异较大（%d/%d 项未匹配），跳过顺序检查（人工确认）"
                    % (len(missing), len(lock_items))))
            else:
                for item in missing:
                    findings.append(Finding(
                        "A20", DOC_FILES["04"], unit_line,
                        "动作锁项「%s」未在正文找到（可能改写或遗漏，人工确认）" % item))
                strong = positions
                if not missing and len(positions) == len(lock_items):
                    for (a, _sa), (b, _sb) in zip(strong, strong[1:]):
                        if b < a:
                            findings.append(Finding(
                                "A20", DOC_FILES["04"], unit_line,
                                "动作锁顺序与正文不一致（可能改写或遗漏，人工确认）"))
                            break

        # ---- 道具状态账 ----
        prop_line = ""
        for ln in lines:
            m = _K18_PROP_LOCK_RE.match(ln)
            if m:
                prop_line = m.group(1)
                break
        if prop_line:
            entries = [e.strip() for e in re.split(r"[；;]", prop_line) if e.strip()]
            parsed = False
            for entry in entries:
                if "｜" not in entry and "|" not in entry:
                    continue
                parts = [p.strip() for p in re.split(r"[｜|]", entry)]
                if len(parts) < 2:
                    continue
                parsed = True
                name = parts[0]
                joined = " ".join(parts)
                name_norm = _k18_norm(name)
                if "不入画" in joined:
                    if name_norm and name_norm in prop_body:
                        findings.append(_warn(
                            "A20", "04", "道具「%s」标记不入画，但正文出现（人工确认）" % name))
                elif "入画" in joined:
                    if name_norm and name_norm not in prop_body:
                        findings.append(Finding(
                            "A20", DOC_FILES["04"], unit_line,
                            "道具「%s」标记入画，但正文未出现" % name))
            if not parsed and ("k18-prop-fmt", unit_line) not in warned:
                findings.append(_warn("A20", "04", "道具锁格式未识别（缺 ｜ 分隔），A20 道具账未核对"))
                warned.add(("k18-prop-fmt", unit_line))

        # ---- 打斗段正文诊断（V3.26） ----
        if "打斗段：是" in text:
            fight_body = "\n".join(prop_body_lines)
            if re.search(
                    r"(每秒|每秒钟|每\s*秒\s*\d+).{0,8}(攻击|出拳|出腿|击打|拳|脚|招)"
                    r"|每击间隔|攻击频率|次\s*/\s*秒|机枪节奏",
                    fight_body):
                findings.append(_warn(
                    "A20", "04",
                    "打斗段出现抽象频率写法（每秒攻击N次/每击间隔/攻击频率/机枪节奏）——"
                    "改用招式链：招式+落点+防守反馈（action-combat §6.5）"))
            for ln in prop_body_lines:
                if (re.search(r"(中景|全景|中全景|大全景|远景)", ln)
                        and re.search(r"(90\s*°?\s*侧|侧面\s*90|90\s*度\s*侧|正侧拍|90°\s*侧拍)", ln)):
                    findings.append(_warn(
                        "A20", "04",
                        "打斗段中景及以上出现 90° 侧面正拍（格斗游戏感/丢纵深）——"
                        "改 30-60° 斜角（action-combat §6）"))
                    break
    return findings


OPTIONAL_GATES: List[Tuple[str, GateFn]] = [
    ("A16", gate_a16), ("A17", gate_a17), ("A18", gate_a18), ("A19", gate_a19),
    ("A20", gate_a20), ("A21", gate_a21),
]


GATES: List[Tuple[str, GateFn]] = [
    ("K1", gate_k1), ("K2", gate_k2), ("K3", gate_k3), ("K4", gate_k4),
    ("K5", gate_k5), ("K6", gate_k6), ("K7", gate_k7), ("K8", gate_k8),
    ("K9", gate_k9), ("K10", gate_k10), ("K11", gate_k11), ("K12", gate_k12),
    ("K13", gate_k13), ("K14", gate_k14), ("K15", gate_k15), ("K16", gate_k16),
    ("K17", gate_k17),
]

REQUIRED_FOR_FULL = ("01", "02", "03", "04", "05")
LIGHT_REQUIRED = ("01", "03", "04")


def _load_batch_gates() -> Dict[str, List[str]]:
    """批次门映射（唯一源：scripts/batch-gates.json）；读取失败返回空映射。"""
    try:
        raw = (Path(__file__).resolve().parent / "batch-gates.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        return {str(k): [str(x) for x in v] for k, v in data.items() if isinstance(v, list)}
    except (OSError, ValueError):
        return {}


def _project_profile(project: Project) -> str:
    """standard / light（V3.23 轻量 profile）。

    判定：01 显式写「交付形态：轻量」，或检测到 03/04 轻量别名且 02/05 缺失。
    """
    text = "\n".join(project.doc("01") or [])
    if "交付形态：轻量" in text or "交付形态: 轻量" in text:
        return "light"
    has_alias = (
        (project.root / "图片生成提示词.md").is_file()
        or (project.root / "视频生成提示词.md").is_file()
        or bool(list(project.root.glob("视频生成提示词_*.md")))
    )
    if has_alias and project.doc("02") is None and project.doc("05") is None:
        return "light"
    return "standard"


def main(argv: List[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    if sys.version_info < MINIMUM_PYTHON:
        print("check.py requires Python %d.%d+, running %d.%d"
              % (MINIMUM_PYTHON[0], MINIMUM_PYTHON[1], sys.version_info[0], sys.version_info[1]))
        return 2

    ap = argparse.ArgumentParser(description="vigen 项目文件机械校验（K1-K17 + A16-A21 opt-in）")
    ap.add_argument("project_dir", nargs="?", help="项目目录（含 01-06 Markdown）")
    ap.add_argument("--partial", action="store_true",
                    help="只核对已有文档；缺文档的门静默跳过（全量要求 01-05 齐备）")
    ap.add_argument("--gate", nargs="?", const="", default=None,
                    help="只跑指定门，可用逗号分隔，如 K1,K5（显式空值=用法错误）")
    ap.add_argument("--video-variant", default=None,
                    help="轻量项目：选择 视频生成提示词_<后缀>.md（如 9x16）")
    ap.add_argument("--batch", default=None,
                    help="中间批只跑映射门（03/04/05/milestone）；--gate 优先")
    ap.add_argument("--batch-list", action="store_true", help="打印批次门映射")
    args = ap.parse_args(argv[1:])

    batch_map = _load_batch_gates()
    if args.batch_list:
        for name, gates in batch_map.items():
            print("%s: %s" % (name, ", ".join(gates)))
        return 0
    if not args.project_dir:
        ap.error("the following arguments are required: project_dir")

    root = Path(args.project_dir)
    if not root.is_dir():
        print("项目目录不存在：%s" % root)
        return 2
    project = Project(root, args.video_variant)
    doc01 = project.doc("01")
    doc04 = project.doc("04")
    if project.video_variant_missing:
        print("未找到视频生成提示词_%s.md——检查 --video-variant 后缀" % args.video_variant)
        return 2
    if doc01 is None and doc04 is None:
        print("项目目录内无 01/04 文件——未按 vigen 01-06 契约组织，跳过")
        return 2
    all_gates = GATES + OPTIONAL_GATES
    valid = {g for g, _ in all_gates}
    selected: Optional[set] = None
    if args.gate is not None:
        if not args.gate.strip():
            print("门列表为空：--gate 需要至少一个门（如 --gate K1,K17）；")
            print("空列表=未执行任何检查，不作为通过。")
            return 2
        wanted = {g.strip().upper() for g in args.gate.split(",") if g.strip()}
        if not wanted:
            print("门列表为空：--gate 需要至少一个门（如 --gate K1,K17）；")
            print("空列表=未执行任何检查，不作为通过。")
            return 2
        if "K18" in wanted:
            wanted.discard("K18")
            wanted.add("A20")
            print("提示：K18 已更名为 A20（已按 A20 执行）")
        bad = wanted - valid
        if bad:
            print("未知门：%s（合法取值：%s）" % (", ".join(sorted(bad)), ", ".join(g for g, _ in all_gates)))
            return 2
        selected = wanted
    elif args.batch is not None:
        if not args.batch.strip():
            print("批次为空：--batch 需要批次名（--batch-list 查看合法取值）")
            return 2
        gates = batch_map.get(args.batch)
        if gates is None:
            print("未知批次：%s（合法取值：%s）" % (args.batch, ", ".join(batch_map)))
            return 2
        wanted = {g.strip().upper() for g in gates if g.strip()}
        if not wanted:
            print("批次 %s 的门列表为空——未执行任何检查，不作为通过" % args.batch)
            return 2
        bad = wanted - valid
        if bad:
            print("批次 %s 含未知门：%s" % (args.batch, ", ".join(sorted(bad))))
            return 2
        selected = wanted

    findings: List[Finding] = []
    rc_extra = 0
    for note in project.notes:
        findings.append(Finding("PRE", DOC_FILES["04"], 0, note))
    if not args.partial:
        profile = _project_profile(project)
        required = LIGHT_REQUIRED if profile == "light" else REQUIRED_FOR_FULL
        if profile == "light":
            print("profile: 轻量（03/04 使用别名；02/05 可缺省）")
        variant_files = sorted(project.root.glob("视频生成提示词_*.md"))
        for key in required:
            if key == "04" and project.doc(key) is None and variant_files:
                # 变体未选择已在 notes 转为 PRE finding——不重复报缺文件
                continue
            if project.doc(key) is None:
                findings.append(Finding("PRE", DOC_FILES[key], 0,
                                        "全量校验缺文件 %s（只跑部分文档请用 --partial）" % DOC_FILES[key]))
    for gate_id, gate_fn in (all_gates if selected is not None else GATES):
        if selected is not None and gate_id not in selected:
            continue
        try:
            findings.extend(gate_fn(project, args.partial))
        except Exception as exc:      # 单门崩溃不吞掉其他门的 findings
            findings.append(Finding(gate_id, "-", 0, "内部错误：%s: %s" % (type(exc).__name__, exc)))
            rc_extra = 2

    for f in findings:
        loc = "%s:%d" % (f.file, f.line) if f.line else f.file
        print("[%s] %s: %s" % (f.gate, loc, f.message))
    blocked = sum(finding.blocking for finding in findings)
    if blocked:
        print("check: %d 项未通过（不过不进下一阶段——SKILL.md 硬规则 15）" % blocked)
        return rc_extra or 1
    print("check: 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
