# Design of `technical-writing-style`

`technical-writing-style` exists because no single open-source agent skill simultaneously handles **macro report structure**, **paragraph cohesion**, and **natural sentence variety**. This document explains the research findings behind that gap, the core tradeoffs that shaped every rule, and why the skill pairs progressive-disclosure Markdown instructions with a zero-dependency Python diagnostic.

## Why existing writing skills fall short for technical reports

An audit of 24+ published agent skills across GitHub, `skills.sh`, and `skillsdirectory.com` showed that the ecosystem splits into three disconnected islands:

1. **Report and pyramid skills** (such as `Ilexpwh/istack` `techreport`, Anthropic's `doc-coauthoring`, `millwright-labs/minto-pyramid-skill`, and `K-Dense-AI/scientific-writing`) establish strong decision-first structure, evidence provenance, and cold-reader testing. Left on their own, however, they still emit uniform 18-word sentences with scattered paragraph subjects and predictable AI phrasing.
2. **Technical house-style and cohesion skills** (such as `riekelt/technical-writer`, `cursor/plugins` `pstack/technical-writing`, `Agenta-AI/agenta` `style-editing`, and `energy-models/mathspec` `prose-writing`) encode serious craft—Joseph Williams' cohesion rules, Gopen & Swan's stress position, and Diátaxis discipline. Most target product documentation (tutorials, how-tos, API references) rather than decision-driven RFCs, benchmark reports, or executive summaries.
3. **Anti-AI-slop and rhythm skills** (such as `hardikpandya/stop-slop`, `blader/humanizer`, `conorbronsdon/avoid-ai-writing`, and `Franky100-pig/agent-skills-lab` `prose-rhythm`) catch robotic phrasing and flat cadence well. Yet they know nothing about architectural tradeoffs, experimental methodology, or executive framing—and aggressive versions often create a *second* artificial voice built out of staccato fragments.

Stacking three unrelated skills in one session solves one problem by creating two others: agents forget to trigger all three consistently, and conflicting rules collide. For example, an STE 25-word sentence ceiling directly fights a rhythm rule asking for varied complex sentences. `technical-writing-style` unifies all three layers under one trigger and one rule-precedence hierarchy.

## Core design decisions and tradeoffs

### Steer bottom-line-up-front invisibly without printing "BLUF"

Readers of engineering RFCs, benchmark reports, and executive summaries decide within the first screen whether a document deserves deeper reading. Putting the conclusion first at all three zoom levels—the document opening, each section's opening paragraph, and each paragraph's topic sentence—immediately lowers cognitive load.

We deliberately forbid writing literal labels like `BLUF:` or `## Bottom Line Up Front`. Military and memo acronyms call attention to the formatting template rather than the argument. When the opening sentences state the recommendation and key findings plainly, the reader feels the clarity without tripping over scaffolding.

### Replace arbitrary word caps with a one-screen opening and hierarchical MECE outlining

Several strong report skills force a pre-drafting verdict gate capped at 200 or 250 words. Locking the conclusion and outline *before* drafting body prose is high leverage: if you cannot articulate the core claim and 2–4 MECE supporting pillars, you are not ready to write.

Hard word limits, however, backfire on LLMs. Trying to squeeze a complex recommendation into a fixed word budget triggers clause stuffing, stacked semicolons, and unreadable compression. At the same time, banning all evidence from the opening makes it vague. Instead, Stage 1 governs the opening and structure by **separation of altitude**:
- State the core conclusion or recommendation in 1–2 direct opening sentences.
- Anchor the 2–4 MECE supporting pillars with **high-level headline evidence** (key metrics or outcomes) and surface any required decisions or asks.
- Save granular methodology, raw breakdowns, and edge-case caveats for body sections so the opening stays readable on one screen without truncating sentences.
- Build a claim-based MECE outline top-down before writing prose—and recurse into `H3` or paragraph-level sub-outlines whenever a section is large or complex.

### Keep general craft principles instead of rigid document templates

We intentionally dropped per-document-type templates (`RFC`, `Benchmark`, `Whitepaper`). Rigid section blueprints push agents into filling boilerplate headings ("Non-Goals", "Methodology", "Appendix") even when a document does not need them, obscuring the real argument. General structural craft—bottom-line-up-front framing, recursive MECE outlining, claim-based headings, and light audience-depth calibration—adapts cleanly to any technical write-up without forcing unnatural section shapes.

### Pair positive cohesion craft with negative anti-slop rules to avoid the staccato trap

First-generation "remove AI words and shorten sentences" skills frequently swap monotonous medium sentences for choppy declarative punchlines (*"Latency kills conversion. Benchmarks prove it. Nothing else matters."*). That staccato cadence has become its own recognizable synthetic fingerprint.

To avoid over-correction, this skill separates **positive craft** (`references/cohesion-and-structure.md`) from **rhythm and anti-slop** (`references/rhythm-and-anti-slop.md`):
- **Positive craft** applies Joseph M. Williams' *Style: Lessons in Clarity and Grace* and George Gopen & Judith Swan's *The Science of Scientific Writing*: put real actors in grammatical subjects, unpack nominalizations, chain sentences Old-before-New, align paragraph topic strings (allowing intentional passive voice when it preserves subject continuity), and place key new findings in the sentence's stress position.
- **Rhythm craft** flags *both* flat stretches (`>=3` similar-length sentences) and staccato chains (`>=3` sentences of `<=10` words). Keeping a claim's condition, cause, or exception inside its sentence produces natural length variation rooted in meaning rather than theatrical fragments.
- **Orwell Rule 6 escape hatch**: Every rule is a default, not a quota. Whenever a stylistic rule fights clarity or technical precision, the clearer, truer sentence wins.

### Use one progressive-disclosure package for cross-agent portability

Because `npx skills add` and manual agent installs copy only the `skills/technical-writing-style/` directory, every file referenced by `SKILL.md` lives inside that folder with relative links (`./references/*.md`, `scripts/prose_audit.py`).

Keeping `SKILL.md` concise (~100 lines) with a trigger-only YAML `description` preserves context budget on every turn while loading detailed craft references on demand:
- `references/cohesion-and-structure.md` governs Stage 2 drafting and restructuring.
- `references/rhythm-and-anti-slop.md` governs Stage 3 prose polishing, anti-slop edits, and audience-depth calibration.
- Core principles guard against misuse without heavy upfront ceremony: return a critique rather than rewriting unless edits were requested, and preserve natural sequence on chronological logs or step-by-step procedures.

### Bundle a zero-dependency Python X-ray instead of relying on LLM word counting

LLMs are notoriously unreliable at perceiving their own sentence-length uniformity or noticing that four consecutive sentences start with `"The service"`. External prose linters like Vale solve CI vocabulary checks well, yet require installing binaries and syncing style packages—friction that breaks portability across remote sandboxes and fresh laptops.

`scripts/prose_audit.py` solves that portability gap using only the Python 3.10+ standard library. It strips YAML frontmatter, fenced code blocks, tables, blockquotes, and inline code spans before computing six editorial signals:
1. **Sentence burstiness**: mean, median, standard deviation, coefficient of variation (`CV = stdev / mean`), and alternation index (`mean(|L_i - L_{i-1}|) / mean`).
2. **Flat stretches and staccato chains**: catches metronomic runs (`>=3` sentences within a 4-word band) and choppy short chains (`>=3` sentences `<=10` words) within individual paragraphs.
3. **Opener diversity**: detects `>=3` consecutive matching 1-word or 2-word openings plus bare `"This/It"` openers that signal missing antecedents.
4. **Paragraph walls and bullet-soup**: flags paragraphs over 120 words and calculates the bullet-to-prose word share.
5. **Heading-only outline scan**: extracts `H1`–`H4` headings alone, flags generic topic labels (`Overview`, `Analysis`, `Conclusion`), and catches accidental literal `"BLUF"` labels.
6. **High-precision AI-tell matches**: flags structural crutches (`"isn't just X—it's Y"`, throat-clearing, copula avoidance, stacked hedges, and stock AI vocabulary).

Following `energy-models/mathspec` and `Franky100-pig/agent-skills-lab`, `prose_audit.py` is explicitly framed as an **editorial X-ray, never a pass/fail threshold**. Gaming CV blindly creates artificial 4-word fragments next to 40-word run-ons; reading the flagged lines and revising only where prose genuinely drags keeps the tool aligned with human readers.

## Prior art and attribution

This skill builds directly on classic writing craft and open-source agent-skill patterns:

- **Foundational writing craft**: Barbara Minto (*The Pyramid Principle*), Joseph M. Williams (*Style: Lessons in Clarity and Grace*), George Gopen & Judith Swan (*The Science of Scientific Writing*), Google Developer Documentation Style Guide, William Zinsser (*On Writing Well*), Gary Provost (sentence rhythm), Amazon 6-pager narrative discipline, and George Orwell (*Politics and the English Language*, Rule 6).
- **Open-source agent-skill inspirations**: `Ilexpwh/istack` (`techreport`: claim headings, action-ending tables, epistemic tags, cold-reader testing), `riekelt/technical-writer` (non-shuffleable paragraph progression, anti-staccato clause attachment), `Agenta-AI/agenta` (`style-editing`: Joseph Williams diagnostics), `cursor/plugins` (`pstack/technical-writing` & `unslop`), `anthropics/skills` (`doc-coauthoring`: cold-subagent reader verification), `millwright-labs/minto-pyramid-skill` (applicability gating and fact preservation), `hardikpandya/stop-slop` (structural AI-crutch catalog), `conorbronsdon/avoid-ai-writing` (anti-staccato awareness), `K-Dense-AI/scientific-agent-skills` (evidence provenance), `energy-models/mathspec` (Markdown-aware sentence-length diagnostic as an instrument, not a target), and `Franky100-pig/agent-skills-lab` (`prose-rhythm`: stdlib burstiness CV and alternation index).
