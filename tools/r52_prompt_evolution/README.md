# R52 Prompt & Instruction Evolution — Bootstrap

**Status: IMPLEMENTED (bootstrap + routing benchmark) / TESTED (11 unit tests, CI run 14) / BENCHMARKED (routing coverage only) / NOT VERIFIED AS MODEL-QUALITY IMPROVEMENT**

This isolated, dependency-free Python prototype establishes the first vertical slice:

1. **Prompt Registry** — versioned JSON catalog of 26 provisional prompt modules.
2. **Orchestrator** — deterministic task-tag routing with mandatory modules and a bounded optional-module budget.
3. **Evaluator** — compares externally measured candidate metrics against a baseline and rejects unverified candidates, regressions, or excessive token growth.
4. **Evolution** — proposes bounded prompt compositions; it does not rewrite prompts or execute model calls.
5. **Verification primitive** — checks an artifact SHA-256 and a separately supplied test exit code.
6. **Routing benchmark** — compares specialist-module routing against a mandatory-only baseline, with direct-tag and paraphrase stress-test splits.

## Run tests

\`\`\`bash
python -m unittest discover -s tools/r52_prompt_evolution -v
\`\`\`

No third-party packages are required.

## Run routing benchmark

\`\`\`bash
python tools/r52_prompt_evolution/benchmark.py
\`\`\`

Optional arguments:

\`\`\`bash
python tools/r52_prompt_evolution/benchmark.py --max-modules 8 --output routing-report.json
\`\`\`

The benchmark reports routing precision/recall, mandatory-only baseline recall, selected-module counts and estimated instruction-word costs. The paraphrase split is deliberately separate so lexical brittleness is visible rather than hidden in an aggregate.

## Validation record

GitHub Actions run **48069408690** passed on commit \`404e531efbc8e85f03efba24959be1556713f338\`: Python compile check and all **11 unit tests** passed.

The CI workflow now also runs the routing benchmark, publishes its JSON in the workflow summary and uploads the report as a build artifact. The next run will provide the first CI-produced benchmark artifact.

## Important boundaries

- The orchestrator uses deterministic exact-tag matching; it is a lexical baseline, not semantic routing.
- The curated benchmark measures routing-label coverage, not actual answer quality, reasoning ability, or downstream task success.
- The paraphrase split is a stress test, not a representative natural-language evaluation set.
- Instruction word counts are rough cost proxies, not provider token counts, latency or compute measurements.
- Task relevance labels are manually authored and require independent review.
- Evaluation values must come from an external, reproducible benchmark. The module does not invent or generate scores.
- \`verified=True\` is an explicit evidence gate, not proof by itself. A future verifier must bind results to immutable run IDs, benchmark inputs, artifact hashes and independently produced test reports.
- Prompt evolution is proposal-only. No automatic promotion, self-modifying source code, deployment, or production integration is enabled.
- The 26 modules are provisional and may be split, merged, replaced or expanded based on evidence.
- This tool is intentionally outside the Android runtime. It does not change alarm behavior, application IDs, signing, or release versions.

## Next validation gates

1. Obtain and inspect the CI benchmark artifact and its held-out paraphrase results.
2. Expand the benchmark with independently reviewed task families and adversarial cases.
3. Add matched end-to-end prompt trials with blind scoring by task quality, generalization, cost, latency and reviewer correction effort.
4. Compare routing and prompt composition against fixed-prompt and no-orchestration baselines under matched conditions.
5. Replace the caller-supplied verification Boolean with a verifiable evidence bundle bound to immutable run IDs, inputs, outputs, source commit and independent test reports.
6. Only then consider semantic routing or automated prompt variant generation.

## Status vocabulary

- **PROPOSED:** architecture and next gates.
- **IMPLEMENTED:** bootstrap code, registry and routing benchmark committed.
- **TESTED:** requires a recorded passing test run.
- **BENCHMARKED:** routing coverage has a reproducible harness; model-quality benefit is not established.
- **DEPLOYED:** not applicable; no deployment performed.
- **VERIFIED:** requires independent artifact and test evidence.
