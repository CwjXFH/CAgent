# Systems Thinking for Software Diagnosis and Design

Load this when a problem recurs, a fix backfires, load collapses nonlinearly, or a design contains feedback (retries, autoscaling, queues, caches, quotas, metrics-as-targets). Skip it for local, deterministic bugs.

## Core vocabulary (software mapping)
- **Stock**: anything that accumulates: queue depth, open connections, backlog, cache contents, error budget, tech debt. It changes only via **flows** (arrival, completion, leak, eviction) and cannot be reset by a decision, only drained over time.
- **Balancing loop** pushes a stock toward a target (autoscaler, rate limiter, circuit breaker, backpressure). **Reinforcing loop** amplifies itself (retries, cache stampede, GC death spiral, debt compounding).
- **Delay** between measurement, decision and effect, judged against how fast the stock moves, is the usual source of oscillation.
- **Bottleneck**: one constraint governs throughput; relieving it exposes the next.
- **Nonlinearity**: queueing delay grows steeply as utilization approaches 100%, so "fine at 70%" says little about 95%. Little's law (items in system = arrival rate x time in system) lets you sanity-check pool, queue and concurrency sizes from two measured numbers.

## Diagnostic procedure
1. **Name the behavior over time** (growth, oscillation, plateau, collapse). Pattern first, causes second; a graph beats a story.
2. **List stocks and flows** involved. Which stock is growing, and which inflow exceeds which outflow? Do the arithmetic before theorizing.
3. **Draw loops with signs and delays.** Mark each link as same-direction or opposite-direction, then label each loop reinforcing or balancing. Find the loop whose delay is long relative to the stock's rate of change.
4. **Find the dominant loop at the moment of failure.** Systems often switch dominance: a balancing loop saturates and a reinforcing one takes over.
5. **Check for a sustaining effect.** After the trigger is gone, does the failure persist (retries, cold caches, backlog)? If so, removing the trigger will not fix it; you must break the loop or shed load.
6. **Choose the intervention by the leverage ladder below**, cheapest sufficient level first, but do not stay at parameters if parameters already failed once.
7. **Predict side effects** (where does the displaced load go? who adapts?), then state the metric that would show the fix working or backfiring.

## Leverage points, in my own words, mapped to software (weakest to strongest)
Meadows' revised list has twelve. Her stated caveat: this is a prompt for thinking, not a recipe, and intuition often pushes the lever the wrong way.
12. **Numbers**: timeouts, pool sizes, thresholds. Cheap, rarely behavior-changing, except near a critical value (a retry multiplier, a utilization knee).
11. **Buffer size relative to flow**: queue capacity, connection headroom, spare capacity. Big buffers stabilize but add latency and cost; undersized ones make spikes fatal.
10. **Stock-and-flow structure**: topology, fan-out, shared-database layout, serial versus parallel paths. Powerful, slow, costly to change; get it right at design time.
9. **Delay length versus rate of change**: metric lag, scale-up time, cache TTL, deploy time. Usually easier to slow the change (ramp, rate-limit) than shorten the delay.
8. **Strength of balancing loops**: circuit breakers, load shedding, admission control, backpressure. Keep rarely used safety loops even though they look like waste; they must scale with the disturbance they correct.
7. **Gain of reinforcing loops**: retry multiplier, fan-out amplification, cache refill herd. Cutting gain (retry budgets, jitter) beats adding more correction.
6. **Information flows**: who sees what, when. A new feedback path (a cost dashboard in front of the team that causes the cost, error visibility at the caller) is often the best cost-per-effect.
5. **Rules**: incentives, ownership, deploy gates, SLO policies, API contracts.
4. **Power to change structure**: ability of the system and team to evolve: tests, modularity, feature flags, safe experiments, diversity of approaches.
3. **Goals**: what the system is rewarded for (uptime, velocity, coverage, ticket count). Every lower level bends toward the goal.
2. **Paradigm**: shared assumptions ("failures are rare", "more features is progress").
1. **Transcending paradigms**: holding any model loosely.

## Archetypes mapped to incidents
- **Fixes that fail / shifting the burden**: symptom relief that erodes capacity for the real fix.
- **Tragedy of the commons**: shared connection pool or database with no usage feedback to consumers.
- **Success to the successful**: hot partition or "golden" service gets more traffic, investment, then more dependents.
- **Eroding goals**: normalizing flaky tests or warnings.
- **Policy resistance**: a mandate the system's incentives fight, e.g., change-freeze rules that push risky batching.

