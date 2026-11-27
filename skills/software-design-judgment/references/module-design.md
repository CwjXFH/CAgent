# Module Design Rules (after Ousterhout, A Philosophy of Software Design)

Core test for every rule below: does the change reduce what a reader must know, or make the needed knowledge more obvious? Complexity is judged by the reader, not the author. If a reviewer finds code confusing, treat the code as complicated.

## 1. Depth: judge modules by interface cost vs. hidden functionality

When splitting or adding a class/function -> ask "how much does the caller get for how much they must learn?" Prefer a small interface hiding a lot of behavior. Avoid wrappers whose interface is as complicated as their body.
Don't apply when: the unit is a plain data holder, or a thin adapter is required by a framework or a stable boundary.

```python
# shallow: caller handles the sequencing
f = open_file(p); data = read_all(f); close_file(f)
# deep: one call hides handle, buffering, cleanup
data = read_text(p)
```

Interface cost includes everything a caller must know: signature, side effects, ordering rules, exceptions, and performance traps. A short signature with a hidden precondition is not a simple interface.

## 2. Method length: split by abstraction, not by line count

When a function is long -> split only if each piece has a clean, independent contract a reader can trust without opening the others. Avoid length quotas and a "one thing" rule; both invite fragments. A function that is long but does one deep job with a simple signature is fine.
Red signal: while reading you flip between two functions to understand either one (they are conjoined) -> merge them. Ordering definitions cleverly does not repair conjoined code.
Split when: the pieces are genuinely separable (a subtask with its own simple contract) or the function mixes general and special-purpose logic.
Don't merge when: the shared tangle is only apparent and each piece can be understood alone.
Disagreement to remember: Martin accepts extra tangling for finer decomposition and prefers erring toward more splitting; Ousterhout weights tangling and shallow interfaces more. In the public discussion both agreed that over-decomposition is possible and that the first edition of Clean Code gave little guidance on spotting it. In their PrimeGenerator exchange, tiny helpers hid a side effect and an input-ordering constraint, and a later split caused a measured slowdown of 3-4x on a hot loop. Lesson: before splitting, check that the split does not hide side effects or add passes over data.

## 3. Information hiding and leakage

When two modules both encode the same design decision (file format, wire layout, retry policy) -> move the decision into one module, or extract a third module both use. Avoid temporal decomposition (reader, then parser, then writer as separate classes that all know the format); structure by knowledge, not by execution order.
Overexposure: if a common-case call forces the caller to learn rarely used features or parameters, redesign the common path to be simple.
Don't apply when: the information is truly part of the contract (documented protocol) and the caller needs it.

```python
# leaky: both classes know the "key=value;" format
class Writer: def put(self, k, v): self.out.write(f"{k}={v};")
class Reader: def get(self, s): return dict(p.split("=") for p in s.split(";") if p)
# hidden: one class owns the format
class Codec:
    def encode(self, d): ...
    def decode(self, s): ...
```

## 4. Layers: each layer needs a different abstraction

When a method only forwards to another method with the same or similar signature -> delete it, call the target directly, or move real work in. Avoid pass-through methods, thin decorators, and variables threaded through many signatures. For the latter, hold shared state in a context object created once.
Legit exceptions: a dispatcher choosing among implementations; a decorator that adds meaningful behavior; a boundary that must not leak a dependency.

```python
# before: pass-through
class UserService:
    def get(self, id): return self.repo.get(id)
# after: callers use repo.get, or the service adds caching/authorization worth owning
```

## 5. Pull complexity downward

When a design choice forces every caller to deal with a hard case or configure a knob -> handle it inside the module with a sensible default. Treat each new configuration parameter as a small admission that the module could not decide. Avoid exporting complexity merely because it is easier for the implementer.
Don't apply when: only the caller has the needed knowledge (timeouts depend on the use), or pulling down would drag in unrelated dependencies. Then expose a parameter with a default.

## 6. Make modules somewhat general-purpose

When designing a new class -> make the interface general enough for several uses, while the functionality covers today's needs only. Avoid APIs shaped around one screen or caller; they sprout shallow, single-use methods and leak caller concepts. Specialization is pushed up (into top-level feature code) or down (into drivers or plug-ins behind a general interface).
Check questions: what is the simplest interface covering current needs? In how many situations is this method used? Is the API still easy for today's use? A one-character-at-a-time API is general but awkward: you have gone too far.
Don't apply when: speculative features would be built; generality applies to the interface, not to an implementation of imagined future behavior.

```java
// special-purpose: mirrors UI actions
void backspace(Cursor c); void delete(Cursor c); void deleteSelection(Selection s);
// general-purpose: UI composes the behavior
void delete(Position start, Position end);
Position move(Position p, int chars);
// UI: text.delete(text.move(cur, -1), cur)   // backspace is now visible where it matters
```

Related: remove special cases by redefining the normal case (an always-present empty selection removes every "no selection" branch).

## 7. Define errors out of existence

