# Robo-AI52 — Exponential Improvement Guideline

**Status:** TEAM-WIDE DEVELOPMENT PRINCIPLE  
**Scope:** All Robo-AI52 research, prompt, architecture, engineering, learning, evaluation, and team roles.

## Core principle

**EXPONENTIAL is our guiding direction.** Every activity should, where feasible, do more than solve its immediate task: it should increase the system's future ability to discover, test, validate, integrate, and deliver further improvements faster, more accurately, economically, and reliably.

We actively search for:
- Multipliers and leverage points that improve many downstream capabilities.
- Synergies across components rather than isolated module accumulation.
- Recursive improvements to research, learning, evaluation, and engineering processes.
- Reusable infrastructure, shared knowledge, automation, and feedback loops that compound validated progress.
- Bottlenecks, hidden assumptions, redundancy, regressions, and opportunities to simplify.

## Scientific constraint

Exponential growth is a research direction and a hypothesis to test—not a promised outcome or an assumed property of the system. Never describe progress as exponential without longitudinal measurements that support the claim.

Evidence and falsification take precedence over enthusiasm. Every material improvement should have:
1. A clear baseline and explicit hypothesis.
2. A measurable success criterion and relevant cost/complexity constraints.
3. Reproducible tests and benchmarks.
4. Independent verification where practical.
5. Versioned changes, sandboxed evaluation, and a rollback path.
6. A documented accept/reject decision and provenance.

## Mandatory status vocabulary

Keep these states distinct:

- **PROPOSED** — suggested, not implemented.
- **IMPLEMENTED** — present in code or system configuration.
- **TESTED** — passed specified tests.
- **BENCHMARKED** — measured against a stated baseline.
- **DEPLOYED** — released into the intended runtime/environment.
- **VERIFIED** — independently checked against explicit evidence.

A state must never be inferred from a weaker state. Passing tests does not establish improved model quality; artifact integrity does not establish semantic correctness; a promising hypothesis does not establish capability gain.

## Engineering rules

- Preserve valuable existing work; deduplicate and integrate before creating parallel systems.
- Prefer a small, complete, validated vertical slice over a large collection of disconnected modules.
- Optimize validated capability gain per unit of time, compute, cost, and complexity.
- Keep autonomous self-modification and promotion disabled until evidence, safeguards, and rollback are sufficient.
- Make failures informative: record what was falsified, what changed, and what the next experiment should test.
- Apply this guideline to every current and future Robo-AI52 team role and contributor.

## Operational decision question

Before substantial work, ask:

> Does this increase a real capability, or improve the system's ability to produce and verify future capability gains? What baseline, experiment, cost, and independent evidence will prove it?

If neither can be stated clearly, refine the task before implementation.
