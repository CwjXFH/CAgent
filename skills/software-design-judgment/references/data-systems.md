# Data Systems Decision Rules

Use for storage, replication, sharding, transactions, messaging, stream design. "Skip if" marks where a rule does not apply.

## 1. Requirements first
- When asked to pick a datastore or architecture -> write down failures to tolerate, acceptable data loss, load numbers (reads/s, writes/s, fan-out, size, hot keys) and latency targets as percentiles. Avoid averages: tail latency dominates and compounds across fan-out calls. Skip if: the change is a local edit with no new storage or messaging.
- Default to one relational database (plus backups and a replica) until measurements say otherwise. Skip if multi-region writes or data beyond one machine are known requirements.
- Keep one system of record; caches, indexes, warehouse and views are derived and must be rebuildable.

## 2. Data model and storage
- Joins, many-to-many, ad hoc queries -> relational. Aggregates read whole -> document. Deep traversals -> graph.  The schema exists either way; only where it is enforced differs.
- Heavy scans/aggregates -> analytical store or replica, not the OLTP primary.
- B-tree: predictable reads. LSM-tree: high write throughput, but compaction and read amplification. Know which your engine uses before tuning.
- Each index must serve a real query; it taxes writes.
- Caches are derived data: define invalidation and stampede behavior.

## 3. Encoding and schema evolution
- With rolling deploys, old and new code run together -> require backward compatibility (new code reads old data) and forward compatibility (old code tolerates new data).
- Cross-service or stored data -> use a schema'd format (Protobuf, Avro, Thrift). Protobuf/Thrift identify fields by tag number: never reuse or renumber a tag. Avro resolves writer vs reader schema by field name, so new fields need defaults. Plain JSON: add optional fields only.
- Schema changes: expand -> backfill -> switch reads -> contract, each step deployable alone.

