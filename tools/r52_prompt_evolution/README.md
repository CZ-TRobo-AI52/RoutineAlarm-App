# R52 Prompt & Instruction Evolution — Bootstrap

**Status: IMPLEMENTED (bootstrap + routing benchmark) / TESTED (11 unit tests, latest CI run 26) / BENCHMARKED (curated routing coverage only) / NOT VERIFIED AS MODEL-QUALITY IMPROVEMENT**

This isolated, dependency-free Python prototype establishes the first vertical slice:

1. **Prompt Registry** — versioned JSON catalog of 26 provisional prompt modules.
2. **Orchestrator** — deterministic task-tag routing with mandatory modules and a bounded optional-module budget.
3. **Evaluator** — compares externally measured candidate metrics against a baseline and rejects unverified candidates, regressions, or excessive token growth.
4. **Evolution** — proposes bounded prompt compositions; it does not rewrite prompts or execute model calls.
5. **Verification primitive** — checks an artifact SHA-256 and a separately supplied test exit code.
6. **Routing benchmark** — compares specialist-module routing against a mandatory-only baseline, with direct-tag and paraphrase stress-test splits.

## Run tests

~~~bash
python -m unittest discover -s tools/r52_prompt_evolution -v
~~~

No third-party packages are required.

## Run routing benchmark

~~~bash
python tools/r52_prompt_evolution/benchmark.py
~~~

Optional arguments:

~~~bash
python tools/r52_prompt_evolution/benchmark.py --max-modules 8 --output routing-report.json
~~~

The benchmark reports routing precision/recall, mandatory-only baseline recall, selected-module counts and estimated instruction-word costs. The paraphrase split is deliberately separate so lexical brittleness is visible rather than hidden in an aggregate.

## Validation record

GitHub Actions run **48070200516** (run number 26) passed on head commit **05c990a5fa432ab250ae02d6292e88b3d8dbbdad**. Compile, all **11 unit tests**, benchmark execution, summary publication and artifact upload succeeded.

The run produced artifact **r52-routing-benchmark-066102d3a38b29f262c8dccd2380f4fa9f35b303**, SHA-256 **9ecccf9996df738dfc9ad73f7932d62439812424258e73d6cf3d5cb376c422e4**.

### Benchmark result (r52-routing-v1)

| Split | Cases | Routing precision | Routing recall | Mandatory-only recall |
|---|---:|---:|---:|---:|
| Direct tags | 8 | 0.7857 | 1.0000 | 0.0000 |
| Held-out paraphrases | 4 | 0.0000 | 0.0000 | 0.0000 |

For direct-tag cases, the candidate selected 14 specialist modules for 11 expected module labels (11 correct routes, 3 additional routes). Estimated instruction size was 626 whitespace-separated words versus 480 for the mandatory-only baseline (+30.4%). This is a rough text-size proxy, not actual tokenizer usage, latency, compute or billed tokens.

**Interpretation:** exact-tag routing covers the curated direct cases but fails completely on the held-out paraphrases. This is evidence of lexical brittleness, not semantic generalization or improved downstream answer quality.

## Important boundaries

- The orchestrator uses deterministic exact-tag matching; it is a lexical baseline, not semantic routing.
- The curated benchmark measures routing-label coverage, not actual answer quality, reasoning ability, or downstream task success.
- The paraphrase split is a small stress test, not a representative natural-language evaluation set.
- Instruction word counts are rough cost proxies, not provider token counts, latency or compute measurements.
- Task relevance labels are manually authored and require independent review.
- Evaluation values must come from an external, reproducible benchmark. The module does not invent or generate scores.
- The verified flag is an explicit evidence gate, not proof by itself. A future verifier must bind results to immutable run IDs, benchmark inputs, artifact hashes and independently produced test reports.
- Prompt evolution is proposal-only. No automatic promotion, self-modifying source code, deployment, or production integration is enabled.
- The 26 modules are provisional and may be split, merged, replaced or expanded based on evidence.
- This tool is intentionally outside the Android runtime. It does not change alarm behavior, application IDs, signing, or release versions.

## Next validation gates

1. Have an independent reviewer audit benchmark labels and add new task families and adversarial paraphrases.
2. Improve routing beyond exact keyword matching; compare semantic, embedding-based, classifier and LLM-assisted routers under identical constraints.
3. Add matched end-to-end prompt trials with blind scoring for task quality, generalization, cost, latency and reviewer correction effort.
4. Measure whether any routing quality gain justifies added prompt size and model-call overhead.
5. Replace the caller-supplied verification Boolean with a verifiable evidence bundle bound to immutable run IDs, inputs, outputs, source commit and independent test reports.
6. Only then consider automated prompt variant generation or promotion.

## Status vocabulary

- **PROPOSED:** architecture and next gates.
- **IMPLEMENTED:** bootstrap code, registry and routing benchmark committed.
- **TESTED:** requires a recorded passing test run.
- **BENCHMARKED:** routing coverage has a reproducible harness; model-quality benefit is not established.
- **DEPLOYED:** not applicable; no deployment performed.
- **VERIFIED:** requires independent artifact and test evidence.