## Worked mini-examples
**1. Retry storm (reinforcing loop).** A dependency slows; callers time out and retry; retries raise load; the dependency slows further. If each request is retried three times, offered load can multiply by up to four at the worst layer, and with layered retries multiplicatively more. Even after the original trigger ends, the retry load can keep the service down (the metastable pattern: a trigger starts it, a sustaining loop holds it). Lever: cut loop gain (retry budget as a fraction of traffic, backoff with jitter, retries at one layer only), strengthen the balancing loop (load shedding, circuit breaker), and make failures cheap and fast.

**2. Autoscaler oscillation (delay).** Scale-out reacts to a 5-minute-averaged CPU metric, then instances need 3 minutes to warm. Load rises, the signal lags, the scaler overshoots, then scales in too hard and repeats. Lever: shorten or smooth delay mismatch (faster metric, warm pools, predictive or step policies), add cool-down and hysteresis, and slow demand growth by ramping traffic. Retuning the threshold alone (a parameter) usually only moves the cycle.

**3. Queue backlog (stock and flow).** Arrivals 1,000/s, service capacity 950/s: the backlog grows by 50/s, and by Little's law latency rises with it. Adding a bigger buffer only delays the pain. Relief means raising outflow, lowering inflow (shed, reject early), or bounding the stock. Once capacity returns to 1,100/s, draining a 600,000-item backlog takes 600,000 / 150 = 4,000 s, so recovery is slow even after the fix; plan for drain time and prioritize fresh work over stale.

**4. Shifting the burden (hotfix loop).** A flaky job is repaired by an on-call manual restart script. Pain drops, so the root-cause ticket is deprioritized, the script becomes load-bearing, and the one engineer who understands it becomes a dependency. Lever: keep the symptom fix, give it an owner and an expiry, and track the fundamental fix in the same loop; measure how often the workaround runs.

**5. Goodhart on test coverage (goal and rules).** A team is rewarded for a coverage percentage. Tests that execute code without assertions appear; coverage rises while defect escape stays flat. The measure stopped tracking the aim once it became the target. Lever: change the information (mutation score, escaped defects, time to detect), pair metrics that pull against each other, and treat coverage only as a gap-finding hint.

## Decision rules
- When a parameter change failed once, do not try a second parameter; move up the ladder.
- Prefer reducing a reinforcing loop's gain over adding corrective capacity.
- Every retry, queue and autoscaler needs a stated bound, owner and failure behavior.
- Measure delay against the rate of change before touching thresholds.
- Put cost and error signals in front of the actors who cause them.
- Design for recovery from overload (shed, degrade, drain), not only prevention.
- Treat any single metric used as a target as gameable; pair it with an outcome measure.
- Conway's law as a structural lens: system boundaries tend to mirror communication boundaries, so a recurring cross-service defect may be an org-interface problem.

## Do not apply when
- The bug is deterministic and local (null deref, off-by-one): debug it directly.
- The system is small, single-threaded or has no feedback; a loop diagram is overhead.
- You lack data: a model without measurements is a hypothesis, so mark it as one.
- Under active outage, stabilize first (shed, roll back), analyze structure afterward.
- Do not treat leverage ranking as law: a number can matter enormously near a threshold, and structural changes can be too expensive for the gain.

## Sources consulted
- https://donellameadows.org/archives/leverage-points-places-to-intervene-in-a-system/ (fetched and read; first ~80% including all levels down to goals)
- https://www.usenix.org/system/files/osdi22-huang-lexiang.pdf (Huang et al., "Metastable Failures in the Wild"; fetched, but raw PDF not read in detail; sustaining-effect framing relied on prior knowledge)
- Attempted but unreachable (timeouts): https://sre.google/sre-book/addressing-cascading-failures/, https://sre.google/sre-book/handling-overload/, https://en.wikipedia.org/wiki/System_archetype, https://en.wikipedia.org/wiki/Little%27s_law, https://en.wikipedia.org/wiki/Goodhart%27s_law

## Needs verification against the book
- Exact names and count of Meadows' book archetypes and system "traps" (the book's list and wording, e.g., drift to low performance, rule beating, seeking the wrong goal) versus my mapping above.
- The book's leverage list order and wording; the essay was revised and the book may differ slightly.
- The book's "hierarchy", "resilience", "self-organization" chapters: confirm my design takeaways.
- SRE book specifics (retry budget numbers, load-shedding guidance), Little's law and queueing statements, and Conway/Goodhart attributions, from memory only.
- The sections of the Meadows essay beyond goals (paradigms, transcending) were truncated in fetch.
