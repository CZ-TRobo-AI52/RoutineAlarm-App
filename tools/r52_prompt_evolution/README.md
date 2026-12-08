# R52 Prompt & Instruction Evolution — Bootstrap

**Status: IMPLEMENTED (bootstrap only) / TESTED (CI run 5 passed) / NOT BENCHMARKED**

This isolated, dependency-free Python prototype establishes the first vertical slice:

1. **Prompt Registry** — versioned JSON catalog of 26 provisional prompt modules.
2. **Orchestrator** — deterministic task-tag routing with mandatory constitution and governance modules.
3. **Evaluator** — compares measured candidate metrics against a baseline and rejects unverified candidates, regressions, or excessive token growth.
4. **Evolution** — proposes bounded prompt compositions; it does not rewrite prompts or execute model calls.
5. **Independent verification primitive** — checks an artifact SHA-256 and a separately supplied test exit code.

## Run tests

From the repository root:

```bash
python -m unittest discover -s tools/r52_prompt_evolution -v
```

No third-party packages are required.

## Validation record

GitHub Actions run **48057479770** passed on commit `3edceb207e4b692be580323434ed3f6310d03fda`: Python compile check and all **8 unit tests** passed. The run validates the implementation and test suite at that commit; this README status update is documentation-only.

## Important boundaries

- The orchestrator uses deterministic keyword matching; it is a baseline, not semantic routing.
- Evaluation values must come from an external, reproducible benchmark. The module does not invent or generate scores.
- `verified=True` is an explicit evidence gate, not proof by itself. A future verifier must bind results to immutable run IDs, benchmark inputs, artifact hashes and independently produced test reports.
- Prompt evolution is proposal-only. No automatic promotion, self-modifying source code, deployment, or production integration is enabled.
- The 26 modules are provisional and may be split, merged, replaced or expanded based on evidence.
- This tool is intentionally outside the Android runtime. It does not change alarm behavior, application IDs, signing, or release versions.

## Next validation gates

1. Keep the dedicated CI gate green for every code change; retain the exact commit and run identifier.
2. Add a fixed prompt-routing benchmark with held-out task families.
3. Measure task quality, generalization, token cost, latency and reviewer correction effort.
4. Compare against a no-orchestration baseline under matched conditions.
5. Only then consider semantic routing or automated prompt variant generation.

## Status vocabulary

- **PROPOSED:** architecture and next gates.
- **IMPLEMENTED:** bootstrap code and registry committed.
- **TESTED:** requires a recorded passing test run.
- **BENCHMARKED:** requires a reproducible baseline comparison.
- **DEPLOYED:** not applicable; no deployment performed.
- **VERIFIED:** requires independent artifact and test evidence.
