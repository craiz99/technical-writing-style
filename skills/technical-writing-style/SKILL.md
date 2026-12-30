---
name: technical-writing-style
description: >-
  Use when drafting, restructuring, or reviewing technical reports, design docs,
  RFCs, architecture proposals, research or benchmark write-ups, or executive
  technical summaries where clear argument structure, readable sections and
  paragraphs, and varied, natural prose matter.
license: MIT
---

# Technical Writing Style

Write and edit technical reports so a busy engineer or decision-maker grasps the conclusion on the first screen, follows the logic without rereading, and can verify every claim.

## Core Principles

1. **Bottom-line-up-front structure—never print the label "BLUF".** Lead the document, every major section, and every analytical paragraph with its conclusion or claim, then supply the supporting logic and evidence. Never write literal labels like `BLUF:` or `Bottom Line Up Front` in the report itself; let the opening sentences carry that weight naturally.
2. **Preserve facts and uncertainty.** Never fabricate benchmarks, denominators, incidents, citations, or anecdotes to sound specific. When restructuring an existing draft, keep every verified fact—reorganize rather than silently summarizing away detail.
3. **One term per concept.** Name each system, component, or metric consistently throughout the document. Do not rotate synonyms for variety.
4. **Stand-alone artifact.** Never refer to chat history, review threads, prompts, or agent sessions inside the report.
5. **Respect edit intent.** If the user asks for feedback or does not explicitly ask for edits, return a structured critique without rewriting the document.
6. **Preserve natural sequence where needed.** Keep chronological logs (such as incident timelines) or step-by-step procedures in natural order rather than forcing a top-down argument pyramid onto them; apply only the clarity, cohesion, and rhythm layers.
7. **Orwell Rule 6 escape hatch.** Every style guideline below is a default, not a quota. If obeying a rule makes a sentence awkward, choppy, or less accurate, break the rule and keep the better sentence.

---

## Stage 1: Build and Validate a Hierarchical Outline

Build and validate the argument structure *before* drafting or rewriting prose. Run this stage internally and deliver the finished report in one pass unless the user explicitly asks to review an outline first.

### One-Screen Opening With High-Level Evidence

Do **not** constrain the opening with an arbitrary word count—hard word caps encourage clause stuffing and dense slop. Instead, enforce **structural completeness with high-level evidence only**:

- **Lead with the answer**: State the core conclusion, recommendation, or headline finding in the opening 1–2 sentences.
- **Anchor 2–4 MECE pillars with high-level evidence**: Lay out the mutually exclusive, collectively exhaustive (MECE) reasons or findings supporting that conclusion, pairing each with its headline metric or key outcome.
- **Surface every decision or ask**: If the reader must approve, choose, or own an action, list each ask with its options, recommendation, and owner/next step right in the opening.
- **Keep deep detail in the body**: Save granular methodology, raw breakdowns, edge-case caveats, and historical backstory for body sections so the opening fits comfortably on one readable screen without compressing sentences.

### Hierarchical MECE Outlining

Outline top-down before writing paragraphs, and recurse on large sections:

- **Draft top-level `H2` headings as testable claims**, not generic topic labels, forming a MECE set that supports the opening conclusion.
  - Weak: `## Performance Analysis`
  - Strong: `## Connection pooling cuts p99 checkout latency by 42%`
- **Recurse on big or complex sections**: When an `H2` covers multiple sub-arguments or substantial detail, expand it into a MECE sub-outline of `H3` claim headings or paragraph-level claim bullets before writing prose. Verify the argument holds at each level before fleshing it out.
- **Heading-only test**: Read only the title and headings from top to bottom. If a reader cannot follow the core argument from headings alone, tighten the outline before drafting.
- **Flag broken logic**: If supporting points overlap or leave an obvious gap that prevents a clean MECE grouping, tell the user what is missing rather than forcing a tidy pyramid onto weak reasoning.

---

## Stage 2: Expand Into Cohesive Prose

Load [references/cohesion-and-structure.md](./references/cohesion-and-structure.md) and flesh out the validated outline section by section:

- **Paragraph architecture**: One controlling idea per paragraph. Open with a clear topic sentence. Each paragraph must advance the argument so paragraphs cannot be shuffled without breaking the logic.
- **Sentence-to-sentence cohesion**: Put established context first (**Old-before-New**) and place the key new finding at the end of the sentence (**Stress Position**). Keep grammatical subjects consistent across a paragraph (**Topic Strings**)—use passive voice *intentionally* when needed to preserve the anchor subject.
- **Characters and actions**: Name the real actor as the grammatical subject and express the action as a concrete verb. Unpack nominalizations (`"conducted an evaluation of"` -> `"evaluated"`).
- **Visual hierarchy**: Default to cohesive narrative paragraphs (typically 2–5 sentences). Use tables for multi-attribute comparisons (subject in column 1, verdict/action/owner in the last column) and parallel bullet lists only for 3+ discrete items introduced by a complete sentence. Never restate table values verbatim in adjacent prose.
- **Evidence hygiene**: Attach units, time windows, and sources to numbers. Mark uncertain or external claims explicitly (`verified`, `inferred`, `unverified`).

---

## Stage 3: Rhythm, Anti-Slop, and Diagnostic X-Ray

Load [references/rhythm-and-anti-slop.md](./references/rhythm-and-anti-slop.md) and run a dedicated prose-craft pass after structure and facts are settled.

### Run the Deterministic Diagnostic (When Shell Is Available)

Run the bundled zero-dependency Python diagnostic against the draft:

```bash
python3 scripts/prose_audit.py path/to/draft.md
```

Use `--json` for structured output or `-` to read from stdin. Treat the output as an **editorial X-ray, never a score to game**:

- Inspect **flat stretches** (`>=3` consecutive sentences of nearly identical length) and **staccato runs** (`>=3` consecutive short sentences of `<=10` words).
- Inspect **repeated openers** (`>=3` consecutive sentences starting with the same word or 2-word phrase) and bare `"This "` / `"It "` openers lacking a clear noun.
- Check **generic heading flags**, **long paragraphs (`>120` words)**, **bullet-to-prose balance**, and **high-precision AI-tell matches**.

### Apply Rhythm and Anti-Slop Refinements

- **Vary sentence length naturally**: Mix short, medium, and occasional single-thought complex sentences according to idea complexity. Keep a claim's condition, cause, or exception inside the sentence rather than chopping it into staccato fragments.
- **Cut structural AI crutches**: Delete `"Not X, but Y"` / `"It isn't X; it's Y"` pivots (state `Y` directly), negative listing (`"Not A. Not B. C."`), trailing `-ing` commentary (`"...highlighting the need for..."`), forced triads, and throat-clearing openers.
- **Calibrate depth to the reader** and **protect precision**: Keep exact code symbols, file paths, quotations, numbers, and calibrated uncertainty intact during style edits.

---

## Stage 4: Cold-Reader Verification

Before delivering the final report, verify four items:

1. **Heading-only scan**: Confirm the title plus `H2`/`H3` headings convey the full argument without generic filler labels.
2. **Evidence and unit check**: Confirm every headline metric includes its unit, measurement window, and source, and every unverified assumption is flagged.
3. **Zero literal "BLUF" / zero session leaks**: Confirm `"BLUF"` does not appear as a label and no chat/prompt/agent references leak into the document.
4. **Skeptical reader test**: Write 5 tough questions the target decision-maker would ask. On high-stakes reports (when subagents are available), dispatch a fresh subagent with *only* the report file and those 5 questions; patch any section where the cold reader hesitates or misreads.
