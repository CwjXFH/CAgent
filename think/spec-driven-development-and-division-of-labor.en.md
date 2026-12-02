# Spec-Driven Development (SDD) and the Division of Labor in the Age of Human-AI Co-creation

> Notes from an in-depth discussion about SDD: what it is, what the evidence says, what new problems it creates, and what humans should actually do when working with AI.

## 1. Starting from an observation

Anyone who writes code with AI soon runs into the same problem: **code generated directly by AI is often bloated, does not meet requirements, and is too much for a human to review.**

Spec-Driven Development (SDD) is one answer: write the intent down as a spec first, then let the AI implement against it. But as the discussion went on, we found it creates a mirror-image problem:

> **AI-generated documents can be just as bloated, can drift away from the actual code, and are just as hard for humans to review.**

This article builds on that observation: what SDD is, what the existing evidence says, and where humans really fit.

## 2. What is SDD

**Core idea: write the spec first, then let the AI generate code from it. The spec is the first-class artifact; code is its product.**

It is a correction to "vibe coding" (asking an AI to write code from a one-line prompt). A typical flow:

1. **Specify**: describe what to build, why, and the acceptance criteria, without technical solutions yet.
2. **Plan**: decide architecture, tech stack, constraints, and interfaces.
3. **Tasks**: break the plan into small, verifiable tasks.
4. **Implement**: the agent works through the tasks, with humans reviewing at checkpoints.

### Is it a new invention?

No. "Specification first" has decades of history: design by contract, BDD, API-first, and model-driven development (MDD) are all related ideas. What is new is that **AI can read natural language directly, so specs no longer need to be formal or executable, and can be drafted in minutes.**

As an AI-coding method, it mostly appeared in 2025:

| Date | Event |
|---|---|
| 2025-07-14 | AWS launches Kiro, built around requirements → design → tasks |
| 2025-09-02 | GitHub launches Spec Kit, arguing that "intent is the source of truth, not code" |
| 2025-10-15 | Birgitta Böckeler publishes a comparison of Kiro, Spec Kit, and Tessl on Martin Fowler's site |
| 2025-10 to 2026-11 | Empirical research on SDD begins to appear |

## 3. Three representative tools

| | Spec Kit | OpenSpec | Kiro |
|---|---|---|---|
| By | GitHub | Fission AI | AWS |
| Form | CLI plus command templates, installed into the agent you already use | CLI plus skills, installed into the agent you already use | Its own IDE, CLI, and web |
| License | MIT | MIT | Commercial product |
| Main flow | constitution → specify → plan → tasks → implement | explore → propose → apply → archive | requirements → design → tasks |
| Distinctive | Project-level principles (constitution), a complete flow | One folder per change, merged back into living specs on archive, aimed at existing projects | Built into the product; tasks run in dependency-ordered waves |
| Phase gates | Step by step | None; artifacts can be edited at any time | Approval steps, plus a quick one-shot mode |

A rough way to choose:

- New project, want a complete, structured process: Spec Kit.
- Iterating on an existing codebase, want something lightweight: OpenSpec.
- Don't want to assemble tooling, fine with an integrated IDE: Kiro.

Note that this comparison is based on each project's official descriptions, not long-term use. OpenSpec's README also reflects its own view of the other two.

## 4. What the evidence says

### What vendors claim

Both the GitHub and AWS announcements stress: less guessing, explicit requirements, specs as durable context, and easier changes of direction. **None of this is backed by independent evidence.**

### An independent evaluation: Martin Fowler's site

The October 2025 evaluation (Böckeler) raised several concrete criticisms:

- **One workflow doesn't fit every size**: Kiro expanded a small bug into 4 user stories and 16 acceptance criteria; Spec Kit felt like overkill for a mid-sized feature, and the author suspected plain AI-assisted coding would have been faster.
- **Reviewing Markdown is tiring**: Spec Kit produced many repetitive, verbose files, and the author would rather review code.
- **The sense of control may be an illusion**: agents often ignored instructions, for example regenerating classes that already existed.
- **Non-determinism remains**: regenerating from the same spec gave different code.
- **It may repeat MDD's mistakes**: treating specs as source resembles model-driven development, which never took off for business applications.
- **The definition is diffusing**: "SDD" is sometimes used as a synonym for "a detailed prompt."

