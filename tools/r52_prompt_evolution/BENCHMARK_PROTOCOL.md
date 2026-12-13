# R52 Routing Benchmark Protocol

## Purpose

Measure whether deterministic prompt-module routing selects the specialist modules expected for a curated task. This is a routing diagnostic, not a measure of model intelligence or end-to-end task quality.

## Comparators

- **Candidate:** current registry and orchestrator.
- **Baseline:** mandatory modules only; no task-specific specialist routing.

Both are evaluated on the same task cases. Mandatory modules are not counted as specialist true positives.

## Splits

- **direct:** task wording contains registry tags. This measures whether the current lexical router implements its intended behavior.
- **heldout-paraphrase:** task wording avoids most registry tags. This exposes brittleness to paraphrase and must remain separately reported.

## Metrics

- **Routing recall:** expected specialist modules selected / all expected specialist modules.
- **Routing precision:** expected specialist modules selected / all specialist modules selected.
- **Mandatory-only baseline recall:** expected modules covered by the fixed mandatory set / all expected specialist modules.
- **Estimated instruction words:** whitespace-separated words in selected instruction strings. This is only a rough size proxy, not a tokenizer, token billing or latency measurement.

## Interpretation

A higher direct recall than the mandatory-only baseline demonstrates that keyword routing adds coverage on this curated direct-tag set. It does not demonstrate improved task answers.

A low held-out paraphrase recall is evidence that exact-tag routing is brittle. It is not to be hidden by averaging it with direct cases.

The manually authored expected-module labels are provisional. Before using this benchmark to promote prompt variants, have a reviewer who did not implement the router audit the labels and add independent task families.

## Promotion gate

No prompt or routing strategy is promoted solely because this benchmark passes. Promotion requires matched end-to-end tasks, fixed baselines, blind quality scoring, resource measurements, regression checks and independent evidence bound to immutable run artifacts.
