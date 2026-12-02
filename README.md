# vigen — AI Video Production Assistant Skill

**English** | [简体中文](README.zh-CN.md)

Turn one idea or one script into a complete, copy-paste-ready video production plan. Built for people with no film background: shot design, camera movement, transitions, lighting, and prompt engineering are filled in automatically. You answer an intake questionnaire and make decisions at three gates (GATE0 / GATE1.5 / GATE1).

> This README is an introduction and navigation guide, not the rulebook. The authoritative rules live in the reference files (listed below).

## What it solves

The hard part of AI video is not "having tools"; it is "knowing how to direct them". This skill addresses:

| Pain point | Where the fix lives |
| --- | --- |
| Images look AI-greasy, flat, or stiff | "Describe how this photo was shot" + four composition-tension methods → [realism.md](references/realism.md) |
| Color drifts across segments | Film-wide palette (3-5 hex colors assigned by area; color + placement in every prompt) → [styles.md](references/styles.md) |
| Prompts are vague; the model does not understand | Three-layer semantic binding + positive guidance over negative constraints (model-specific) → [prompt-rules.md](references/prompt-rules.md) / [knowledge-index.md](references/knowledge-index.md) |
| Complex actions will not generate | Lock anti-prior poses with a first-frame image; the video prompt only writes subsequent motion → [prompt-rules.md](references/prompt-rules.md) |
| Characters/scenes/props drift across images | Four-layer anchoring, six hard reference-image standards, head/body separation, cross-referencing, one authoritative reference per object, three-tier costume locking, fact inheritance → [consistency.md](references/consistency.md) |
| Prop state confusion (carried / not carried) | Six prop rules, multi-state sheet → crop singles, split combination props, per-shot position ledger → [prompt-rules.md](references/prompt-rules.md) / [consistency.md](references/consistency.md) |
| Reference images fight each other | Keep one authoritative image per object; downgrade or crop the rest → [consistency.md](references/consistency.md) |
| A complex scene will not fit in one clip | Split into skeleton-B single-shot clips and join in editing → [prompt-rules.md](references/prompt-rules.md) |
| Actions violate physics | Three-stage action + ENDING FRAME + second-level timing → [prompt-rules.md](references/prompt-rules.md) |
| Voice timbre drifts across clips | Model-specific voice route (native voice / H3 timbre extraction / cosyvoice) + vocal description formula → [consistency.md](references/consistency.md) |
| One clip contains only one shot | Skeleton A multi-shot segment formula is the default → [prompt-rules.md](references/prompt-rules.md) |
| Repetitive camera moves, dull transitions | R1-R7 camera-function table + 40 moves + 8 generation-side / 5 editing-side transitions + peak-emphasis methods → [cinematography.md](references/cinematography.md) |
| Long series forgets details | `00_story_state.md` updated every episode + tail-frame handoff → [consistency.md](references/consistency.md) |
| Plot gets silently changed | Plot-point checklist with 100% coverage validation → [screenwriting-craft.md](references/screenwriting-craft.md) |
| Paid short drama: episode count, paywall placement | Project brief (tier / episodes / track / emotion contract / unit chain / paywall) + first-three-episode beat cards → [short-drama-market.md](references/short-drama-market.md) |
| Vertical-drama dialogue is hard to follow or slow | Form B coverage rules (same-round answer / 15-second four beats / episode settlement / monologue quota) → [screenwriting-craft.md](references/screenwriting-craft.md) §1.9 |
| Script hits content red lines | Filing category + 11 red lines + sensitive-word replacement → [content-compliance.md](references/content-compliance.md) |
| Wasting money on unnecessary assets | Asset reference matrix first; zero-reference assets are not generated; one-shot props get no reference image → [prompt-rules.md](references/prompt-rules.md) §1.4 |
| Generation fails; no idea how to recover | Structure-first fallback ladder → [SKILL.md](SKILL.md) |
| Prompts get blocked by moderation | Reactive downgrade: reuse registered patterns, then wording → composition → split solo → binary search → [content-safety.md](references/content-safety.md) |
| Negative words do not work, or make it worse | Check for conflict with positive intent first → [knowledge-index.md](references/knowledge-index.md) |
| Skill VFX / magic circles / sword aura / particles | Niagara three-layer lighting + mage / archer / swordsman forms + motion trails → [vfx-effects.md](references/vfx-effects.md) |
| Add or change shots mid-project | Living-script revision (local reflow, stable shot IDs) → [SKILL.md](SKILL.md) |
| Characters teleport / swap / disappear between segments | Segment blocking ledger + 04 blocking score + continuity iron rules → [consistency.md](references/consistency.md) |
| Cuts feel harsh; actions do not connect | Action bridge at every cut (previous shot's ending → this shot's opening) → [templates-04.md](assets/templates-04.md) |
| Crowd extras change every shot; colors clash | Group anchor table + group reference sheet (costume only; avoid protagonist colors) → [templates-02.md](assets/templates-02.md) / [templates-03.md](assets/templates-03.md) |
| Negative words: where do they go? | Two-part negative block (global + per-segment continuity, when the model supports a negative field) → [templates-execution.md](assets/templates-execution.md) §7 |
| Image prompts get longer and the image gets deader | Two-tier image constraint budget (technical sheet full / narrative concise-intent) → [prompt-rules.md](references/prompt-rules.md) 0.12 |
| Every segment needs a first-frame image (costly) | Seedance projects skip L1 scene images; H3/happyhorse still require them → [prompt-rules.md](references/prompt-rules.md) §1.3 |
| Structure is right but density is low; shots read like an outline | Per-shot blocking + background action line + lens mm + four-group negative library + light-evolution line → [templates-04.md](assets/templates-04.md) |

