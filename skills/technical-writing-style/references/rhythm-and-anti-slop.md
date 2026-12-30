# Sentence Variety, Rhythm, and Anti-AI-Slop

Apply these rules during **Stage 3**, after document structure and technical accuracy are locked in. The goal is **clear, natural, authoritative prose**—never a gimmicky "humanized" voice built out of choppy fragments.

---

## 1. Natural Sentence Variety (Avoiding Both Monotony and Staccato)

Unedited LLM drafts usually suffer from **metronomic uniformity**: five consecutive 17–21 word sentences that all open with `"The <noun> <verb>..."`. Over-aggressive "humanizer" prompts swing to the opposite extreme—the **staccato trap**—chaining short declarative punchlines and fragments (*"Latency matters. Benchmarks prove it. Nothing else comes close."*). Both read as synthetic.

### Rhythm Rules That Work
1. **Match sentence length to thought complexity.**
   - Split a sentence that carries two independent thoughts.
   - Keep a longer sentence (22–30 words) when it carries one cohesive thought with its condition, cause, or exception attached.
   - Use a crisp short sentence (6–12 words) right after a dense explanation to land the takeaway or pivot.
2. **Break flat stretches AND staccato chains.**
   - If **3+ consecutive sentences** land in the same narrow length band (within ~4 words of each other), merge two related sentences or split one compound sentence.
   - If **3+ consecutive sentences** are short (`<=10` words), merge them so the condition, cause, or consequence stays attached to its claim.
3. **Vary sentence openings.**
   - Do not start 3 consecutive sentences with the same word, subject, or 2-word phrase.
   - Rotate naturally among:
     - **Subject-first**: `"The ingestion worker commits offsets after each batch."`
     - **Condition / time lead-in**: `"When downstream queues back up, the worker pauses polling."`
     - **Contrast / concession**: `"Although batching raises median latency by 12 ms, it cuts database CPU in half."`
     - **Action / purpose lead-in**: `"To prevent duplicate charges during failovers, each write carries an idempotency key."`
4. **Vary paragraph length too.** A focused two-sentence transition or verdict paragraph next to a four-sentence analytical paragraph gives the page visual breathing room.

---

## 2. Structural AI Crutches to Eliminate

Vocabulary blacklists alone miss the structural habits that make technical reports read as machine-generated. Cut these constructions on sight:

| Structural Crutch | Example to Cut | Direct Technical Rewrite |
| :--- | :--- | :--- |
| **Binary contrast pivot** (`Not X, it's Y` / `Not just X, but Y`) | `"The bottleneck isn't CPU—it's lock contention."` | `"Lock contention drives the bottleneck, not CPU saturation."` or `"Lock contention causes 78% of the wait time."` |
| **Negative listing** (`Not A. Not B. C.`) | `"This isn't a quick patch. It isn't a workaround. It's a full architectural shift."` | `"This migration replaces the synchronous RPC layer with an event log."` |
| **Dramatic fragments** | `"Zero data loss. That's the guarantee."` | `"The replication protocol guarantees zero data loss across single-zone failures."` |
| **Trailing `-ing` commentary** | `"...reducing p99 latency by 40%, thereby highlighting the critical role of caching."` | `"...reducing p99 latency by 40%."` (cut the editorializing participle) |
| **Forced rule of three** | `"The architecture delivers speed, scalability, and resilience."` | Name the exact measured properties—whether there are two or four. |
| **Rhetorical setups** | `"Here's why that matters:"` / `"Think about it:"` | State the consequence directly. |
| **Restating bold lead-ins** | `"**Throughput:** Throughput increased by 20%..."` | `"**20% higher throughput.** Batching cut per-row overhead..."` (or drop bold entirely). |
| **Generic closing summary** | `"In conclusion, adopting these best practices positions the team for future success."` | End on the concrete next decision, owner, or open risk. |

---

## 3. Lexical Precision and Filler Cuts