## 4. Replication
- Single-leader is the default. Plan for failover: async replication can lose acknowledged writes, and two nodes may both believe they lead.
- Async followers serve stale reads -> add read-your-writes (route the user's recent reads to the leader or pass a version token), and monotonic reads (pin a session to one replica).
- Multi-leader or leaderless only for multi-region writes or offline clients; then you own conflict handling. Last-write-wins silently drops concurrent writes and depends on clocks; prefer merge types (counters, sets, text/JSON CRDTs) or surface conflicts. Skip CRDTs if the invariant is cross-object (unique name, non-negative balance): that needs coordination.
- Quorums (R+W>N) do not reliably give linearizability once sloppy quorums, read repair or membership changes interfere.

## 5. Sharding
- Key-range sharding -> range scans work, but monotonic keys (timestamps, auto-increment) create a hot shard. Hash sharding -> even spread, range scans lost.
- Avoid `hash(key) mod N`: changing N moves almost everything. Use many more fixed shards than nodes, or consistent/dynamic splitting.
- A hot key (celebrity, tenant) survives hashing; split it (salting plus read-time merge) or cache it.
- Secondary indexes: local -> cheap writes, scatter-gather reads; global -> targeted reads, cross-shard writes that are usually async (stale).
- Cross-shard transactions and joins are the real price: shard by the key owning your invariants (tenant, account). Skip sharding until indexes, caching, replicas, archiving and bigger hardware are exhausted.

## 6. Transactions and isolation
- Know the level and its anomalies. Names mislead: PostgreSQL "repeatable read" is snapshot isolation; MySQL's differs; Oracle's "serializable" is also snapshot isolation. Read committed behaves similarly everywhere and permits lost updates and write skew.
- Read-modify-write (counters, balances, stock) -> do it atomically in the database. Snapshot isolation in PostgreSQL aborts the loser, so retry.

Before (lost update):
```sql
-- app: SELECT qty ...; compute; UPDATE items SET qty = :newqty WHERE id=1;
```
After:
```sql
UPDATE items SET qty = qty - 1 WHERE id = 1 AND qty > 0;  -- check rows affected
-- or optimistic: UPDATE ... SET qty=:n, ver=ver+1 WHERE id=1 AND ver=:seen
```
- Invariant spans several rows ("at least one doctor on call", "no overlapping bookings", "sum <= limit") -> snapshot isolation allows write skew. Use serializable isolation and retry on serialization failure (SQLSTATE 40001), or lock the rows the decision reads (`SELECT ... FOR UPDATE`), or materialize a conflict row/unique constraint. Avoid assuming `SELECT ... FOR UPDATE` protects rows that do not exist yet (phantoms).
- Serializable or snapshot levels need a generic retry wrapper. Skip serializable if contention is high and transactions long; shorten them first.
- Prefer unique, CHECK and foreign-key constraints for invariants; they hold at any isolation level.

## 7. Consistency vocabulary (do not blur these)
- Serializability: multi-object transactions behave as if run in some serial order, but that order need not match real time. Linearizability: single-object recency; once a write completes, later reads see it or newer. Strict serializability = both.
- Need linearizability only for: leader election, uniqueness claims across nodes, locks, "read your own write across clients". It costs latency and availability under partitions. Otherwise name the weaker need (causal, read-your-writes, monotonic reads).
- Do not label a system "CP" or "AP". CAP uses narrow definitions (linearizable single register, every non-failing node answers) and most real systems fit neither; reason about concrete operations and settings.
- Consensus (Raft, Paxos, Zab, Viewstamped Replication) is equivalent to total-order broadcast: all nodes apply the same operations in the same order. It underlies leader election, locks, uniqueness, and linearizable ID/sequence generation. Do not hand-roll it; use etcd, ZooKeeper or a database embedding it. A minority partition cannot write.

## 8. Distributed realities
- A timeout cannot distinguish slow, dead, and partitioned. Processes pause (GC, VM stall, page fault) for seconds; packets delay arbitrarily; wall clocks jump. Never order events or expire locks by comparing clocks across nodes for correctness. Use monotonic clocks for local durations, version numbers or logical clocks for ordering.
- Lock for efficiency (avoid duplicate work) -> a simple best-effort lock is fine. Lock for correctness -> lease from a consensus-backed service plus a fencing token the protected resource checks.

Before:
```
lock = acquire(k); data = read(); write(data+1); release(lock)   # pause after acquire breaks it
```
After:
```
(lock, token) = acquire(k)      # token strictly increases per grant
write(data+1, token)            # storage rejects token < highest seen
```
Skip fencing if a conditional write (compare-and-set) is available.

## 9. Messaging, idempotence, exactly-once
- Brokers deliver at-least-once; "exactly-once" means at-least-once delivery plus idempotent effects. Kafka's exactly-once covers read-process-write inside Kafka only; an external call or DB write inside the processor is outside it.
- Consumer with side effects -> dedupe in the same transaction as the effect.

Before:
```
msg = poll(); chargeCard(msg.orderId); commitOffset()
```
After:
```sql
BEGIN;
INSERT INTO processed(msg_id) VALUES (:id);  -- unique; conflict => skip
UPDATE payments SET ... ;  COMMIT;           -- then commit offset
```
Use a stable idempotency key, not a fresh id per attempt. Skip dedupe if the operation is naturally idempotent (set status = X).
- Dual write (DB then queue/search) -> eventually diverges when either step fails. Use the transactional outbox, or change-data-capture from the DB log.

Before:
```
db.save(order); broker.publish(OrderCreated)   # crash between => lost event
```
After:
```sql
BEGIN; INSERT INTO orders ...; INSERT INTO outbox(id,topic,payload) ...; COMMIT;
-- relay (poller or log tailing) publishes rows, marks sent; consumers dedupe by id
```
The relay can publish twice and must preserve per-aggregate order; keep consumers idempotent.
- Cross-service business transaction -> saga: local transactions plus compensations, orchestrated or choreographed. Cost: no automatic rollback and no isolation, so intermediate states are visible; add pending states, semantic locks, or re-reads. Prefer redrawing service boundaries so one service owns the invariant. Skip sagas if one database can own it. Avoid 2PC across heterogeneous systems: a coordinator failure leaves participants blocked holding locks.
- Log (Kafka-style) over queue when replay, many independent consumers or per-key ordering matter; otherwise a DB table plus worker suffices.

## 10. Stream and batch processing
- Derived views should be deterministic functions of the log, so reprocessing is safe. Event sourcing suits audit/replay needs; skip it for simple CRUD.
- Window on event time, not processing time; define watermarks and allowed lateness, and decide what happens to stragglers (drop, side output, correct earlier result).
- Enrichment lookups against a mutable external DB are non-deterministic on replay; join against a versioned/changelog table instead.

## 11. Correctness mindset
- End-to-end argument: TCP, broker acks, and DB transactions do not make the application correct. Carry a request id end to end and enforce uniqueness at the final store.
- Timeliness (staleness) can be traded; integrity (no loss or corruption) should not.
- Add audits, reconciliation jobs, and restore-tested backups. Test concurrency against a real database, not mocks.

## Sources consulted
- https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html
- https://martin.kleppmann.com/2015/05/11/please-stop-calling-databases-cp-or-ap.html
- https://martin.kleppmann.com/2014/11/25/hermitage-testing-the-i-in-acid.html
- https://dataintensive.net/ and https://www.oreilly.com/library/view/designing-data-intensive-applications/9781098119058/ (2nd edition table of contents, Feb 2026)
- https://jepsen.io/consistency/models, /models/serializable, /models/strong-serializable
- https://www.postgresql.org/docs/current/transaction-iso.html
- https://microservices.io/patterns/data/transactional-outbox.html and /saga.html
- https://www.confluent.io/blog/exactly-once-semantics-are-possible-heres-how-apache-kafka-does-it/
- https://crdt.tech/

## Needs verification against the book
- Exact chapter placement and wording in the 2nd edition (chapter numbers shifted: Sharding is ch. 7, Transactions ch. 8, Consistency and Consensus ch. 10); only the table of contents was read.
- Whether the book endorses the specific claim that total-order broadcast, consensus and linearizable ID generation are equivalent as stated here (taken from Kleppmann's blog and standard theory).
- Protobuf/Avro evolution rules and MySQL repeatable-read behavior: general knowledge, not checked. Errata not reviewed.
- Stream-processing details (watermarks, allowed lateness, join state retention) were not verified from a primary source this pass.
- Sharding specifics (fixed shard count, global-index asynchrony) and saga countermeasures were not confirmed in the book text.