## Workflow

```
GATE0 intake + alignment
  → Phase 1a script writing ─GATE1.5 script lock─→ Phase 1b shot design + anchoring ─GATE1 confirm─
  → Phases 2-4 image prompts (asset matrix first) → Phase 5 video prompts + dialogue table
  → Phase 6 edit list → (series: update 00_story_state)
```

Three stops: **GATE0** (questionnaire + requirement alignment), **GATE1.5** (script lock — never move to shot design before this), **GATE1** (anchoring confirmation). The lock covers the story skeleton and plot-point checklist; the shot table remains a living document (later additions follow the living-script revision path).

**Execution contract (V3.16)**: see the [execution contract](references/production-workflow.md) (section 4) for batch preparation, evidence, and acceptance checks.

**Project layout**: single video `<project>/01-06`; series `<series>/00_story_state.md + ep01/…ep02/…`.

Files produced per project (Markdown is the creative source of truth):

| File | Contents |
| --- | --- |
| `00_story_state.md` | Series only: project brief (vertical drama) + plot summary / character state / prop state / previous tail frame / foreshadowing — updated after every episode |
| `01_plan_and_script.md` | GATE0 alignment record + project brief (single video) + short-drama episode structure (settlement / mid-episode hook / cliffhanger) + GATE1.5 lock record + scene script + plot-point checklist + shot overview table (living document, stable shot IDs) + batch production cards + batch validation records + change log |
| `02_anchoring.md` | Target models / color palette / characters / scenes (LOCATION MAP + four views) / props / style bible |
| `03_image_prompts.md` | Asset reference matrix + character / prop / scene / scene-image references (L1-L4 grading) + content-safety wording (high-risk projects) |
| `04_video_prompts.md` | Skeleton A multi-shot segment formula by default / skeleton B single-shot (exception); duration hard checks + tail-frame handoff |
| `05_voice_dialogue.md` | Dialogue ledger + vocal description formula (identity preamble + six parameters) + voice-reference assets + SPEAKER LOCK |
| `06_edit_list.md` | Assembly / transition implementation / transition audio / BGM / grading / export |