When an error condition can be made impossible by changing the operation's semantics -> change the semantics. Avoid throwing for things callers cannot meaningfully handle. Four tools, in order: define it away; mask it inside a lower layer; aggregate many handlers into one upper-level handler; crash for rare, unrecoverable cases (e.g. out of memory in a tool).
Examples: "delete" meaning "ensure absent" (no failure when already absent); substring/slice clamping out-of-range bounds to the overlap; an empty selection instead of a null one.

```python
# before: every caller guards
if key in cache: del cache[key]
# after: operation guarantees postcondition "key is absent"
cache.pop(key, None)
```

Don't apply when: silent success hides real data loss, security failures, or caller bugs; the caller truly must distinguish the outcomes (payment declined vs. network down); or a contract requires fail-fast. Excess masking and excess definition both hurt. Fewer exception types and fewer throw sites beat elaborate hierarchies.

## 8. Design it twice

When an interface or module boundary is significant and hard to change (public API, storage schema, cross-team contract) -> sketch two or three radically different designs before committing. Compare on interface simplicity, ease of use for common calls, and what implementation freedom each leaves. Avoid picking the first idea; even if your first idea wins, you will know why.
Agent practice: write each alternative as interface signatures plus a usage snippet, not as implementation. Record the rejection reason in one line.
Don't apply when: the change is local, trivially reversible, or the alternative space is truly narrow. Cap the effort; hours, not days.

## 9. Comments first: write interface documentation before the body

When starting a class or method -> write the interface comment first, then signatures, then the body. If the comment is hard to write or long-winded, the abstraction is wrong; fix the design while it is cheap. Avoid comments that restate code, and avoid putting implementation details into interface comments (they teach callers things they should not rely on).
Interface comment should state: what it does, inputs and units, return meaning, side effects, preconditions, errors, and thread or ordering rules. Implementation comments explain why and non-obvious parts only.
Don't apply when: the function is trivially self-describing (a simple accessor) or code is throwaway. Prefer shorter names plus a comment over very long names that try to carry a contract.

```python
def reserve(sku: str, qty: int) -> Reservation | None:
    """Hold qty units for 15 minutes. Returns None if stock is insufficient;
    never partially reserves. Safe to call concurrently."""
```

Note on contested ground: Martin treats comments as a last resort and trusts code and names more; Ousterhout argues interface contracts cannot be expressed in code and missing comments cost more than stale ones. For agents: always document contracts of non-private interfaces; never invent claims you did not verify in the code.

## 10. Performance

When tempted to bend a clean design for speed -> measure first. Simple, deep designs are often fast enough, because less code means fewer layers and special cases. Avoid micro-optimizing before profiling.
When a path is truly hot -> design the critical path to do the minimum work and keep the optimized code behind a simple interface; do not splash optimizations through callers.
Don't apply when: performance is the main requirement (the reason for the algorithm), then comment the non-obvious optimizations and protect them from refactoring that adds passes.

## 11. Strategic vs. tactical

When adding a feature -> spend a small, steady share of effort (on the order of 10-20 percent) improving design of what you touch. Avoid "just make it work" patches that add special cases; a fast tactical contributor can leave a more expensive system behind.
Don't apply when: genuine prototype, spike, or emergency fix; mark it and plan cleanup.

## Red-flag checklist (use in review)

- Shallow module: interface about as complex as implementation.
- Information leakage: same decision in several modules.
- Temporal decomposition: structure follows execution order.
- Overexposure: simple use needs rare features.
- Pass-through method or variable.
- Repetition: same non-trivial code in several places.
- Special-general mixture: general mechanism contains special-case code.
- Conjoined methods: cannot be understood independently.
- Comment repeats code; implementation details in an interface comment.
- Vague name, or a name that is hard to choose.
- Hard-to-describe interface (an interface comment grows long).
- Nonobvious code (behavior not guessable on a quick read).

## Sources consulted

- https://github.com/johnousterhout/aposd-vs-clean-code/blob/main/README.md (Ousterhout/Martin discussion; read in full: method length, comments, PrimeGenerator, TDD)
- https://web.stanford.edu/~ouster/cgi-bin/aposd.php (book site; second-edition changes, free extract)
- https://web.stanford.edu/~ouster/cgi-bin/aposd2ndEdExtract.pdf (official extract; Chapter 6 on general-purpose modules, read via OCR)
- https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/index.php (course description)
- https://blog.pragmaticengineer.com/a-philosophy-of-software-design-review/ (review; chapter-by-chapter takeaways, including design it twice, exceptions, comments)

## Needs verification against the book

Not reachable in this session: the Google Tech Talk transcript and the full book text. These come from memory or secondary summary only:
- Chapter 10 details: exact examples (Tcl unset, Java substring, Windows vs. Unix file deletion) and the four-technique ordering.
- Chapter 7 list of legitimate pass-through cases and the "context object" remedy (Ch. 7 vs. Ch. 8 placement).
- Chapter 11 guidance on how many alternatives and effort limits.
- Chapter 15 wording on writing comments first, and the 10-20 percent investment figure (Chapter 3).
- Chapter 20 performance advice specifics, and the exact red-flag names and count.
- Whether the first-edition draft file matched this structure: the original draft was not found at the stated path, so no line-by-line corrections were made.