- **Use plain verbs**: Prefer `"is"` and `"has"` over `"serves as"`, `"acts as"`, `"stands as"`, `"boasts"`, or `"features"`. Prefer `"use"` over `"utilize"`, `"show"` over `"demonstrate"`, `"start"` over `"commence"`.
- **Cut abstract metaphor nouns** when a concrete technical noun exists: replace `"substrate"`, `"flywheel"`, `"north star"`, `"paradigm"`, `"landscape"`, `"tapestry"`, `"nexus"`, or `"scaffolding"` with the actual system, protocol, or workflow.
- **Cut throat-clearing and stock filler**: Delete `"it is worth noting that"`, `"it is important to remember that"`, `"at the end of the day"`, `"in today's rapidly evolving..."`, `"delve into"`, `"underscore"`, `"pivotal"`. Replace `"in order to"` -> `"to"`, `"due to the fact that"` -> `"because"`, `"with regard to"` -> `"about"`.
- **Cap hedges at one per claim**: Never stack hedges (`"may potentially suggest that it might possibly..."`). Use one calibrated word (`"likely"`, `"may"`) or an explicit epistemic tag (`inferred`, `unverified`).
- **Use punctuation deliberately**: Prefer periods and commas over chains of em dashes or stacked parentheses. One well-placed em dash or colon is fine; an em dash in every second sentence is a tell.

---

## 4. What Style Edits Must Always Protect

These rules override every stylistic guideline above:

- **Direct quotations**: Copy verbatim; never rewrite prose inside quotation marks.
- **Exact technical identifiers**: Preserve symbol names, CLI flags, SQL/JSON keys, error strings, file paths, and version numbers.
- **Quantitative & causal precision**: Never turn a correlation into a cause, an estimate into a guarantee, a plan into a shipped result, or `"most"` into `"all"`.
- **Authentic uncertainty**: Keep genuine caveats and sample-size limits intact (move them to the opening clause or Limitations section rather than deleting them).

---

## 5. Audience and Depth Calibration

Default to crisp, direct engineering prose (Stripe / Google / Amazon 6-pager narrative style). Adjust technical depth—without forcing rigid templates—based on who will read the document:

- **Peer engineers (design docs, RFCs, deep benchmark write-ups)**: Keep exact file paths, symbol names, protocols, SLOs, failure modes, and reproduction details. Lead with technical tradeoffs and operational risks rather than high-level framing.
- **Cross-functional or executive readers (summaries, proposals, whitepapers)**: Lead with operational or business consequences (cost, reliability, schedule, risk). Translate low-level mechanisms into plain English, define unavoidable acronyms on first use, and link out to underlying RFCs or raw benchmark sheets instead of embedding low-level schemas in the narrative body.
- **Mixed audiences**: Keep the opening and `H2` claim headings accessible to every stakeholder, then layer deeper implementation mechanics into subsections or appendices so non-specialists can stop cleanly at any level.

---

## 6. Before / After Examples by Audience

### Peer Engineering Register (RFC / Design Doc)
- **Before (flat cadence + nominalizations + AI crutch)**:
  > The current architecture faces significant challenges in handling peak traffic loads. It isn't just a scaling issue; it's a fundamental reliability risk. The service performs synchronous writes to the analytics database during checkout requests. This creates a situation where database slowdowns directly cause checkout timeouts. Additionally, the lack of isolation prevents independent deployments, underscoring the need for decoupling.
- **After (claim-first + cohesive topic string + varied rhythm)**:
  > Synchronous analytics writes inside the checkout path are our primary cause of peak-hour timeouts. Whenever the analytics database slows down, checkout requests stall waiting for a non-critical write to return. Decoupling analytics behind an asynchronous queue removes that failure path immediately. Because the queue buffers spikes independently, the checkout and analytics teams can also deploy on separate schedules without coordinating schema changes.

### Cross-Functional / Executive Register
- **Before (buried point + buzzwords + forced triad)**:
  > In today's rapidly evolving infrastructure landscape, organizations must prioritize operational efficiency, cost optimization, and developer velocity. Over the past quarter, our platform team conducted an extensive evaluation of our message-brokering stack. The findings demonstrate that maintaining three separate queueing technologies serves as a major source of operational overhead and unnecessary cloud expenditure.
- **After (direct verdict + quantified stakes + plain verbs)**:
  > Consolidating our three message brokers onto a single managed Kafka cluster cuts annual infrastructure spend by $180K and eliminates roughly 14 engineering hours of on-call maintenance per week. Today, separate RabbitMQ, SQS, and self-hosted Kafka clusters require three monitoring stacks, three client SDKs, and duplicate disaster-recovery runbooks. Moving all four remaining services onto managed Kafka takes six weeks with zero customer downtime and pays back the migration effort within four months.