### Academic research: a CMU empirical study

*Spec-Driven Development as Prescribed and as Practiced* (arXiv 2608.25202) is one of the few systematic studies. It draws on three sources: Reddit discussions, interviews with 21 practitioners, and 266 active GitHub repositories (from a corpus of 470,000 spec files). Key findings:

**1. Practice differs from the "official" way.**
Tool makers say specs should say only "what," but **77.6% of the specs in the sample contained implementation detail**. Users add the "how" when a task is complex or the agent lacks context (such as internal APIs).

**2. People use it selectively.**
Small tasks, bug fixes, one-off scripts, and hotfixes skip SDD. In the sample, 82% of specs describe new features.

**3. Few people read specs in full.**
Most users read only part of a spec, or have another agent review it. Code is mostly verified through tests the agent wrote itself, which one interviewee called "verification debt."

**4. The benefit can't be attributed to SDD.**
Most people felt agents were more reliable with less rework, but could not separate that from concurrent model improvements. One team's conclusion after months of use: "We couldn't prove it improved the code."

**5. The cost doesn't disappear; it moves.**
Spending shifts to planning. In one comparison, SDD runs used roughly 2 to 3 times the tokens and about twice the time. What gets saved is mainly rework, not the bill.

**6. Two kinds of drift.**
- Implementation drift: the agent departs from the spec while implementing.
- Spec decay: the code changes and the spec is not updated.

The paper also notes a point that interviewees did not raise: **the more implementation detail a spec contains, the faster it decays**, because refactoring changes class and function names while the intent stays the same.

**7. Evaluation effort grows with the system and outgrows human review capacity.**
In an existing system, the specs can even become larger than the code.

**8. Individuals benefit; teams resist.**
The person who writes the spec pays the cost, while later teammates and agents receive the benefit. So SDD introduced by one individual often meets team inertia.

### Overall assessment

- **There is no reliable controlled experiment showing SDD beats writing code directly or doing TDD.**
- The data supports "projects with higher-quality specs are healthier," not "adopting SDD makes a project healthier"; the two may share a common cause.
- The paper itself stresses that it is correlational, that its sample leans toward enthusiastic users, and that OpenSpec accounts for 78.4% of the repository sample.

## 5. The core insight: documents get bloated too

Back to the opening observation. The evidence matches it closely:

- A spec is just **another form of AI output**. What constrains it is not a better format but stricter acceptance.
- If nobody reads the spec carefully, SDD merely adds one more layer of unreviewed material.
- If the same agent writes the spec, the code, and the tests, one misunderstanding propagates to all three.

In other words: **SDD does not eliminate "AI produces more than humans can review." It converts part of the output from code into documents.**

## 6. The human role: boundaries, key decisions, strict acceptance

The division of labor that follows: **humans mainly define boundaries, make key decisions, and enforce strict acceptance.**

### Defining boundaries
AI doesn't know your implicit constraints: legacy compatibility, interfaces that must not be touched, team conventions, what is out of scope this time. These cannot be read from code; only a person can state them.

### Key decisions
Technology choices, trade-offs, and priorities carry responsibility and context. AI can offer options, but it should not make the call. The paper also warns that agent-written change records usually say "what changed," not "why," so the rationale has to be added by a person.

### Strict acceptance
At the very least, acceptance criteria should be written or approved by a person. Don't let one agent write the spec, write the code, write the tests, and then accept its own work.

### Two additions

1. **Make acceptance executable where possible.** Relying on people to read documents or diffs runs into the same "can't review it all" problem. Acceptance criteria that become tests turn checking into something mechanical; the human only has to judge whether the criteria themselves are right.
2. **Getting the intent clear is itself human value.** Several interviewees said that having the agent keep asking questions, forcing them to state their goals clearly, was SDD's most real benefit, possibly more than the spec document itself. This is the authors' conjecture and has not been confirmed experimentally.

## 7. Keeping it from becoming a burden