## Model capabilities and prompt strategy (2026-11)

| Model | Generation mode | Segment-start scene image (L1) | Video/audio reference | Current state |
| --- | --- | --- | --- | --- |
| **Seedance / Jimeng (Seedance models)** | Reference-to-video (multimodal) | **Not required by default** | Yes (video / voice) | Highest text adherence in current tests; a 3-minute case study used 8 segments with zero scene images |
| **MiniMax-H3** | t2va / first frame / first+last frame / Ref2VA | **Required**, including **environment-changing cut points** | Yes (images ≤9, video ≤3, audio ≤3, total ≤12) | Visual quality drops noticeably without scene images; use multi-frame alignment or split segments |
| **happyhorse-1.1** | t2v / i2v / r2v (images only) | **Required** | No | No multi-frame alignment; split cross-environment cuts |

### Seedance: scene images are optional

Tested: Seedance reference-to-video plus a detailed video prompt and character / scene / prop reference images is enough. Segment-start scene images can be skipped. The 3-minute case study *Chang'an, Bright as Day* used 8 video segments with zero generated scene images; its "first frame" was a frame extracted from the previous segment's tail, not a newly generated image. Important: **L2 pose-lock images for anti-prior or contact actions are still required** — text cannot reliably lock a pose, regardless of how well the model follows prompts.

### H3: scene images are part of image quality

For H3, one first-frame image at the start of a segment is not enough. When a cut inside the segment changes the environment, lighting, or spatial layout, the absence of a matching scene image makes visual quality drop sharply. The procedure:

1. Always generate the segment-start L1 image.
2. For an **environment-changing cut point**, generate a cut-point frame and pin it to the second with the H3 multi-frame alignment recipe (`Picture k` at `t` seconds).
3. If the provider does not support multi-frame alignment, **split the cross-environment cut into its own generation segment** (one environment per segment), making that shot the new segment's L1.
4. Cuts within the same environment and axis (coverage / shot-reverse-shot) do not need an extra image. happyhorse has no multi-frame alignment; split cross-environment cuts the same way.

### Making H3 approach Seedance through prompt optimization

H3 and Seedance differ in reference-to-video capability and text adherence. **They can be brought closer; they cannot be made identical.** Eight practices close most of the gap:

1. **Write the opening state in full.** Without a first frame, the segment-opening shot must specify camera position, shot size, composition, lighting, subject position, and lens mm in the 04 body — Seedance can start a frame from text; H3 needs the text to describe what the first frame looks like.
2. **Upgrade the blocking ledger to per-shot routes + background action lines.** H3 segments contain more cuts; discontinuous character positions and background action amplify the "new cast every shot" feeling.
3. **Write an action bridge at every cut.** At least one of action / eyeline / sound must carry over from the previous shot's last beat to this shot's first beat.
4. **Add a light-evolution line.** Opening light → mid-segment change → closing light, preventing color/light jumps across cuts.
5. **Generate cut-point scene images for environment changes.** Pin them to the second when multi-frame alignment is available; otherwise split the segment.
6. **Use the four-group negative library.** Image quality/material, background motion/camera, continuity, music/subtitles. When the model has a dedicated negative field, write it as two parts: global list + per-segment continuity list.
7. **Write density into every shot.** Lens mm, camera-move ID, three-stage action / second-level timing, sound evolution. The case study's "thickness" comes from complete per-shot information, not from stacked adjectives.
8. **Do not compress the prompt structure.** H3's gap is not solved by deleting words; blocking, lighting, and continuity details all have to stay.

> Bottom line: an optimized H3 can get visibly close to Seedance's finish, but it does not become the same model. The goal is to narrow the gap, not to claim equivalence.

## Directory layout (the single source of truth for rules)

