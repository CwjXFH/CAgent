# Design Self-Review Checklist

Run after finishing a non-trivial change, or when reviewing a diff. Answer briefly; fix or flag any "no". Skip items that clearly don't apply.

## 1. Scope & fit
- [ ] Does the change follow existing conventions/architecture of this codebase?
- [ ] Is the diff limited to what the task needs (no drive-by restructuring)?
- [ ] Did I avoid adding abstractions/config/flags with no present use case?

## 2. Modules & interfaces
- [ ] Are new modules **deep** (simple interface, meaningful hidden logic)? Any one-line wrappers or pass-through methods?
- [ ] Does each interface hide a decision (format, algorithm, protocol) rather than leak it?
- [ ] Is the common case easy for callers (few params, sensible defaults, no glue code)?
- [ ] Could any error case be defined out of existence or handled in one place?
- [ ] Are names precise and consistent with domain language? Are non-obvious intents/invariants commented (the *why*)?

## 3. Dependencies & boundaries
- [ ] Do dependencies point toward stable, high-level policy? No domain -> framework/DB imports?
- [ ] No new dependency cycles? Is each new boundary justified by volatility, a real second implementation, or a test seam?
- [ ] Are cross-module/service contracts explicit (types, schemas), not shared internals or shared tables?

## 4. Domain
- [ ] Do code names match what the business says?
- [ ] Are true invariants enforced in one place (aggregate/constructor/validation), not repeated in callers?
- [ ] One aggregate/transaction scope per operation, with others referenced by ID?

## 5. Data & distributed behavior (if touched)
- [ ] State the consistency/isolation the caller gets. Any check-then-act without a lock/atomic op/constraint?
- [ ] Every remote call: timeout, bounded retry w/ backoff+jitter, idempotency key?
- [ ] Any dual write (DB + queue/cache/search)? Use outbox/CDC or make one the source of truth.
- [ ] Schema/message changes backward AND forward compatible; migration done in expand/contract steps?
- [ ] Derived data (caches, indexes, views): how is it invalidated and rebuilt?
- [ ] What happens at 10x load, on partial failure, on restart mid-operation?

## 6. Complexity & simplicity
- [ ] Could a teammate unfamiliar with this change predict what the code does from names and the interface?
- [ ] Any special cases that could be generalized away, or general code polluted by special cases?
- [ ] Is each design pattern used solving a problem that exists now? Would a function/plain code do?
- [ ] Is anything duplicated that carries the *same knowledge* and must change together?

## 7. Tests & safety
- [ ] Tests exercise behavior through stable interfaces and cover failure paths, not private internals only?
- [ ] Is the change reversible/observable (logs, metrics, feature flag only if truly needed)?

## Report format (when asked to summarize design)
1. Decision made. 2. Alternatives rejected & why. 3. Key trade-off/risk. 4. Trigger that would make us revisit.
