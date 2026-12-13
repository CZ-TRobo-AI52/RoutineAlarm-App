# R52 Prompt & Instruction Evolution — Bootstrap

**Status: IMPLEMENTED (bootstrap + routing benchmark + evidence manifest) / TESTED (14 unit tests, CI run 33) / BENCHMARKED (curated routing coverage only) / INTEGRITY-RECHECKED (separate CI job) / NOT VERIFIED AS MODEL-QUALITY IMPROVEMENT**

This isolated, dependency-free Python prototype establishes the first vertical slice:

1. **Prompt Registry** — versioned JSON catalog of 26 provisional prompt modules.
2. **Orchestrator** — deterministic task-tag routing with mandatory modules and a bounded optional-module budget.
3. **Evaluator** — rechecks typed, candidate-bound evidence against an independently supplied verification context before comparing measured metrics, protected regressions and token growth.
4. **Evolution** — proposes bounded prompt compositions; it does not rewrite prompts or execute model calls.
5. **Verification primitive** — checks an artifact SHA-256 and a separately supplied test exit code.
6. **Routing benchmark** — compares specialist-module routing against a mandatory-only baseline, with direct-tag and paraphrase stress-test splits.
7. **Evidence manifest** — binds report, test log, registry, dataset, source commit and workflow run; a separate CI job downloads the artifact and re-hashes all four evidence files.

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

## Create and verify evidence locally

The evidence CLI is normally invoked by CI after the unit tests and benchmark complete:

~~~bash
python tools/r52_prompt_evolution/evidence.py create --repo-root . --report benchmark_report.json --test-log unit_tests.log --output manifest.json
python tools/r52_prompt_evolution/evidence.py verify --repo-root . --artifact-dir ./evidence
~~~

The manifest binds the checked-out workflow commit, pull-request source commit when present, workflow run ID, benchmark ID and SHA-256 digests for the report, test log, registry and benchmark cases. CI then re-downloads the uploaded artifact in a separate job and verifies the hashes and run identity.

This is an integrity/provenance check, not an independent judgment that the benchmark labels or model outputs are correct.

For candidate evaluations, see [EVALUATOR_EVIDENCE.md](EVALUATOR_EVIDENCE.md).
The evaluator no longer accepts a caller-supplied verification Boolean. Its
focused regression tests are in `test_candidate_evidence.py`; the historical CI
record below describes the earlier bootstrap run, not the new patch.

## Validation record

GitHub Actions run **48070773182** (run number 33) passed on source head **d0b18eb4476ae952e04554375242f66b9413834b**:
- Python compile check passed.
- All **14 unit tests** passed.
- Benchmark generation and evidence-manifest creation passed.
- Evidence artifact upload passed.
- Separate verification job re-hashed all four files and returned **passed=true**, with no errors.

Artifact: **r52-routing-evidence-f65f77bd0cb89eb0192ac533e13ca17a87ffd1aa**  
Artifact ZIP SHA-256: **6ef6aef25360b39712d5304c0ae2b857f2759820845e63978ecdee2a88a07510**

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
- The evaluator requires a typed evidence reference and a separate trusted verification context. It rechecks manifest and artifact hashes, run identity, candidate identity and measured values on each comparison. The context's manifest pin must originate outside candidate-controlled data. Existing routing-only reports cannot authorize candidate evaluation.
- Prompt evolution is proposal-only. No automatic promotion, self-modifying source code, deployment, or production integration is enabled.
- The 26 modules are provisional and may be split, merged, replaced or expanded based on evidence.
- This tool is intentionally outside the Android runtime. It does not change alarm behavior, application IDs, signing, or release versions.

## Next validation gates

1. Have an independent reviewer audit benchmark labels and add new task families and adversarial paraphrases.
2. Improve routing beyond exact keyword matching; compare semantic, embedding-based, classifier and LLM-assisted routers under identical constraints.
3. Add matched end-to-end prompt trials with blind scoring for task quality, generalization, cost, latency and reviewer correction effort.
4. Measure whether any routing quality gain justifies added prompt size and model-call overhead.
5. Connect future matched-task evaluation reports to an independently sourced verification context before using the evaluator to accept candidates. The typed validation boundary is implemented; the routing CI does not produce model-quality evidence.
6. Only then consider automated prompt variant generation or promotion.

## Status vocabulary

- **PROPOSED:** architecture and next gates.
- **IMPLEMENTED:** bootstrap code, registry, routing benchmark and evidence manifest committed.
- **TESTED:** requires a recorded passing test run.
- **BENCHMARKED:** routing coverage has a reproducible harness; model-quality benefit is not established.
- **DEPLOYED:** not applicable; no deployment performed.
- **VERIFIED:** requires independent artifact and test evidence.
