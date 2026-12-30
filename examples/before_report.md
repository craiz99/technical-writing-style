# Checkout Analytics Pipeline Evaluation

## Overview

In today's rapidly evolving e-commerce landscape, engineering organizations must balance transaction reliability, observability, and operational efficiency. Over the past two months, the platform team conducted an investigation into recurring checkout latency spikes that occurred during promotional traffic surges. It is worth noting that checkout serves as a pivotal component of our revenue pipeline. The purpose of this document is to delve into our findings and discuss potential architectural improvements.

## Background

The checkout service handles payment authorization and order creation for all storefront regions. The service writes order telemetry directly into the shared ClickHouse analytics cluster synchronously during checkout. The service waits for a 200 OK acknowledgement from the analytics cluster before returning responses to clients. The service retries failed analytics writes twice with a 250 ms backoff inside the request thread. This creates significant coupling between customer transactions and reporting infrastructure.

## Analysis

This isn't just a latency problem—it's a fundamental availability risk for our core storefront. During the November 14–28 traffic window, ClickHouse merge compactions caused write latency to exceed 1.8 seconds on 11 separate occasions. This caused checkout p99 latency to jump from 310 ms to 1,420 ms across 4.2 million checkout requests. Furthermore, 0.38% of checkout requests timed out at the 2-second API gateway threshold during those windows. Additionally, the synchronous write path prevents the analytics team from performing schema changes without coordinating checkout deployments.

It is important to note that we evaluated three options in order to address these issues. We could keep the current architecture and scale ClickHouse hardware vertically by adding three larger nodes at $54K per year. We could also introduce a transactional outbox table in the checkout Postgres database paired with a Debezium relay to Kafka. Alternatively, we could fire asynchronous HTTP calls from an in-memory Go goroutine pool without durable persistence.

## Performance

Our staging load tests utilized a replay of 1,200 checkout requests per second over 60 minutes on identical c7g.2xlarge nodes. The transactional outbox approach reduced checkout p99 latency from 1,420 ms under simulated ClickHouse stalls to 295 ms. The outbox relay added 6 ms to Postgres commit p95 and used 4% additional primary CPU. Meanwhile, the in-memory goroutine pool achieved 288 ms checkout p99 latency during normal traffic. However, it dropped 1.9% of analytics events whenever checkout pods restarted during rolling deploys. Moreover, vertical ClickHouse scaling reduced stall duration but still failed to isolate checkout during network partitions or bad reporting queries.

## Conclusion

In conclusion, adopting the transactional outbox pattern with Kafka relay serves as the best path forward for reliability, durability, and team autonomy. It may potentially require two engineering weeks to implement and verify in production. We recommend approving this migration so the checkout and analytics teams can operate independently going forward.
