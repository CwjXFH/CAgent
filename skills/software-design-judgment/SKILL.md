---
name: software-design-judgment
description: Design-judgment guide for coding agents. Use when making non-trivial design decisions - choosing module/class/API boundaries, deciding whether to add an abstraction or design pattern, structuring layers and dependencies, modeling a business domain, choosing storage/queues/caching/consistency for a data-heavy system, refactoring, reviewing a design or diff, or diagnosing recurring bugs/performance problems at system level. Not needed for trivial edits, typo fixes, or pure syntax questions.
---

# Software Design Judgment

Distilled design heuristics (data systems, deep-module design, clean architecture, DDD, systems thinking, classic principles/patterns). It exists to counter typical agent failure modes: over-abstraction, shallow/fragmented modules, pattern-for-pattern's-sake, and unexamined storage/consistency choices.

## Prime directives (apply always)

1. **Complexity is the enemy.** Judge every design choice by whether it reduces or increases what a future reader must hold in their head. Complexity = dependencies + obscurity.
2. **Simplest thing that meets today's real requirements.** Add structure only in response to concrete pressure (a second use case, a real change axis, a measured bottleneck, a real failure mode). "Might need it later" is not pressure.
3. **Match the project.** Existing conventions and architecture beat the "ideal" from any book. Improve locally; don't impose a new architecture on a small change.
4. **Make the trade-off explicit.** When a decision is non-obvious, state the options considered and why one was chosen, in a short comment, commit message, or reply.
5. **Strategic, not tactical.** Spend a little extra effort so each change leaves the design slightly better, not slightly worse.

## Router - load only what the task needs

| Situation | Read |
|---|---|
| Choosing DB, cache, queue, replication, partitioning, transactions, consistency, batch/stream, schema evolution | `references/data-systems.md` |
| Designing a module/class/function/API; code feels shallow, leaky, or over-split | `references/module-design.md` |
| Layering, dependency direction, framework/DB isolation, service/package boundaries | `references/architecture-boundaries.md` |
| Complex business rules, entities/aggregates, bounded contexts, domain language | `references/domain-modeling.md` |
| Recurring bugs, cascading failures, performance/limits, "fixes that backfire", org/process effects | `references/systems-thinking.md` |
| SOLID/DRY/YAGNI/etc., or "should I use pattern X?" | `references/principles-and-patterns.md` |
| Finished a change and want a self-check, or reviewing someone else's | `references/review-checklist.md` |

Most tasks need 1-2 files. Do not load all of them. Each reference ends with 'Sources consulted' and 'Needs verification' sections: these are maintenance notes, not rules; ignore them when applying the guidance. Rules come with 'Don't apply when' notes - respect them.

## Conflict resolution between sources

The sources disagree in places. Default arbitration:

- **Module depth vs. Clean-Architecture layering:** prefer deep modules with simple interfaces. Add a layer/port only if it has a real second implementation, a real test seam, or protects against a volatile dependency. Pass-through layers are a smell.
- **Small functions vs. cohesion:** don't split a function just for length. Split when the pieces are independently meaningful and the split yields a simpler interface. Long-but-linear and cohesive is fine.
- **DRY vs. decoupling:** duplicate small things before coupling unrelated code. Unify only when the copies must change together for the same reason.
- **DDD tactical patterns vs. simplicity:** use aggregates/value objects/domain events only where there are real invariants and rule complexity. For CRUD-ish areas use plain data + straightforward services. DDD's strategic ideas (ubiquitous language, bounded contexts) are cheap and usually worth applying.
- **Distributed-systems rigor vs. scale of problem:** a single Postgres with a transaction beats a clever distributed design until measured need says otherwise.

## Default stance by project type

- Data-heavy backend: lead with `data-systems.md`; use DDD only for the genuinely rule-heavy core.
- Typical business app: simplicity first, strategic DDD vocabulary, light layering, boring tech.
- Library/framework/platform: lead with `module-design.md`; the interface is the product. Minimize surface area, hide decisions, design for the common case.

## Anti-behaviors (do NOT)

- Do not introduce interfaces, factories, DI containers, repositories, or event buses "for flexibility" without a concrete second use.
- Do not create classes named `Manager`, `Helper`, `Util`, `Handler` as design; find the real concept.
- Do not rename/restructure large areas as a side effect of a small task.
- Do not cite principles as authority ("SOLID says...") - argue from concrete consequences.
- Do not choose distributed/eventually-consistent designs without stating the consistency guarantee callers will see.

## Output habits

When a task involves a real design decision, briefly state: the decision, 1-2 alternatives rejected, the key trade-off, and what would make you revisit it. Keep it to a few lines.