A few practical approaches, combining the paper's recommendations with tool capabilities (a synthesis; their effect has not been verified one by one):

1. **Decide by task size.** Run the full flow for large features; just do small changes and bug fixes directly.
2. **Narrow what humans must read.** Focus on the problem statement, key decisions, and acceptance criteria; treat the rest as context for the agent.
3. **Limit length.** OpenSpec's `config.yaml` supports per-artifact rules, such as capping proposal length or requiring an explicit "out of scope" section.
4. **Keep implementation detail out of specs.** The more specific, the faster it expires and the longer it gets.
5. **Put stable team knowledge in shared configuration** (such as `config.yaml` or `CLAUDE.md`) rather than repeating it in every spec.
6. **Don't let an agent review its own implementation**, and don't hand spec review entirely to an agent; otherwise nobody is deciding what the system should do.

## 8. Trying it on an existing project

For a long-lived existing project, OpenSpec is the better fit: it is explicitly designed for existing projects and works one folder per change, without requiring you to write specs for the whole project first.

Before installing third-party tools, do basic provenance checks: where the package's repository points, its license, whether it runs scripts at install time, whether it carries signatures or build provenance, and whether the package name matches the official documentation. Pin the version rather than installing the latest. Note that such checks only reduce risk; they do not guarantee safety, and transitive dependencies and source code were not audited one by one.

Points to keep in mind when enabling it on an existing project:

1. Initialize on a branch first, look at which files it generates, and then decide whether to merge them.
2. Don't rush to back-fill specs. Take one small or medium requirement through the whole flow: explore → propose → apply → archive.
3. Put implicit constraints that an agent can't read from the code into `config.yaml`.
4. Keep the working tree clean before implementation, so the agent doesn't accidentally touch uncommitted changes.
5. If you don't want teammates to see it yet, use `.git/info/exclude` as a local ignore, without touching the version-controlled `.gitignore`.

### Numbers worth recording during a trial

- How long are the proposal, design, and tasks combined, and how much time did you spend reading them?
- How large would the diff you have to review be if you had let the AI write the code directly?

If the former is harder to review than the latter, the flow isn't worth it for that requirement. That is a valuable conclusion in itself.

## 9. Limits and reservations

- **The evidence is thin overall**: existing studies have small samples, lean toward enthusiastic users, and lack controlled experiments. The right stance for now is "plausible but unproven."
- **The division of labor is a synthesis**: it comes from research and discussion, not a validated best practice. Models keep improving, and how much humans need to step in will change.
- **Tools are changing fast**: the descriptions of Spec Kit, OpenSpec, and Kiro here come from their official pages at the time of writing; commands and flows may have changed.
- **There's a risk of agreeing too readily**: conclusions in the later part of the discussion were easy to converge on. The real test is to run it yourself and calibrate against actual data.

## Closing

The value of SDD is not "one more layer of documents." It is that **it pushes us to think through intent, draw boundaries, and define acceptance criteria.** If nobody does those three things, the spec becomes just another pile of unreviewed AI output.

In the age of human-AI co-creation, AI generates, and humans do three things: **set boundaries, make key decisions, and enforce strict acceptance.** Whether this division holds up in your project is not answered in this article; it is answered in the numbers after you finish your first requirement.

## References

- GitHub Blog: [Spec-driven development with AI: Get started with a new open source toolkit](https://github.blog/ai-and-ml/generative-ai/spec-driven-development-with-ai-get-started-with-a-new-open-source-toolkit/) (2025-09-02)
- Kiro Blog: [Introducing Kiro](https://kiro.dev/blog/introducing-kiro/) (2025-07-14)
- Birgitta Böckeler, Martin Fowler's site: [evaluation of Kiro, Spec Kit, and Tessl](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) (2025-10-15)
- Agarwal et al., [Spec-Driven Development as Prescribed and as Practiced](https://arxiv.org/abs/2608.25202), arXiv 2608.25202
- Official repositories and docs: [Spec Kit](https://github.com/github/spec-kit), [OpenSpec](https://github.com/Fission-AI/OpenSpec), [Kiro Specs](https://kiro.dev/docs/specs/)
