# Domain Modeling (DDD)

Decision rules for when and how to apply Domain-Driven Design. Each rule ends with a "Don't apply when" note.

## 1. Decide how much DDD to use
- **Strategic design (ubiquitous language, bounded contexts, context map, core vs. supporting vs. generic subdomains) is cheap and almost always worth doing** for any multi-person or multi-module system. Don't apply when: it is a single-purpose script or tiny tool with one vocabulary.
- **Tactical patterns (aggregates, value objects, domain events, repositories) are for the core domain, where business rules are dense and change often.** Spend modeling effort there; buy or simplify generic subdomains (auth, billing, email). Don't apply when: the area is CRUD, data entry, reporting, or integration glue. Use plain records plus simple services (Fowler's Transaction Script).
- **DDD is overkill when** rules are few, the domain is well understood and static, there are no domain experts to talk to, or the team cannot keep a shared model. Microsoft's guidance says the same: use the full patterns only for services with significant business rules, and keep CRUD services simple. The patterns are a means; aligning code with business language is the goal.

## 2. Strategic design rules
- **One model per bounded context.** If "Customer" or "Product" means different things to sales, shipping and support, give each context its own model and map between them. Don't build one universal model. Boundaries follow language and team ownership, not tables. Don't apply when: one team and one vocabulary exist; splitting would just add network hops.
- **Pick a context-map relationship deliberately** (Evans' catalogue):
  - *Partnership*: two teams succeed or fail together and coordinate releases.
  - *Shared kernel*: a small model subset both teams co-own; every change needs both teams' agreement.
  - *Customer/supplier*: the downstream team can negotiate the upstream's priorities.
  - *Conformist*: downstream adopts the upstream model as is because it has no leverage.
  - *Anticorruption layer (ACL)*: downstream translates the upstream model so it never leaks in.
  - *Open host service + published language*: upstream offers a stable, documented protocol to many consumers.
  - *Separate ways*: no integration, because the link costs more than it returns.
  Rule: **use conformist when the upstream model is acceptable, ACL when it would distort your core.** Don't apply ACL when: the foreign model is clean and stable, or the integration is trivial. A thin mapper is enough.

## 3. Aggregates: Vernon's four rules of thumb
An aggregate is a cluster of objects changed together, with a root as the only entry point, forming a transactional consistency boundary.
1. **Model true invariants.** Group objects only when a business rule needs them consistent at every commit (for example, an order's total must match its lines). Don't group because objects are related, or because a screen shows them together.
2. **Keep aggregates small.** Often a root plus a few value objects. Start with one entity and add more only for a real invariant. Large clusters cause concurrent-edit conflicts, slow loads and poor scalability.
3. **Reference other aggregates by identity.** Hold an ID, not an object reference. This keeps aggregates small, makes boundaries obvious and eases partitioning. When behavior needs another aggregate's data, an application service loads it and passes values in. Don't let the aggregate call a repository.
4. **Outside the boundary, use eventual consistency.** One transaction changes one aggregate instance. Other aggregates react asynchronously. Tie-breaker from Evans, relayed by Vernon: if making the data consistent is the acting user's own job, keep it transactional. If it is another user's or the system's job, eventual is fine.

Vernon accepts breaking these for a stated reason (UI convenience, no messaging infrastructure, single-user data); record it as an exception. Don't apply when: the "aggregate" is only a persistence unit with no invariants (then use plain tables), or a hard business rule demands atomicity across two objects, in which case merge them or accept a documented two-aggregate transaction.

**Example A: primitive to value object**
```
Before: void charge(long cents, String currency); // cents < 0? EUR+USD mix?
After:  void charge(Money amount);  // Money rejects negatives, add() rejects currency mismatch
```
Don't apply when: the value is an opaque pass-through never inspected or combined (a pagination cursor).

**Example B: big aggregate to small aggregates**
```
Before: Order { customer: Customer, lines: [Line{product: Product}], ... } // loads the world
After:  Order { customerId, lines: [Line{productId, qty, unitPrice}] }
```
`unitPrice` is copied in at order time, since a price snapshot is a different concept from the live catalog price.

## 4. Entities, value objects, services
- **Entity**: identity persists through change. Choose the ID early and make it immutable. **Value object**: immutable, compared by attributes, validated on creation. Default to value objects and promote to entity only when identity and lifecycle matter. Don't apply when: an ORM or serialization constraint forces a mutable shape. Keep the domain API immutable anyway.
- **Domain service**: stateless logic that spans objects, such as transferring between two accounts. Don't apply when: the rule fits one object. Moving it to a service is how anemia starts.

**Example C: anemic to rich**
```
Before: invoiceService.approve(inv) { if (inv.status==DRAFT && inv.lines.size()>0) inv.status=APPROVED; }
After:  inv.approve()   // the Invoice enforces "draft with lines" itself
```
Fowler's critique: logic in services over bare getters and setters is procedural code that pays the object-model cost for nothing. The service layer still exists but stays thin. Don't apply when: the logic is a simple transaction script over simple data. An anemic design is fine there, if you choose it knowingly.

## 5. Domain events and eventual consistency
- **A domain event is an immutable, past-tense fact** (`OrderPlaced`) published by an aggregate after its state change. Subscribers update other aggregates in their own transactions.
- **Publish reliably.** Store the event in the same transaction as the state change (outbox, or an event store), then dispatch. Make handlers **idempotent** and retry on failure, because delivery is at least once. Carry the aggregate ID, a unique event ID and a timestamp.

**Example D: event between aggregates**
```
Before: placeOrder() { order.place(); inventory.reserve(items); } // two aggregates, one transaction
After:  order.place() records OrderPlaced -> commit
        handler: Inventory.reserve(orderId, items)  (idempotent, own transaction)
        failure -> InsufficientStock event -> Order.cancel()
```
Don't apply when: both changes truly must be atomic and live in the same context and database. Then redraw the boundary rather than add messaging.

## 6. Anticorruption layer
Put an ACL at the seam to a legacy or foreign system: an adapter, a translator and your own interface, so only the adapter knows the foreign shapes.

**Example E: ACL translating a legacy model**
```
Before: if (legacy.getCustStat().equals("A") && legacy.getFlg2() == 1) ...
After:  class LegacyCustomerTranslator { Customer toDomain(LegacyRec r) {...} }
        domain code sees Customer.isActive()
```
Don't apply when: the legacy model is already close to yours and short-lived. Translate only the fields you need.

## 7. Repositories, application services, layers
- **Repository**: a collection-like facade for loading and saving **whole aggregates**, one per root, with its interface in the domain and its implementation in infrastructure. A DAO is table-oriented: one per table, CRUD, returning rows or DTOs. A repository speaks in domain terms (`findOverdue(asOf)`), hides the ORM, and never returns half-loaded aggregates. Don't apply when: the area is plain CRUD or a read-side query, where a DAO or query object is honest and simpler.
- **Application service**: thin use-case orchestration: authorize, open the transaction, load via repository, call domain behavior, save, publish events. It holds no business rules and no business state. It is also where the transaction boundary lives (one aggregate per transaction). Don't apply when: a trivial query needs no orchestration.

## 8. Relation to hexagonal, CQRS and event sourcing
- **Hexagonal (ports and adapters)** is the usual way to implement the layering above: the domain and application core define ports, and adapters (web, DB, messaging, ACLs) plug in. It pairs naturally with DDD but is not required by it.
- **CQRS** separates the write model (aggregates enforcing invariants) from read models shaped for queries. A cheap, valuable form: queries bypass aggregates and read projections directly. Full CQRS with separate stores adds eventual-consistency complexity. Don't apply when: reads and writes have the same shape and load.
- **Event sourcing** stores an aggregate's state as its event history. It is independent of DDD and CQRS. Use it only for a strong audit, temporal-query or replay need. Don't apply when: you only want integration events. Plain state storage plus an outbox covers that.

## 9. Model-building practice
- Discover the model with experts: event storming (sticky-note timeline of domain events, then commands, aggregates and contexts) and concrete scenarios. Awkward code usually signals a missing concept, so explore before patching.

## 10. Smells
Same term with two meanings in one model; aggregates spanning many tables; routine multi-aggregate transactions; business rules in controllers; an `XxxService` per entity; primitives for money, IDs and dates; one shared database between contexts; events named as commands.

## Sources consulted
- https://www.dddcommunity.org/library/vernon_2011/ (Effective Aggregate Design, Parts I-III PDFs read)
- https://www.domainlanguage.com/ddd/reference/ (Evans, DDD Reference landing page; the PDF itself was not read)
- https://martinfowler.com/bliki/AnemicDomainModel.html
- https://martinfowler.com/bliki/BoundedContext.html
- https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/ddd-oriented-microservice

## Needs verification against the book
- Evans' and Vernon's exact context-map pattern lists and definitions (the list above is from memory, not fetched). Check Vernon's Ch. 3 for Partnership and Big Ball of Mud.
- Vernon's repository chapter: collection-oriented vs. persistence-oriented styles, and the DAO contrast.
- Vernon's domain event guidance: event store, outbox-like publishing and the idempotent receiver.
- Event storming details (Brandolini) and Vernon's DDD Distilled advice on core domain: not fetched.
- Hexagonal, CQRS and event sourcing relationships: from the book's architecture chapter and general knowledge only.