```
├── SKILL.md              # Trigger conditions + stage table & gates + intent routing + 24 hard rules (points + pointers) + rule-ownership map + efficiency discipline (read discipline / parallelism / stop points / E2) — ~34 KB; per-stage steps live in references/stage-*.md
├── references/
│   ├── stage-0-gate0.md  # Stage card: GATE0 questionnaire + alignment duty + project layout/versioning/light mode + small-project lane
│   ├── stage-1-script.md # Stage card: 1a script writing + GATE1.5 sign-off
│   ├── stage-1b-storyboard.md # Stage card: 1b storyboard + anchoring sheet + GATE1 text confirmation
│   ├── stage-2-4-images.md # Stage card: 2-4 image prompts (03)
│   ├── stage-5-video.md  # Stage card: 5 video prompts + dialogue (04/05)
│   ├── stage-6-edit.md   # Stage card: 6 edit list (06) + series wrap-up
│   ├── screenwriting-craft.md # Script craft: seven-hole self-check + dialogue-as-action + scene engine + payoff + seven opposition forms + four misunderstanding tests + hook discipline + three-layer story + GATE1.5 + Form B vertical drama + source-compression ledger
│   ├── short-drama-market.md # Platform short-drama planning: tiers / episode counts / 40 tracks / genre / emotion contract / unit chain / paywall / first-three-episode beat cards (vertical drama only)
│   ├── content-compliance.md # Filing category + 11 red lines + violence/superstition specifics + sensitive-word replacement (vertical drama only)
│   ├── prompt-rules.md   # Umbrella: shared cognition 0.1-0.11 (semantic binding / anti-prior / positive-vs-negative / timestamps / pitfalls / technical actions / orientation / direction anchors / quantifiable constraints) + volume index + checks (A1-A16 + 13 spot checks + K17 + A16-A21 opt-in)
│   ├── prompt-images.md  # Images volume: 0.5 reference-image standards + 0.12 constraint budget + §1 image skeletons 0/1/2/3/4/4·5 + §3.1 twelve slots
│   ├── prompt-video.md   # Video volume: 0.7 generability + 0.13 action density + 0.14 filmability + §2 skeletons A/B (incl. pronoun discipline / selector / generation path) + §3.2 slots + §3.5 dialogue markers + §3.6 reference-attachment (incl. §3.7)
│   ├── models.md         # Model capability profiles + generation-path decision + model-switch guide (Seedance/H3 action-density rows)
│   ├── cinematography.md # Main volume: R1-R7 camera-function table + five motivation categories + 40 moves + physical-parameter examples + shot semantics + pitfalls & smoothing + lighting library
│   ├── cinematography-transitions.md # Transitions volume: 8 generation-side + 5 editing-side (mandatory choice for the transition column)
│   ├── cinematography-shots.md # Shot-size volume: size table + dialogue coverage + working sizes + vertical safe zones
│   ├── cinematography-rhythm.md # Rhythm volume: shot-duration baseline + five rhythm methods + short-drama rules + peak emphasis + 15/30/60s templates
│   ├── cinematography-scenes.md # Sequence volume: seven high-frequency scene sequences (read on hit)
│   ├── realism.md        # De-AI look + four tension methods + surface tiers + anatomy constraints + animal physicality layer + period discipline + physicalized text
│   ├── styles.md         # 16 style library (incl. Pixar 3D) + color palette + style extraction + project isolation
│   ├── consistency.md    # Nine-item lock list + costume locking + persistent scene elements + master-fact list + four prop time-arc fields (unique instance / opening state / transition points / end state) + body-prop spatial ledger + segment blocking / group anchoring + bad-reference handling + four-layer anchoring + reference-image standards + character routing / baseline-reference method + minimal reference set + voice extraction + series memory + failure propagation
│   ├── content-safety.md # Reactive moderation downgrade: wording solutions + composition patterns + ladder + explicit negation + failure classification
│   ├── knowledge-index.md# Extension-knowledge router (read on hit) + negative-word adjudication
│   ├── examples.md       # Complete example
│   ├── action-combat.md  # [extension] Combat engine: exchange ledger + defense three-states + physical-force writing (suppression/weight/fatigue) + damage accumulation + close-quarter density + impact presentation + camera/amplitude rules + shot rhythm/invisible cuts + 5-dimension mapping + 4-style render blocks + 30s case + style quick-reference + combat diagnostics
│   ├── martial-arts-moves.md # [extension] Traditional martial-arts move vocabulary (on demand): 24 style sections + 36 locks + 36 kicks + 67 judo throws + situational index (advance/combo/hand/foot/deflection/two-limb/finisher); original characters and fictional/IP schools removed
│   ├── vfx-effects.md    # [extension] Skill VFX: Niagara three-layer lighting + mage/archer/swordsman forms + motion trails + failure-mode negative list
│   ├── cinema-grade-params.md # [extension] Cinema parameter block + anime four-view sheets
│   ├── expressions.md / director-styles.md / extended-views.md / emotion-craft.md / ugc-realism.md / anime-to-real.md  # [extensions]
│   ├── learning-guide.md # Learning guide (defect list / usage boundaries / source ledger) — not in the daily execution path
│   ├── execution-pitfalls.md # Execution-side pitfalls (not in Module Map/runtime)
│   ├── production-workflow.md # Production workflow details: change-impact matrix / live-script revision / stable shot IDs / segment units / canvas sync / six execution-contract rules / §6 failure handling (fallback ladder / diagnosis / two-round escalation / defect propagation / result states)
│   └── _archive-suspended-claims.md  # Archived suspended claims (do not read/use)
├── assets/
│   ├── templates.md      # Master index for 00-06 templates (volume entry points + legacy-section stubs; bodies split into templates-00…06)
│   ├── templates-00.md   # 00_series state: order form / episode synopsis / character & prop state / previous tail frame / unresolved threads
│   ├── templates-01.md   # 01_plan & script: status card / change list / GATE0 record / script / beat sheet / duration budget / plot points / shot table / fight ledger / segment state / validation record
│   ├── templates-02.md   # 02_anchoring: style bible / palette / negative list / group / character / costume / scene / prop anchors
│   ├── templates-03.md   # 03_image prompts: asset matrix / safety wording / empty shots / §1.5-1.7 / prop / scene / scene-image references
│   ├── templates-04.md   # 04_video prompts: skeleton-A segment template + skeleton-B single-shot template
│   ├── templates-05.md   # 05_voice & dialogue: no-dialogue branch / dialogue list / delivery library / voice reference / SPEAKER LOCK
│   ├── templates-06.md   # 06_edit list: assembly / audio layers / grading / de-grease / stabilization / offload / export
│   ├── templates-character.md  # Character reference templates (0a combined sheet default / split fallback / 0c / multi-face strip / 0d)
│   ├── templates-assets.md     # Asset-system templates (asset table / character templates A·B / LOOK / expression-action matrices / scene bible / prop turnaround / 7-role palette)
│   ├── templates-execution.md  # Execution-contract templates (batch card / segment state ledger / A1-A16 validation record / nine-item segment lock / no-dialogue segment / one-page segment template with blocking score / light evolution / action bridges / two-part negative block / environment-effect ledger / segment packet / freeze card / quality defect ledger)
│   └── templates-review.md     # Independent review gate (reviewer brief + script/02/03/04/05 scorecards + review record)
├── scripts/
│   ├── check.py          # Thin validation layer (K1-K17 mechanical gates; A16-A21 opt-in; light profile + --video-variant + --batch)
│   ├── check.mjs         # Node CLI (with Python: delegates to check.py; without Python: K1-K17 subset)
│   ├── pack.py           # Batch-production efficiency tool (segment packet / freeze card)
│   ├── batch-gates.json  # Single source for batch gate mapping (03/04/05/milestone)
│   ├── check-core.mjs    # Shared helpers for check.mjs
│   ├── check-gates-a.mjs # K1-K6 gates
│   ├── check-gates-b.mjs # K7-K12 gates
│   ├── check-gates-c.mjs # K13-K14 gates
│   ├── check-gates-d.mjs # K15-K16 gates
│   ├── check-gates-e.mjs # A16/A17/A18/A19 optional audits
│   ├── check-gates-f.mjs # K17 prompt hygiene
│   ├── check-gates-g.mjs # A20 action-chain diagnostic (opt-in; renamed from K18)
│   ├── vigen_md.py       # Python parsing layer
│   ├── vigen-md.mjs      # Node parsing layer (aligned with vigen_md.py)
│   ├── lint_docs.py      # Doc ownership / gate-name consistency lint (dev self-check)
│   ├── selftest.sh       # Self-test entry (lint + core-gate fixtures + Node delegation/subset boundary)
│   └── export.py         # Delivery packaging (snapshot + manifest + checksums; does not assert approval)
└── tests/
    ├── test_check.py       # check.py unit tests (122 tests; includes test_export)
    ├── check-mjs.test.mjs  # check.mjs K1-K17 + A16/A17/A18 parity (132 tests)
    ├── baseline-record.md  # TDD record
    ├── baseline-checkpy-record.md  # Real-project false-positive observations
    └── fixtures/           # good/bad sample projects
```

