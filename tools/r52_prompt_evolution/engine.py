"""Deterministic, dependency-free bootstrap for R52 prompt evolution.

This module selects registered prompt modules, compares measured evaluations,
proposes bounded composition changes, and verifies artifacts. It does not call
an LLM or modify its own source code.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Iterable

if __package__:
    from .evidence import (
        CandidateEvidence, CandidateIdentity, VerificationContext,
        verify_candidate_evidence,
    )
else:
    from evidence import (
        CandidateEvidence, CandidateIdentity, VerificationContext,
        verify_candidate_evidence,
    )


@dataclass(frozen=True)
class PromptModule:
    id: str
    title: str
    tags: tuple[str, ...]
    priority: int
    always_include: bool
    instruction: str


@dataclass(frozen=True)
class PromptPlan:
    module_ids: tuple[str, ...]
    instructions: tuple[str, ...]
    matched_tags: tuple[str, ...]


@dataclass(frozen=True)
class Evaluation:
    accuracy: float
    completeness: float
    generalization: float
    reliability: float
    token_cost: int
    candidate: CandidateIdentity | None = field(default=None, kw_only=True)
    evidence: CandidateEvidence | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        for name in ("accuracy", "completeness", "generalization", "reliability"):
            value = getattr(self, name)
            if (type(value) not in (int, float)
                    or not 0.0 <= value <= 1.0 or not math.isfinite(value)):
                raise ValueError(f"{name} must be between 0 and 1")
        if type(self.token_cost) is not int or self.token_cost < 0:
            raise ValueError("token_cost must be a non-negative integer")
        if self.candidate is not None and type(self.candidate) is not CandidateIdentity:
            raise TypeError("candidate must be a CandidateIdentity")
        if self.evidence is not None and type(self.evidence) is not CandidateEvidence:
            raise TypeError("evidence must be a CandidateEvidence reference")

    def metrics(self) -> dict[str, int | float]:
        """The exact measured values that the evidence report must bind."""
        return {name: getattr(self, name) for name in (
            "accuracy", "completeness", "generalization", "reliability", "token_cost",
        )}

    @property
    def quality(self) -> float:
        return (
            0.35 * self.accuracy
            + 0.25 * self.completeness
            + 0.25 * self.generalization
            + 0.15 * self.reliability
        )


@dataclass(frozen=True)
class EvaluationDecision:
    accepted: bool
    baseline_quality: float
    candidate_quality: float
    quality_delta: float
    reason: str


class PromptRegistry:
    def __init__(self, modules: Iterable[PromptModule], registry_id: str = "r52"):
        items = tuple(modules)
        ids = [item.id for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError("prompt module IDs must be unique")
        self.registry_id = registry_id
        self.modules = {item.id: item for item in items}

    @classmethod
    def load(cls, path: str | Path) -> "PromptRegistry":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if raw.get("schema_version") != 1:
            raise ValueError("unsupported prompt registry schema_version")
        modules = [
            PromptModule(
                id=item["id"],
                title=item["title"],
                tags=tuple(item["tags"]),
                priority=int(item["priority"]),
                always_include=bool(item["always_include"]),
                instruction=item["instruction"],
            )
            for item in raw["modules"]
        ]
        return cls(modules, raw["registry_id"])

    def select(self, task: str, max_modules: int = 8) -> PromptPlan:
        if max_modules < 1:
            raise ValueError("max_modules must be positive")

        words = set(re.findall(r"[a-z0-9][a-z0-9_-]*", task.lower()))
        ranked = []
        for module in self.modules.values():
            matched = tuple(tag for tag in module.tags if tag.lower() in words)
            if module.always_include or matched:
                ranked.append((module, matched))
        ranked.sort(key=lambda pair: (
            not pair[0].always_include,
            -len(pair[1]),
            -pair[0].priority,
            pair[0].id,
        ))

        # always_include modules are mandatory; the requested cap applies to
        # optional modules but can never remove mandatory safety/governance.
        mandatory = [
            module for module in self.modules.values() if module.always_include
        ]
        effective_limit = max(max_modules, len(mandatory))
        selected = {module.id: module for module in mandatory}
        selected_matches: dict[str, tuple[str, ...]] = {}
        for module, matched in ranked:
            if module.id in selected:
                selected_matches[module.id] = matched
                continue
            if len(selected) >= effective_limit:
                break
            selected[module.id] = module
            selected_matches[module.id] = matched

        ordered = sorted(selected.values(), key=lambda item: (-item.priority, item.id))
        matched_tags = sorted({
            tag for module_id, tags in selected_matches.items()
            if module_id in selected for tag in tags
        })
        return PromptPlan(
            module_ids=tuple(item.id for item in ordered),
            instructions=tuple(item.instruction for item in ordered),
            matched_tags=tuple(matched_tags),
        )


class PromptEvaluator:
    """Compares outcomes after rechecking candidate-bound evidence.

    The trusted coordinator supplies verification_context independently of the
    candidate. In particular its manifest pin must come from the independent
    verifier, never from the submitted evidence itself. A missing context fails
    closed. Artifact integrity does not establish semantic score correctness.
    """

    def __init__(self, minimum_gain: float = 0.01, regression_tolerance: float = 0.02,
                 max_token_growth: float = 0.10, *,
                 verification_context: VerificationContext | None = None):
        self.minimum_gain = minimum_gain
        self.regression_tolerance = regression_tolerance
        self.max_token_growth = max_token_growth
        self.verification_context = verification_context

    def compare(self, baseline: Evaluation, candidate: Evaluation) -> EvaluationDecision:
        delta = candidate.quality - baseline.quality
        verification = verify_candidate_evidence(
            candidate.evidence, self.verification_context, candidate.candidate,
            candidate.metrics(), baseline.metrics(),
        )
        if not verification.passed:
            reason = ("rejected: candidate evidence verification failed: "
                      + "; ".join(verification.errors))
            accepted = False
        elif any(
            getattr(candidate, metric) < getattr(baseline, metric) - self.regression_tolerance
            for metric in ("accuracy", "completeness", "generalization", "reliability")
        ):
            reason = "rejected: a protected quality metric regressed"
            accepted = False
        elif candidate.token_cost > baseline.token_cost * (1 + self.max_token_growth):
            reason = "rejected: token cost exceeded the allowed growth"
            accepted = False
        elif delta < self.minimum_gain:
            reason = "rejected: improvement did not reach the minimum gain"
            accepted = False
        else:
            reason = "accepted: verified improvement passed quality and cost gates"
            accepted = True
        return EvaluationDecision(accepted, baseline.quality, candidate.quality, delta, reason)


@dataclass(frozen=True)
class EvolutionProposal:
    base_module_ids: tuple[str, ...]
    proposed_module_ids: tuple[str, ...]
    rationale: str


class PromptEvolution:
    """Proposes composition-only changes; it never edits prompts or code."""

    def propose(self, plan: PromptPlan, registry: PromptRegistry,
                additional_module_ids: Iterable[str]) -> EvolutionProposal:
        additions = tuple(dict.fromkeys(additional_module_ids))
        unknown = set(additions) - set(registry.modules)
        if unknown:
            raise ValueError(f"unknown prompt module IDs: {sorted(unknown)}")
        combined = tuple(dict.fromkeys((*plan.module_ids, *additions)))
        return EvolutionProposal(
            base_module_ids=plan.module_ids,
            proposed_module_ids=combined,
            rationale="bounded composition proposal; requires matched-task evaluation",
        )


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    actual_sha256: str
    expected_sha256: str
    tests_passed: bool
    reason: str


def verify_artifact(path: str | Path, expected_sha256: str,
                    test_exit_code: int) -> VerificationResult:
    data = Path(path).read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    tests_passed = test_exit_code == 0
    hash_matches = actual.lower() == expected_sha256.lower()
    passed = hash_matches and tests_passed
    if not hash_matches:
        reason = "rejected: artifact SHA-256 mismatch"
    elif not tests_passed:
        reason = "rejected: test command did not exit successfully"
    else:
        reason = "passed: artifact hash and test exit status verified"
    return VerificationResult(passed, actual, expected_sha256, tests_passed, reason)
