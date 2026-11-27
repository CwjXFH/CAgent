# Principles and Patterns as Decision Rules

Default stance: principles and patterns are diagnostic tools for existing pain, not a checklist to satisfy up front. Before adding any abstraction, name the concrete change, bug, or test difficulty it removes today. If you cannot, write plain code.

## Principles: operational tests

**YAGNI.** Do not build capability for a requirement nobody has asked for yet. Fowler's costs: build, delay of other work, carry (every later feature pays for the extra complexity), and repair if you guessed wrong. Test: *can you point to a current caller, test, or ticket that uses this parameter, hook, config option, or interface?* If not, delete it. Do not apply when: the item is free and adds no complexity, or when the effort goes into refactoring and tests. Those keep code easy to change and are not "presumptive features".

**KISS / Beck's four rules (priority order):** passes tests; reveals intention; no duplication; fewest elements. Test: *could a reader who knows the language, but not this codebase, follow the change without opening a second file?* If an element serves none of the first three rules, remove it.

**DRY.** The principle is about one authoritative place for each piece of *knowledge* (a rule, a constant, a schema), not about similar-looking text. Test: *if the business rule changes, must both places change together, for the same reason?* Yes: consolidate. Merely similar shape, or different reasons to change: leave them alone.

**Rule of Three.** Tolerate two copies. Extract on the third, when you can see what actually varies. Test: *can you name the abstraction in domain words, and do all callers need identical behavior?* Don't apply when: copies hold security, money, or legal logic that must stay in sync; extract at two.

**Wrong abstraction (Metz).** Duplication is far cheaper than the wrong abstraction. Smell: a shared function that grows parameters and conditionals as each caller needs something slightly different. Test: *does any caller pass a flag or argument whose only job is to switch off part of the shared code?* If yes, inline the function back into the callers, delete what each caller does not need, and re-extract only what remains truly shared.

**Single Responsibility.** Not "does one thing", but "has one reason to change", meaning one group of stakeholders or one axis of change. Test: *list the last or likely changes; do they touch disjoint parts of this unit?* If one change request forces edits in unrelated methods, split. If every change touches the same lines, it is already cohesive. Don't apply when: the split would force every feature to edit three files (shotgun surgery).

**Open/Closed.** Meyer's original (1988) used inheritance to extend without modifying. Martin's later reading uses polymorphic interfaces. Both help only along an axis of variation you have already seen. Test: *has this code been edited for the same kind of change at least twice?* If so, introduce the seam for that axis only. Otherwise edit the code directly; editing is cheap.

**Liskov Substitution.** A subtype must be usable anywhere its base is without surprising callers: no stronger preconditions, no weaker postconditions, and it preserves the base's invariants. Test: *does any caller check the concrete type, or does any override throw "not supported" or do nothing?* Either means the hierarchy is wrong. Prefer composition or a narrower interface.

**Interface Segregation.** Test: *does a client implement or depend on methods it never calls?* Split the interface by client need. Don't apply when: there is one implementation and one client; the interface itself is the speculation.

**Dependency Inversion.** High-level policy should not import low-level detail; both depend on an abstraction owned by the policy side. Test: *would a test or a swap of the detail (database, clock, HTTP client) force edits in business logic?* Pass the dependency in. Don't apply when: the detail will never be swapped and is cheap to test directly, such as pure functions or a stdlib call.

**Law of Demeter.** A method should talk to its direct collaborators, not reach through them. Test: *does an expression chain through two or more foreign objects (`a.getB().getC().do()`)?* Add a method on the owner, or pass what is needed. Don't apply when: fluent builders, pipelines, and plain data structures, where chaining is not coupling to hidden structure. Wrapping every chain in delegates creates Middle Man.

**Composition over inheritance.** Inherit only for a real, stable is-a relationship that satisfies Liskov, and when you control both classes. Test: *would the subclass override more than it reuses, or inherit methods that make no sense for it?* Compose.

**Information hiding (Parnas, 1972).** Decompose by the design decision likely to change, hiding each such decision inside one module, not by processing steps. Test: *if decision X changes (storage format, algorithm, vendor), how many modules must be edited?* More than one means the secret leaks. This is the strongest basis for choosing module boundaries.

**Hyrum's Law.** With enough users, every observable behavior of an API gets depended on. Test, for a public or widely used API: *does this change alter ordering, error text, timing, or defaults that callers could observe?* Treat it as breaking, or version it. Don't over-apply to private code with callers in the same repo; a compiler and a grep suffice.

**Postel's law ("be liberal in what you accept").** Use with care. Tolerant parsing makes sloppy inputs a de facto standard, and Hyrum's Law then freezes them. Test: *is leniency documented, tested, and logged?* Default for new internal interfaces: strict input validation at the boundary with clear errors.

## Patterns: plain alternative and trigger

Norvig's observation: in dynamic languages many GoF patterns shrink to a function, a closure, or a dictionary. Check the language feature first. Fowler's Replace Conditional with Polymorphism and similar are refactorings to reach for when pain appears, not designs to start from.

### Strategy

Plain alternative: pass a function. Use only when: there are three or more interchangeable algorithms chosen at runtime, and they need their own state or lifecycle.

