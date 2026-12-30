# technical-writing-style

A portable [Agent Skill (`SKILL.md`)](./skills/technical-writing-style/SKILL.md) and zero-dependency Python prose diagnostic for drafting, restructuring, and reviewing technical reports—engineering design docs, RFCs, research/benchmark reports, and executive technical summaries.

Most AI-drafted technical reports fail in predictable ways: buried conclusions, generic topic headings (`Overview`, `Analysis`, `Conclusion`), disconnected paragraphs, and metronomic 18-word sentences packed with AI phrasing. `technical-writing-style` fixes all three layers—**document architecture**, **paragraph cohesion**, and **natural sentence rhythm**—in one progressive-disclosure skill.

Read [DESIGN.md](./DESIGN.md) for the full design rationale, ecosystem research synthesis, and tradeoff decisions behind every rule. See [examples/](./examples/) for a realistic before/after report transformation and diagnostic comparison.

---

## What It Does

1. **Bottom-line-up-front structure (without printing "BLUF")**: Steers the document, every section, and every analytical paragraph conclusion-first while banning literal `"BLUF:"` scaffolding labels.
2. **One-screen opening with high-level evidence**: Locks down the core conclusion, 2–4 MECE pillars anchored by headline evidence, and required decisions before drafting prose—without rigid word caps that cause clause stuffing.
3. **Hierarchical MECE outlining & claim headings**: Builds and validates a top-down claim outline (recursing into `H3` or paragraph-level sub-outlines for large sections) before fleshing out prose, turning generic labels (`Performance`) into scannable assertions (`Writing events to a Postgres outbox isolates checkout and preserves durability`).
4. **Paragraph cohesion (Williams + Gopen & Swan)**: Applies characters-as-subjects, Old-before-New sentence chaining, consistent topic strings, and stress-position endings.
5. **Natural sentence variety without the staccato trap**: Breaks flat stretches and repeated openers while preventing choppy 3-sentence fragment chains and structural AI crutches (`"isn't just X—it's Y"`, trailing `-ing` commentary, forced triads).
6. **Deterministic editorial X-ray (`prose_audit.py`)**: A stdlib-only Python 3.10+ script that measures burstiness (CV and alternation index), flat/staccato runs, repeated openers, generic headings, paragraph walls, bullet-to-prose ratio, and high-precision AI tells.

---

## Installation & Slash-Command Usage

This skill activates **both automatically** (when you ask an agent to write, restructure, or review a technical report) and **explicitly via slash command / skill mention**.

### 1. Google Antigravity (App, IDE, CLI, and Remote)

**Option A — One-line CLI install (global, all projects):**
```bash
npx skills add craiz99/technical-writing-style --skill technical-writing-style -g -a antigravity
```
*(Drop `-g` to install only into the current repository's `.agents/skills/`.)*

**Option B — Manual install (no Node.js required):**
```bash
git clone https://github.com/craiz99/technical-writing-style.git /tmp/tws
# Personal / global (Antigravity App, IDE, and CLI):
mkdir -p ~/.gemini/config/skills
cp -R /tmp/tws/skills/technical-writing-style ~/.gemini/config/skills/technical-writing-style

# Or cross-tool global location (loaded by Antigravity and Codex):
mkdir -p ~/.agents/skills
cp -R /tmp/tws/skills/technical-writing-style ~/.agents/skills/technical-writing-style

# Or project-scoped (commit to share with your team):
mkdir -p .agents/skills
cp -R /tmp/tws/skills/technical-writing-style .agents/skills/technical-writing-style
```

**Option C — Antigravity Web / Mobile / Remote Agents:**
- Upload `skills/technical-writing-style/` via your personal skills settings (or ask Antigravity to install it with `save_skill`), or commit it under `.agents/skills/technical-writing-style/` in your connected repository.

**Invoke in Antigravity:**
Start a session and type `/` in the composer, then select **`/technical-writing-style`**:
```text
/technical-writing-style Restructure docs/rfc-outbox.md so leadership can decide in 2 minutes. Preserve all metrics.
```

---

### 2. Claude Code

**Option A — One-line CLI install (recommended):**
```bash
# Personal (available across all projects):
npx skills add craiz99/technical-writing-style --skill technical-writing-style -g -a claude-code

# Project-scoped (only this repo, under .claude/skills/):
npx skills add craiz99/technical-writing-style --skill technical-writing-style -a claude-code
```

**Option B — Manual install (no Node.js required):**
```bash
git clone https://github.com/craiz99/technical-writing-style.git /tmp/tws
mkdir -p ~/.claude/skills
cp -R /tmp/tws/skills/technical-writing-style ~/.claude/skills/technical-writing-style
```

**Invoke in Claude Code:**
Start a new session and type **`/technical-writing-style`**:
```text
/technical-writing-style Draft a benchmark report comparing batch sizes 16, 32, and 64 from results/bench.csv.
```
You can confirm the skill is loaded by typing `/` and checking the command menu.

---

### 3. OpenAI Codex CLI

**Option A — One-line CLI install:**
```bash
# Personal (installs into ~/.agents/skills/):
npx skills add craiz99/technical-writing-style --skill technical-writing-style -g -a codex

# Project-scoped (installs into .agents/skills/):
npx skills add craiz99/technical-writing-style --skill technical-writing-style -a codex
```

**Option B — Manual install:**
```bash
git clone https://github.com/craiz99/technical-writing-style.git /tmp/tws
mkdir -p ~/.agents/skills
cp -R /tmp/tws/skills/technical-writing-style ~/.agents/skills/technical-writing-style
```

**Invoke in Codex CLI:**
Codex exposes skills via `$` mentions and the `/skills` menu (as well as automatic description matching):
```text
$technical-writing-style Review docs/migration-rfc.md for structure, paragraph flow, and sentence variety (review only, do not rewrite yet).
```

---

## Running the Prose Diagnostic Directly

`prose_audit.py` requires only Python 3.10+ (zero third-party packages):

```bash
# Markdown report (default):
python3 skills/technical-writing-style/scripts/prose_audit.py path/to/report.md

# Machine-readable JSON:
python3 skills/technical-writing-style/scripts/prose_audit.py --json path/to/report.md

# Pipe from stdin:
cat path/to/report.md | python3 skills/technical-writing-style/scripts/prose_audit.py -
```

Run the unit test suite:

```bash
python3 -m unittest discover -s tests -v
```

---

## Repository Layout

```text
technical-writing-style/
├── LICENSE
├── README.md
├── DESIGN.md                                # Design rationale, research synthesis, and tradeoffs
├── skills/
│   └── technical-writing-style/             # Self-contained skill folder copied on install
│       ├── SKILL.md                         # Core 4-stage workflow & rules (~100 lines)
│       ├── references/
│       │   ├── cohesion-and-structure.md    # Invisible BLUF, MECE, Williams & Gopen-Swan cohesion
│       │   └── rhythm-and-anti-slop.md      # Natural cadence, anti-staccato, AI crutches, audience calibration
│       └── scripts/
│           └── prose_audit.py               # Zero-dependency Markdown prose diagnostic
├── tests/
│   └── test_prose_audit.py                  # Unit test suite
└── examples/
    ├── before_report.md                     # Realistic flawed AI technical report draft
    ├── after_report.md                      # Transformed report using technical-writing-style
    └── audit_comparison.md                  # Real prose_audit.py before/after outputs
```

## License

MIT — see [LICENSE](./LICENSE).
