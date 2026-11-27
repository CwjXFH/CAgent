# Architecture & Boundaries

Goal: keep the cost of change low by keeping business policy independent of volatile details (UI, database, framework, transport) and making the system's purpose visible in its structure.

## 1. The Dependency Rule and its relatives
Clean, Hexagonal (ports and adapters), and Onion architectures share one idea: **source-code dependencies point toward the business rules; infrastructure is plugged in from outside.** The ring count is schematic; the rule is the invariant.

**Rule 1: Core code never names an outer thing.** No ORM entities, HTTP request types, SDK clients, or framework annotations in domain or use-case code. Data crossing a boundary is a plain structure shaped for the inner side, never a DB row or framework object.
*Don't apply when:* the "core" is a thin script or pure CRUD where there is no policy to protect; or the framework type is a stable language-level one (dates, collections).

**Rule 2: Invert only at crossings where control flow and dependency direction disagree.** The use case calls out (to a presenter, repository, gateway); so it owns an interface, and the outer piece implements it. Hexagonal vocabulary: *driving* (primary) adapters call in (HTTP, CLI, tests); *driven* (secondary) adapters are called out (DB, email, queues). One port per purposeful conversation; 2 to 4 ports is typical, and the exact count is not critical.
*Don't apply when:* the dependency is stable, fast, deterministic and will never vary (pure libraries, standard library, your own value types).

Before/after 1:
```
BEFORE  domain/order.py:  from sqlalchemy.orm import Session
        class Order: def save(self, s: Session): s.add(self)
AFTER   domain/ports.py:  class OrderRepository(Protocol): def add(self, o: Order): ...
        usecases/place_order.py depends on OrderRepository only
        adapters/sql_orders.py: class SqlOrderRepository(OrderRepository)  # maps Order <-> row
        main.py: wires SqlOrderRepository into the use case
```

## 2. Boundary crossing: mapping cost and partial boundaries
A full boundary means an interface, separate data structures on each side, and mappers. That is real cost, so buy it selectively.

**Rule 3: Draw a full boundary only where there is volatility, an independent change axis (different actor or release cadence), or a core worth protecting.** Cheaper options: package plus lint rule; facade with one-way dependency; interface with one implementation in the same deployable (a *partial boundary*); separate deployables. Pick the cheapest that keeps the option open.
*Don't apply when:* you already know the boundary will be crossed by hot paths or bulk data where mapping dominates cost; use a thinner seam and measure.

**Rule 4: Enforce direction mechanically.** Conventions erode; Cockburn notes layers lack any mechanism to detect leaked logic. Use import-linter, ArchUnit, dependency-cruiser, module visibility, or separate build modules so a violation fails CI.
*Don't apply when:* the codebase is small enough that review catches violations.

## 3. Humble object
Split behavior that is hard to test (view, framework callback, thread, controller glue, DB driver) into a thin shell that only moves data, plus a plain object holding the decisions. The shell is so simple it needs few or no tests.

**Rule 5: When logic sits inside something that needs a framework, thread, or screen to run, extract it.** Presenters/view models, handlers that delegate to a use case, and message consumers that parse then call a function are all instances.
*Don't apply when:* the logic is one line, or the shell is already trivially testable; extraction would only add indirection.

Before/after 2:
```
BEFORE  def on_submit(request):        # framework handler
            if request.form["qty"] <= 0 or stock(request.form["sku"]) < qty: flash("bad")
            db.insert(...); return render("ok.html", total=qty*price*1.2)
AFTER   def on_submit(request):        # humble: parse, delegate, render
            result = place_order(PlaceOrder(sku, qty))   # plain function, tested directly
            return render(result.template, result.view_model)
```

## 4. Component principles (for packages, modules, libraries)
Cohesion (what goes together):
- **REP**: the unit of reuse is the unit of release. Group things so consumers can adopt versions as one coherent, documented thing.
- **CCP**: gather classes that change for the same reason and at the same time (SRP at package scale). Closure is partial: aim for most changes touching one package.
- **CRP**: do not force consumers to depend on things they do not use; split classes that are rarely used together.
They pull against each other: favor CCP early, shift toward REP/CRP as consumers multiply.

Coupling (how they relate):
- **ADP**: the dependency graph between components must be acyclic. Cycles break independent build/test/release and make everything one blob.
- **SDP**: depend in the direction of stability. A component many others depend on is hard to change, so it should not depend on volatile ones.
- **SAP**: a component should be as abstract as it is stable. Stable and concrete is rigid; abstract and unstable is useless.

Metrics (per component): Ca (incoming dependents), Ce (outgoing dependencies), **Instability I = Ce / (Ca + Ce)** (0 stable, 1 unstable), **Abstractness A = abstract types / total types**, **Distance D = |A + I - 1|**. Components should sit near the "main sequence" (A + I = 1). Flag D near 1: either "zone of pain" (stable, concrete; e.g. a shared concrete utility module everyone imports) or "zone of uselessness" (abstract, unused).