```python
# Before
class DiscountStrategy(ABC):
    @abstractmethod
    def apply(self, total): ...
class HalfOff(DiscountStrategy):
    def apply(self, total): return total * 0.5
price = HalfOff().apply(total)

# After
def half_off(total): return total * 0.5
def checkout(total, discount=lambda t: t): return discount(total)
```

### Factory / Abstract Factory / Builder

Plain alternative: call the constructor; use keyword arguments or a dict lookup. Use only when: construction must choose among types at runtime from external input, needs non-trivial setup, or must hide a concrete type that you ship across a module boundary. Builder: when a constructor takes more than about five optional parameters and language lacks named args.

```python
# Before
class ReportFactory:
    def create(self, kind):
        return PdfReport() if kind == "pdf" else CsvReport()
report = ReportFactory().create("pdf")

# After (one type known at the call site)
report = PdfReport()
# After (kind comes from config): a table, not a class
REPORTS = {"pdf": PdfReport, "csv": CsvReport}
report = REPORTS[kind]()
```

### Wrong abstraction versus duplication

```python
# Before: shared helper accumulating flags
def format_user(u, short=False, admin=False, html=False): ...

# After inlining: each caller keeps only what it needs
def email_greeting(u): return f"Hi {u.first}"
def admin_row(u): return f"<tr><td>{u.id}</td><td>{u.name}</td></tr>"
```

### Boolean flag parameter

Replace with two named functions (Fowler, Flag Argument). Exception: the caller already holds a boolean (a checkbox value) and just forwards it; or the logic is tangled, in which case keep a private flagged implementation behind two public names.

```python
# Before
book(customer, True)
# After
book_premium(customer)   # book_regular(customer)
```

### Inheritance to composition

Use inheritance only for stable is-a.

```python
# Before: Stack inherits list and exposes insert(), sort(), etc.
class Stack(list): ...
# After
class Stack:
    def __init__(self): self._items = []
    def push(self, x): self._items.append(x)
    def pop(self): return self._items.pop()
```

### Observer / events

Plain alternative: call the dependent code explicitly. Use only when: publisher must not know subscribers, subscribers are added or removed at runtime or by other modules/plugins, and you accept that control flow is no longer readable from the call site. Don't use it for "after saving, send an email" inside one module.

```python
# Before
bus.emit("order_placed", order)   # who listens? grep.
# After
def place_order(order):
    save(order)
    send_confirmation(order)
    update_stock(order)
```

### Repository

Fowler's Repository (PoEAA, Hieatt and Mee) is a collection-like layer between a rich domain model and a data mapper, justified by many domain classes and heavy, repeated querying. Plain alternative: call the ORM or a few query functions directly. Use only when: a real domain model exists, the same queries repeat in several places, or tests need an in-memory substitute for the store. A one-method-per-table wrapper around an ORM that already is a repository/unit of work is pure indirection.

```python
# Before
class UserRepository:
    def get(self, id): return session.get(User, id)
# After
user = session.get(User, id)
```

### State machine as a table

Plain alternative to State-pattern classes: a transition table. Use classes only when each state carries substantial distinct behavior and data.

```python
TRANSITIONS = {
    ("draft", "submit"): "review",
    ("review", "approve"): "published",
    ("review", "reject"): "draft",
}
def next_state(state, event):
    try: return TRANSITIONS[(state, event)]
    except KeyError: raise ValueError(f"{event} invalid in {state}")
```

### Others, briefly

- **Singleton:** use module-level instance or pass the object in; global mutable state hurts tests. Use only for a truly process-wide resource, and still inject it.
- **Decorator, Adapter, Facade:** a wrapper function or a thin adapter is fine when you must isolate a third-party API or a legacy shape. Not justified by "in case we switch vendors" alone.
- **Template Method:** pass the varying step as a function; use inheritance only for an established framework hook.
- **Visitor:** use only for a closed set of node types with many operations (compilers); otherwise a `match` statement.

## Anti-over-engineering checklist

1. Single implementation behind an interface, and no test double needed? Remove the interface.
2. Class name ends in Manager, Handler, Helper, Factory, or Provider with one method? Make it a function.
3. Layer that only forwards calls? Delete it.

## Sources consulted

- https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction
- https://martinfowler.com/bliki/Yagni.html
- https://martinfowler.com/bliki/BeckDesignRules.html
- https://martinfowler.com/bliki/FlagArgument.html
- https://martinfowler.com/eaaCatalog/repository.html
- https://www.hyrumslaw.com/
- https://refactoring.guru/refactoring/smells/dispensables (Speculative Generality, Lazy Class, Middle Man)
- https://www.norvig.com/design-patterns/ (landing page only; slides not readable here)

## Needs verification

- The previous draft was not found at the stated path (the outputs folder was empty), so nothing was compared line by line. This file was written from scratch.
- Parnas 1972, Norvig's slides, and Wikipedia (Liskov, Demeter) could not be read (PDF extraction or timeouts). Their claims here, including Meyer's 1988 date, Liskov's formulation, Parnas's decomposition argument, and Norvig's "patterns become simple in dynamic languages", are from memory.
- Rule of Three attribution (Fowler's page returned 404; commonly credited to Don Roberts in Refactoring), Postel's law critique (Thomson's "Harmful considered harmful" IETF draft), and the "about five parameters" Builder threshold are unverified.
- Code examples are Python and untested.
