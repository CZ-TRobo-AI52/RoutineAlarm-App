# Candidate-bound evaluator evidence

`PromptEvaluator.compare()` verifies the submitted evidence itself before it
applies the existing quality, regression and cost gates. `Evaluation.verified`
has been removed. The old sixth positional Boolean and `verified=True` keyword
are intentionally rejected instead of being treated as authorization.

## Trust boundary

There are two separate inputs:

* `CandidateEvidence` names the submitted manifest and artifact directory. It
  contains no success flag or trusted hash.
* `VerificationContext` contains expectations supplied by the trusted
  coordinator after an independent verification step: repository, workflow,
  workflow commit, source commit, run ID, run attempt, benchmark ID, candidate
  identity, repository checkout and the approved manifest SHA-256.

The candidate must not choose or replace the context. In particular, do not
compute the context's manifest pin from an untrusted submitted manifest and
then immediately authorize that same submission. Obtain the pin through the
independent verifier's trusted output channel and compare against the
coordinator's current expected run and candidate. The existing separate-job
`evidence.py verify` command reports the manifest digest together with its
verification result; a failed result must never authorize a pin.

Python types and SHA-256 alone do not authenticate a verifier's organizational
identity. A caller that controls both the submitted evidence and the trusted
context controls the trust root. Supplying this context from a trusted source
is an explicit integration responsibility, not an automatically established
property of a dataclass. No signing service or new trust authority is introduced.

## Bound identity and measurements

`CandidateIdentity(candidate_id, content_sha256)` distinguishes variants even
when they have identical scores or originate from the same commit.
`content_sha256` must identify the exact prompt/composition bytes used by the
experiment; the external experiment runner owns their reproducible
serialization. The evaluator checks the same identity in the request, trusted
context and hash-checked report.

The existing schema-1 manifest still binds these four files:

* `benchmark_report.json` in the artifact directory.
* `unit_tests.log` in the artifact directory.
* `tools/r52_prompt_evolution/registry.json` in the repository checkout.
* `tools/r52_prompt_evolution/benchmark_cases.json` in the repository checkout.

An evaluation-capable report additionally contains this record. Values below
are an example of the format, not a measured R52 capability claim:

```json
{
  "benchmark_id": "matched-task-v1",
  "evaluation": {
    "candidate": {
      "candidate_id": "candidate-17",
      "content_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    },
    "metrics": {
      "accuracy": 0.78,
      "completeness": 0.76,
      "generalization": 0.68,
      "reliability": 0.90,
      "token_cost": 1050
    },
    "baseline_metrics": {
      "accuracy": 0.70,
      "completeness": 0.70,
      "generalization": 0.60,
      "reliability": 0.90,
      "token_cost": 1000
    }
  }
}
```

All five candidate measurements and all five baseline measurements must match
the comparison inputs. Booleans are not numbers in this contract. Scores must
be finite and in `[0, 1]`; token cost must be a non-negative integer. The report
cannot substitute another candidate, cheaper token cost or a weaker baseline.
An ordinary routing-only report lacks this record and is rejected as candidate
evaluation evidence, while remaining valid for routing-artifact verification.

## API migration

The first five `Evaluation` arguments and evaluator quality/cost thresholds
retain their meanings. Candidate identity and evidence are keyword-only.

```python
from tools.r52_prompt_evolution.engine import Evaluation, PromptEvaluator
from tools.r52_prompt_evolution.evidence import (
    CandidateEvidence, CandidateIdentity, VerificationContext,
)

# These expected_* values and the approved digest are supplied by the trusted
# coordinator/independent verifier, not by the candidate's report or manifest.
identity = CandidateIdentity(expected_candidate_id, expected_content_sha256)
context = VerificationContext(
    repo_root=trusted_checkout,
    repository=expected_repository,
    workflow=expected_workflow,
    workflow_commit_sha=expected_workflow_sha,
    source_head_sha=expected_source_sha,
    workflow_run_id=expected_run_id,
    workflow_run_attempt=expected_run_attempt,
    benchmark_id=expected_benchmark_id,
    candidate=identity,
    manifest_sha256=independently_approved_manifest_sha256,
)
baseline = Evaluation(**measured_baseline)
candidate = Evaluation(
    **measured_candidate,
    candidate=identity,
    evidence=CandidateEvidence(
        manifest_path=downloaded_artifacts / "manifest.json",
        artifact_dir=downloaded_artifacts,
    ),
)
decision = PromptEvaluator(verification_context=context).compare(
    baseline, candidate,
)
```

A missing context, missing evidence or invalid binding yields a rejected
decision with a reason. Invalid API types fail at construction. There is no
fallback to the old Boolean. Evidence is re-read and re-hashed on every
comparison; a previously successful check is not reused after file mutation.
Manifest and report contents are parsed from the same bytes whose hashes were
checked. Missing or malformed files and paths escaping their declared roots
fail closed. The verifier accepts only regular files, each at most 16 MiB;
named pipes, devices and oversized files are rejected. The read uses the opened
file descriptor to check its type and size, and also bounds the bytes read if
the file grows. This keeps submitted evidence from blocking on a pipe or
causing an unbounded allocation. On POSIX, the open itself is nonblocking.

Freshness is relative to the coordinator's explicit source commit, workflow
commit, run ID and run attempt. The caller must refresh that expected context
for a new run. No arbitrary time-to-live or implicit claim that a historical
run is still current is introduced.

## Scope and validation

The router, benchmark data, registry, workflow and Android runtime are
unchanged. The regression fixtures use synthetic local evidence and a
test-owned pin to exercise the boundary; they do not establish independently
measured model quality. Run the package's existing checks:

```bash
python -m compileall -q tools/r52_prompt_evolution
python -m unittest discover -s tools/r52_prompt_evolution -v
```

Artifact integrity and exact binding are necessary for the decision, but are
not proof that an external benchmark's labels, measurements or quality claims
are correct. No merge, automatic promotion or deployment is implemented here.
