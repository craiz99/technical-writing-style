# Document Structure, Visual Hierarchy, and Paragraph Cohesion

Apply these rules during **Stage 2** when drafting new prose or restructuring an existing report. They combine top-down structural logic (Minto Pyramid / SCQA) with sentence-and-paragraph cohesion craft (Joseph M. Williams' *Style: Lessons in Clarity and Grace* and Gopen & Swan's *The Science of Scientific Writing*).

---

## 1. Document & Section Architecture

### Invisible Bottom-Line-Up-Front Spine
- Put the takeaway first at **three zoom levels**:
  1. **Document level**: The opening gives the verdict, supporting pillars, and asks before background or evidence.
  2. **Section level**: Open every `H2`/`H3` section with the section's main claim in paragraph 1, then unfold evidence, edge cases, and mechanics.
  3. **Paragraph level**: Open every analytical paragraph with its controlling topic sentence.
- **Never write the literal label `"BLUF"`** (or `"Bottom Line Up Front:"`) in a finished report. Readers should *feel* the directness immediately without seeing the scaffolding.

### MECE Grouping and Recursive Claims
- Group supporting points into **2–4 mutually exclusive, collectively exhaustive (MECE)** pillars. Five or more peer sections usually signal two themes that should be merged or nested.
- **Claims, not topics**: Every top-level pillar and `H2` heading should assert a testable statement rather than name a category.
  - Topic (weak): `## Caching`
  - Claim (strong): `## Read-through caching eliminates 68% of primary database queries`
- **One argument per document**: If a draft tries to answer two unrelated decisions, split it into two linked documents rather than braiding them.

### Non-Shuffleable Paragraph Order
- Every paragraph must change what the next paragraph can say.
- **Diagnostic**: If you could swap paragraphs 2 and 4 inside a section without breaking the logical flow, the section is a loose collection of mini-essays rather than a coherent argument. Reorder by logical dependency (cause -> effect, general rule -> exception, claim -> evidence -> consequence) and add a crisp forward bridge where needed.

---

## 2. Paragraph Cohesion (Williams + Gopen & Swan)

Readers struggle with technical prose less because of vocabulary and more because sentences break their structural expectations. Run four concrete diagnostics during revision:

### A. Characters as Subjects, Actions as Verbs
Put the real actor (service, engineer, query, protocol) in the grammatical subject slot and put the real action in the main verb. Eliminate **nominalizations** (verbs turned into heavy abstract nouns ending in `-tion`, `-ment`, `-ance`, `-ity`).

| Nominalized (Weak) | Concrete Actor + Verb (Strong) |
| :--- | :--- |
| There was an investigation by the team into the spike in timeouts. | The team investigated why timeouts spiked. |
| Implementation of schema validation provides prevention of corrupt writes. | Schema validation prevents corrupt writes. |
| The system performs a comparison of incoming hashes against the cache. | The system compares incoming hashes against the cache. |

### B. Old-Before-New Chaining
Start each sentence with information the reader already holds (from the previous sentence, the heading, or shared context). Deliver the new information in the second half.

- **Choppy (New -> Old)**:
  > The ingestion pipeline buffers events in Kafka before indexing. Memory spikes occur during bulk replays. Out-of-order timestamps trigger full partition scans in the consumer.
- **Cohesive (Old -> New)**:
  > The ingestion pipeline buffers events in Kafka before indexing. During bulk replays, those buffered events often arrive with out-of-order timestamps. Those out-of-order timestamps force the consumer into full partition scans, which causes the memory spikes.

### C. Stress Position (End of Sentence Carries Weight)
Readers naturally treat the words immediately before the period as the point of emphasis. Move conditions, qualifiers, and citations toward the opening clause so the main finding lands last.

- **Weak (ends on a known condition)**:
  > The worker drops duplicate jobs silently when the idempotency key expires after 24 hours.
- **Strong (opens with condition, ends on the consequence)**:
  > Once the idempotency key expires after 24 hours, the worker drops duplicate jobs silently.

### D. Topic Strings (Subject Continuity Across a Paragraph)
List the grammatical subject of each sentence in a paragraph.
- Scattered subjects (*"The cluster / Latency / Engineers / Retry policies / The database"*) make a paragraph feel disjointed even when every sentence is grammatical.
- Pick 1–2 anchor subjects for the paragraph and realign sentences around them.
- **When passive voice is the right choice**: Default to active voice, but **use passive voice deliberately** when flipping a clause keeps the same anchor subject at the front of the sentence (preserving the topic string) or moves a key new actor into the stress position.

---

## 3. Visual Hierarchy: Prose, Tables, and Lists

- **Default to narrative prose** for reasoning, tradeoffs, and explanations. Aim for focused paragraphs of **2–5 sentences**; break up walls of text (`>120` words) where the controlling idea shifts.
- **Avoid bullet-soup**: Do not turn an entire analytical report into nested bullets. Use bullet lists for **3 or more parallel discrete items** (criteria, constraints, failure modes), always introduced by a complete lead-in sentence, with parallel grammatical structure across items.
- **Use numbered lists** strictly for ordered sequences (rollout phases, reproduction steps, ranked priorities).
- **Make tables earn their space**:
  - Put the subject or option in **column 1**.
  - End with a **verdict, action, or owner** column whenever the table supports a decision.
  - Keep cell grammar parallel within each column (either all full sentences or all concise noun phrases).
  - Never repeat table numbers verbatim in the surrounding paragraph—use the prose to interpret the pattern or highlight the exception.

---

## 4. Terminology and Epistemic Hygiene

- **One name per concept**: Pick a term at first use (`"worker pool"`, not alternating between `"worker pool"`, `"execution fleet"`, and `"background runners"`). Define specialized terms on first mention.
- **No dangling `"this"` or `"it"`**: Never open a sentence with bare `"This"` or `"It"` pointing vaguely at an entire preceding clause. Attach a concrete noun: `"This retry storm..."`, `"This bottleneck..."`.
- **Quantify instead of hand-waving**: Replace `"significantly faster"` or `"many keys"` with measured values, units, time windows, and sources (`"p95 latency dropped from 410 ms to 238 ms over 7 days ending 2026-12-15"`).
- **Tag epistemic status on uncertain claims**: Distinguish what is `verified` (checked in code or measured), `inferred` (reasoned from data), and `unverified` (vendor/external benchmark or untested assumption).