## Current model stack (2026-11)

- Image: gpt-image-2 / gpt-image-2.5 (text-to-image, single-reference, multi-reference; 2.5 supports up to 32,000 prompt characters, 1-16 edit inputs, mask/markup)
- Video: happyhorse-1.1 (3-15s) / MiniMax-H3 (4-15s) / Seedance·Jimeng (reference-to-video)
- Voice: native video-model voice by default; cosyvoice TTS alignment when strict timbre consistency is required
- Editing: CapCut / Jianying

> models.md records supported capabilities only (mode / duration / resolution / reference-asset limits). "Model quirks" claims from research are archived as suspended; rules validated by user testing are retained with their evidence.

## V3.23 changes (2026-11)

- **Master-fact list + A19**: 02 records camera height/angle/figure scale/key object positions with a `master-fact marker`; 01/03/04 repeat them verbatim; `--gate A19` checks it (opt-in).
- **Change-impact propagation + project status card**: before switching model/duration/aspect/master, fill the 01 list and status card, then update downstream.
- **K14 fix**: validation uses `actual timeline > Σestimated seconds > legacy formula`; `estimated total` stays on the budget basis; changing fields to pass checks is forbidden.
- **Shot ID / light profile**: `A1v3`-style IDs parse; `图片生成提示词.md` / `视频生成提示词.md` aliases are recognized; variants use `--video-variant`.
- **Seedance defaults**: intent-level action density (0.13); skip the scene-image step entirely (fallback: one L2 pose image on failure); H3/happyhorse keep L1-L4.
- **Quality pack**: independent review gate (templates-review) + two-round escalation + defect propagation; **efficiency pack**: `pack.py segment/freeze` + `--batch` layered checks.
- **A20 action-chain diagnostic** (opt-in; renamed from K18): time-block continuity / action-lock order / prop state ledger.

