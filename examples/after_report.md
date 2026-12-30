# Decouple Checkout Analytics Writes Using a Postgres Transactional Outbox

Replace synchronous ClickHouse writes in the checkout request path with a Postgres transactional outbox relayed to Kafka. Removing analytics I/O from checkout eliminates our primary source of peak-hour timeouts, preserves 100% event durability across pod restarts, and lets the checkout and analytics teams deploy independently.

Three findings drive this recommendation:

- **Synchronous analytics writes cause peak checkout outages.** During November 14–28, ClickHouse merge compactions stalled checkout p99 from 310 ms to 1,420 ms and timed out 0.38% of requests across 4.2 million checkouts.
- **A Postgres outbox isolates checkout with minimal overhead.** Under a 60-minute staging replay at 1,200 rps, the outbox held checkout p99 at 295 ms during simulated ClickHouse stalls while adding 6 ms to Postgres commit p95.
- **Cheaper or simpler shortcuts leave core failure modes open.** Vertical ClickHouse scaling ($54K/year) still exposes checkout to reporting queries and network partitions, whereas an in-memory goroutine pool drops 1.9% of events during rolling deploys.

### Decisions Needed

| Decision | Options | Recommendation | Owner |
| :--- | :--- | :--- | :--- |
| Approve migration scope (2 engineering weeks) | Approve outbox / Scale ClickHouse / Do nothing | Approve Postgres outbox + Kafka relay | Checkout & Platform Leads |
| Analytics delivery SLA during ClickHouse stalls | Best-effort (drop events) vs. durable <=5 min lag | Durable <=5 min lag via Kafka buffer | Analytics Lead |

## Synchronous ClickHouse writes caused 0.38% checkout timeouts during November peaks

Right after payment authorization, every checkout request blocks on a synchronous HTTP insert to ClickHouse and retries twice with a 250 ms backoff whenever writes stall. Because the API gateway enforces a 2-second timeout, a brief analytics hiccup kills the purchase.

Production telemetry from November 14–28 (4.2 million checkout requests) confirms this failure mode (`verified`, checkout gateway and ClickHouse metrics). Across 11 separate merge-compaction windows, ClickHouse write latency crossed 1.8 seconds, pushing checkout p99 from 310 ms to 1,420 ms and timing out 0.38% of transactions. That coupling also blocks independent deploys: any breaking change to ClickHouse ingestion schemas requires a coordinated release of checkout.

**Non-goal:** This change does not replace ClickHouse as our analytics warehouse or redesign downstream reporting schemas.

## Writing events to a Postgres outbox isolates checkout and preserves durability

Under the proposed design, checkout inserts the order row and a JSON analytics event inside one Postgres transaction, then responds to the customer immediately. No ClickHouse call runs on the request path. Behind the scenes, a Debezium connector tails the Postgres write-ahead log (WAL) and publishes each outbox row to Kafka, letting the analytics consumer ingest batches at ClickHouse's own pace.

Staging load tests (60-minute replay at 1,200 checkout rps on identical `c7g.2xlarge` nodes, `verified`) confirm clean isolation under stress. Even when we injected ClickHouse stalls past 2 seconds, checkout p99 held at 295 ms—below the 310 ms production baseline. Database overhead stayed modest: Postgres commit p95 rose by 6 ms, and primary CPU climbed 4%.

Because Kafka buffers events durably, ClickHouse compactions or maintenance windows cause temporary analytics lag rather than checkout errors. Both teams also gain release independence, since checkout emits a versioned event envelope while analytics owns downstream schemas and consumer retries.

## Alternatives fail on either isolation or event durability

We compared the transactional outbox against keeping the current path, scaling ClickHouse vertically, and offloading writes to an in-memory Go goroutine pool.

| Option | Checkout p99 (ClickHouse stall) | Event Loss on Pod Restart | Added Infra Cost | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Transactional outbox + Kafka relay** | 295 ms | 0% (WAL-backed) | Existing Kafka cluster | **Recommended** — isolates checkout and guarantees delivery |
| **In-memory Go goroutine pool** | 288 ms (normal traffic) | 1.9% during rolling deploys | $0 | **Rejected** — violates analytics billing accuracy |
| **Scale ClickHouse vertically (+3 nodes)** | Reduced duration, still coupled | 0% | $54K / year | **Rejected** — fails during network partitions or heavy queries |
| **Do nothing (keep synchronous writes)** | 1,420 ms (0.38% timeouts) | 0% | $0 | **Rejected** — leaves revenue path exposed to compactions |

## Phased rollout takes two weeks with an immediate feature-flag rollback

Engineering implementation and staging verification take an estimated two weeks (`inferred` from prior Debezium table onboardings). We will roll the change out in three reversible steps:

1. **Dual-write behind a flag (Days 1–5):** Deploy the outbox insert and Kafka consumer writing to a shadow ClickHouse table. *Done when:* row counts match production within 0.01% over 24 hours and Postgres primary CPU headroom stays above 35%.
2. **Cut over checkout traffic (Days 6–8):** Flip the feature flag to disable synchronous ClickHouse writes at 10%, 50%, and 100% traffic increments. *Done when:* checkout p99 stays under 350 ms across a full peak window with zero analytics gaps.
3. **Remove legacy client code (Days 9–10):** Delete the synchronous ClickHouse client and retry loop from the checkout service after 48 clean hours at 100%.

If Debezium lag exceeds 15 minutes or Postgres WAL disk usage crosses 70%, toggling the feature flag restores synchronous writes within 30 seconds without redeploying. Outbox rows written during the cutover remain queryable in Postgres for backfilling any gap.