**Rule 6: Treat metrics as smoke detectors, not targets.** Use them to find suspects (high Ca and concrete; a cycle), then decide with judgment. Generated and pure-data modules legitimately sit in the pain zone.
*Don't apply when:* the codebase is small enough to see the graph; just read it.

Before/after 3:
```
BEFORE  billing -> customers (reads Customer.tier)   customers -> billing (calls invoice_total)
AFTER   billing defines interface CustomerTier { tier(id) }; customers implements it
        (customers -> billing only).  Or extract a small "pricing" package both use.
```
Use DIP when one side owns the abstraction; extract when the shared piece is a real concept.

## 5. Screaming architecture: package by feature
**Rule 7: Top-level structure should name the business capabilities, with technical layers inside each.** A newcomer opening the repo should read "orders, billing, shipping", not "controllers, models, views".
*Don't apply when:* a tiny service with a single capability, or a framework that mandates layout; in the latter, keep the mandated folders thin and place feature code in your own package. Fowler likewise advises domain-oriented top-level modules, internally layered, once layers grow large.

Before/after 4:
```
BEFORE  controllers/ models/ services/ repositories/       (every feature touches all four)
AFTER   orders/{api.py, usecases.py, domain.py, store.py}
        billing/{...}   shipping/{...}   shared/ (tiny, stable)
        public surface of each feature = one module; others import only that
```

## 6. Frameworks, services, and the monolith question
**Rule 8: Keep frameworks at arm's length.** Use them fully at the edges, not in policy code; they promise you no compatibility.
*Don't apply when:* the framework is the product (a Rails or Django CRUD admin where the framework model is the domain). Accepting the coupling deliberately is a valid trade.

**Rule 9: Services are a deployment decision, not an architecture.** Boundaries inside a modular monolith (own data, one public API per module, no cross-module table access, cycle-free) give most benefits cheaply. Extract a service for team independence, scale asymmetry, or fault isolation. Fowler's monolith-first view: services chosen before boundaries are known cement wrong ones, yet a tangled monolith cannot be split either.
*Don't apply when:* constraints already force separate deployables.

## 7. When clean architecture is overkill
Common criticisms: mapping boilerplate, one-implementation interfaces, pass-through layers, ritual use-case classes, and database swaps that rarely happen (Fowler says he rarely hears of one). The durable benefits are testable policy, survivable framework upgrades, and readable intent.

**Rule 10: Scale ceremony to expected policy complexity and lifetime.** Palermo explicitly says his onion style is not for small sites.
- Mostly CRUD, few rules, short life: handler -> service/function -> store; no separate domain model; no port unless a test needs a fake.
- Real rules, long life, several delivery mechanisms or volatile integrations: full ports and adapters.
- Begin thin; extract a port when the second adapter or first painful test appears.
*Don't apply when:* you already know the system will have many I/O technologies or heavy rules; start with the boundary.

Before/after 5:
```
BEFORE  UserController -> UserService -> UserServiceImpl -> UserRepository -> UserRepositoryImpl -> UserDao -> UserEntity/UserDto/UserModel (3 mappers)
AFTER   user_routes.py (validate, call) -> users.py (rules, if any) -> users_store.py (SQL)
        one record type; mapper only where the wire format truly differs
```
Each layer must add meaning: a rule, a translation, or a seam you use.

## 8. Mapping to common frameworks
- **Spring/.NET**: controllers and repository implementations are adapters; keep domain types free of JPA/EF annotations when rules are rich (separate persistence model plus mapper), or accept annotated entities knowingly. Separate projects/modules make the rule compile-time.
- **Django/Rails**: the ORM model is the domain by design. Keep views thin, put logic in service objects or model methods that never touch `request`; add ports only around external systems.
- **React/mobile**: components are humble; view-model modules decide; API clients sit behind an interface the feature owns.

## Decision procedure
1. List use cases and volatile details. 2. Keep rules free of outward imports, checked mechanically. 3. Add ports only for volatility, test pain, or cycles. 4. Check the component graph. 5. Name modules by capability. 6. Revisit ceremony as the system changes.

## Sources consulted
- https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html
- https://blog.cleancoder.com/uncle-bob/2011/09/30/Screaming-Architecture.html
- https://blog.cleancoder.com/uncle-bob/2014/05/11/FrameworkBound.html
- https://alistair.cockburn.us/hexagonal-architecture/
- https://jeffreypalermo.com/2008/07/the-onion-architecture-part-1/
- https://martinfowler.com/bliki/PresentationDomainDataLayering.html
- https://martinfowler.com/bliki/MonolithFirst.html
- http://xunitpatterns.com/Humble%20Object.html
- Not read (fetch timed out): Wikipedia package principles/metrics pages; Simon Brown, known only via Fowler's reference.

## Needs verification against the book
- Exact REP/CCP/CRP/ADP/SDP/SAP wording, the I/A/D formulas, and zone names (written from memory; Wikipedia fetch failed).
- Partial-boundary variants and the book's cost ranking.
- Humble object as presented there (presenters, gateways, listeners) and "Main is the dirtiest component".
- The book's stance on services, test boundaries, and package-by-feature versus package-by-component.
- Framework mappings in section 8 are my synthesis, not Martin's.