## Install

```bash
# Claude Code personal skill directory (copy runtime files only)
cd vigen
mkdir -p ~/.claude/skills/vigen
cp SKILL.md ~/.claude/skills/vigen/
cp -r references assets scripts ~/.claude/skills/vigen/
```

> **Script path**: after installation, check.py lives at `~/.claude/skills/vigen/scripts/check.py`. Your project directory has no `scripts/`; always call the skill's absolute path (or resolve the skill root first). Do not write `python scripts/check.py`.
> Validate: `python ~/.claude/skills/vigen/scripts/check.py <project> --partial`
> Deliver: `python ~/.claude/skills/vigen/scripts/export.py <project> --out <outside-project-dir>` (snapshot + manifest + checksums; does not assert approval)

No manual invocation is needed after installation — intents such as "make me a short video / shot list / video prompts / multi-episode drama / Wong Kar-wai-style short" trigger it automatically; you can also call `/vigen` explicitly.

## Development documents

- [docs/history/archive/create.md](docs/history/archive/create.md) — requirements, design, and iteration log (archived)
- [docs/history/archive/research-notes.md](docs/history/archive/research-notes.md) — historical research notes (conclusions handled as suspended claims; archive only)
- [docs/history/01-v326.md](docs/history/01-v326.md) — phase record: V3.26 performance & quality
- [references/execution-pitfalls.md](references/execution-pitfalls.md) — execution-side pitfalls

