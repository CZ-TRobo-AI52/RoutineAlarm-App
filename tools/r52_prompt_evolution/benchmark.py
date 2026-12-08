"""Reproducible routing benchmark for the R52 prompt orchestrator.

Scores routing coverage against a fixed mandatory-only baseline. Token counts
are explicitly estimates based on whitespace-separated instruction words;
they are not provider token measurements or task-quality measurements.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from engine import PromptRegistry


ROOT = Path(__file__).resolve().parent
REGISTRY_PATH = ROOT / "registry.json"
CASES_PATH = ROOT / "benchmark_cases.json"


def _ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def run_benchmark(
    registry_path: str | Path = REGISTRY_PATH,
    cases_path: str | Path = CASES_PATH,
    max_modules: int = 8,
) -> dict[str, Any]:
    registry = PromptRegistry.load(registry_path)
    dataset = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    mandatory = {
        module.id for module in registry.modules.values() if module.always_include
    }
    results: dict[str, Any] = {}

    for split in sorted({case["split"] for case in dataset["cases"]}):
        cases = [case for case in dataset["cases"] if case["split"] == split]
        expected_total = selected_total = hits = 0
        baseline_hits = 0
        candidate_instruction_words = baseline_instruction_words = 0
        case_results = []

        for case in cases:
            expected = set(case["required"])
            unknown = expected - set(registry.modules)
            if unknown:
                raise ValueError(f"unknown expected modules in {case['id']}: {sorted(unknown)}")

            plan = registry.select(case["task"], max_modules=max_modules)
            selected = set(plan.module_ids)
            specialist_selected = selected - mandatory
            case_hits = len(expected & specialist_selected)
            expected_total += len(expected)
            selected_total += len(specialist_selected)
            hits += case_hits
            baseline_hits += len(expected & (mandatory - mandatory))
            candidate_instruction_words += sum(
                len(registry.modules[module_id].instruction.split())
                for module_id in selected
            )
            baseline_instruction_words += sum(
                len(registry.modules[module_id].instruction.split())
                for module_id in mandatory
            )
            case_results.append({
                "id": case["id"],
                "family": case["family"],
                "expected": sorted(expected),
                "selected": sorted(selected),
                "matched": sorted(expected & specialist_selected),
                "missed": sorted(expected - specialist_selected),
            })

        recall = _ratio(hits, expected_total)
        precision = _ratio(hits, selected_total)
        results[split] = {
            "case_count": len(cases),
            "expected_specialist_modules": expected_total,
            "selected_specialist_modules": selected_total,
            "true_positive_routes": hits,
            "routing_precision": round(precision, 4),
            "routing_recall": round(recall, 4),
            "mandatory_only_baseline_recall": round(_ratio(baseline_hits, expected_total), 4),
            "estimated_instruction_words_candidate": candidate_instruction_words,
            "estimated_instruction_words_baseline": baseline_instruction_words,
            "cases": case_results,
        }

    direct = results.get("direct", {})
    heldout = results.get("heldout-paraphrase", {})
    return {
        "benchmark_id": dataset["benchmark_id"],
        "registry_id": registry.registry_id,
        "max_modules": max_modules,
        "method": "deterministic exact-tag routing vs mandatory-only baseline",
        "limitations": [
            "Curated benchmark; not evidence of real-world task success.",
            "Held-out paraphrases test lexical robustness, not full semantic understanding.",
            "Instruction word counts are rough cost proxies, not model token or latency measurements.",
            "Task relevance labels are human-authored and require independent review."
        ],
        "summary": {
            "direct_routing_recall": direct.get("routing_recall", 0.0),
            "heldout_paraphrase_routing_recall": heldout.get("routing_recall", 0.0),
            "direct_baseline_recall": direct.get("mandatory_only_baseline_recall", 0.0),
            "heldout_baseline_recall": heldout.get("mandatory_only_baseline_recall", 0.0),
        },
        "splits": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-modules", type=int, default=8)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = run_benchmark(max_modules=args.max_modules)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