## Continuous learning

**Seedance 2.5 prompt patterns are the current quality benchmark**, improved through [learning-guide.md](references/learning-guide.md):

- **Four-step learning**: study → distill → summarize → accumulate — split new material into executable rules / templates / examples; no vague summaries
- **Credibility tiers**: `[official docs]` > `[user-tested]` > `[finished sample]` > `[community methodology]`; unsourced claims do not enter the library
- **Single source of truth**: each rule is written in full in exactly one file; other places carry only "key point + pointer" — duplication is a defect (enforced since V2.8)
- **Defect list only grows**: fixed defects move to the archive with evidence

## Known boundaries

- Produces prompts and project files only; does not call generation APIs or perform editing. check.py / check.mjs only read project Markdown; they do not call APIs or modify files
- `check.mjs` (V3.24): **with Python it delegates to check.py (authoritative, full set) and returns its exit code; without Python it runs only the default K1-K17 subset**. A16-A21 are outside the default gate set and require Python; `VIGEN_NODE_NO_DELEGATE=1` forces the local subset; `VIGEN_PYTHON` / `VIGEN_CHECK_PY` override the interpreter and delegated script (tests). The old Node implementations for the extra gates remain as unregistered legacy code
- **A16 (lock-before-write)** is an opt-in audit: style-bible verbatim / on-screen REF registration / persistent presence. Technical actions and three-element orientation remain human-reviewed
- **A17 (execution-contract evidence)** is outside the default gates but required for batch acceptance. See the [execution contract](references/production-workflow.md) (section 4) for the required checks and the Node fallback
- **A18 (image constraint budget)** is an opt-in audit: flags 03 image prompts over 260 CJK characters or more than 10 constraint words; technical sheets and text-layout images are exempt. Reduce prompts per prompt-rules 0.12 after a warning; never delete load-bearing anchors just to pass A18
- **K17 (prompt hygiene)** is a default gate: 04/03 positive bodies must not contain music words; no-dialogue segments must declare "no dialogue / no narration / no voices"; sound sections need the positive closing line "no second sound, no continuous ambience". Explicitly marked negative-prompt sections are skipped
- **04 split volumes (V3.17)**: large projects may split into `04_video_prompts_volNN.md`; `04_video_prompts.md` is only an index, and check.py/check.mjs merge volumes by filename order
- **Test status**: `tests/` is a local archive and is not checked out in this repository; real-project regression (check.py vs delegated check.mjs, line-for-line) is the reference
- Platform commercial layers (tracks / episode counts / paywalls) are **planning references**, not official platform rules; this skill does not predict virality or guarantee approval
- No real-actor filming guidance; scripts must be locked by the user at GATE1.5 (self-checks assist, they do not replace the user)
- Content safety is **reactive**: unregistered patterns are not pre-emptively softened; after a block, downgrade by wording/composition and register the solution. Approval by every platform is not guaranteed
- Model capabilities are registered per "model × provider"; the same model behind different gateways may differ. Verify against the current provider before generating

## License

This project is released under the **MIT License** — see [LICENSE](LICENSE).
