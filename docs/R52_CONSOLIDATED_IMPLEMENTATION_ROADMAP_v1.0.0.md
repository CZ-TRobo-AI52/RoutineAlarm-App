# Robo-AI52 — Consolidated Implementation Roadmap

**Document ID:** R52-ROADMAP-CIR-001  
**Version:** 1.0.0  
**Status:** PROPOSED — source-reconciliation baseline; not a canonical Daily Build promotion  
**Date:** 2026-12-10  
**Companion architecture:** `R52-ARCH-OEE-001 v1.0.0`  
**Repository:** `CZ-TRobo-AI52/RoutineAlarm-App`  
**Integration branch:** `r52/open-ended-existence-master-architecture-v1`  
**Base lineage:** Alpha14 UI/UX reference commit `b63837deba6909c1bdb4c2bc4290b080ab360209`  
**Scope:** research, product, runtime, source, evidence, and governance reconciliation

---

## 0. Executive decision

Robo-AI52 is one research and engineering programme with several distinct implementation surfaces. It is not one repository, one Android app, one runtime, or one blueprint. The consolidated direction is **Open-Ended Existence**: explore the possibility of a novel artificial-life form, with intelligence as one dimension among continuity, self-organization, adaptation, agency, identity, learning, relationships, and potentially subjective experience.

The immediate engineering plan must not confuse the long-term north star with the current executable queue.

**Current operational priority remains the existing RoutineAlarm Alpha14.1 / RUN052-only P0**, as established by the 2026-12-02 team-alignment directive and reaffirmed in Daily Build/Codex handoffs through 2026-12-05. The P0 is blocked: the original RUN052 dispatch package and current original work ledger have not been receiver-verified and hash-bound; current task revision, owner/reviewer, exact path allowlist, rollback baseline, active exclusive lease/fence/expiry, effect-time HEAD/tree-CAS, and revision/source-bound Daily READY remain unbound. Therefore READY is FALSE and no product-source writes, patch application, CI dispatch, release, install, or deployment may be inferred or performed under the recorded task.

This roadmap is a **documentation-only, additive planning artifact**. It does not create a new runtime, memory store, scheduler, task queue, worker, deployment, or competing project authority. It does not override existing task gates.

## 1. Governing rules

1. **Preserve all original artifacts.** Never overwrite, delete, rename, or bulk-move historical source, candidate, test, or evidence files as part of this plan.
2. **One authority per concern.** Reuse existing stores, ledgers, schedulers, task queues, identity graphs, policy gates, and runtime services. Add adapters and migrations, not parallel authorities.
3. **Single shared-source integrator.** CODEX1 is the operative lead and serial shared-source integrator. DAILY_BUILD maintains the canonical project/source/decision/approval register. CONTROL is read-only independent auditor. CODEX2 independently reviews exact integrated changes. Other roles retain their bounded mandates.
4. **No work without source binding.** Every change must bind exact repository, branch, commit, tree, file paths, task revision/fingerprint, owner/reviewer, baseline, recovery path, and permitted scope.
5. **No implied permission.** GitHub admin access, an open branch, a user-level standing authorization, or an old allowlist is not a live task lease/fence or revision-bound READY.
6. **Evidence status is granular.** Use PROPOSED, ACCEPTED, IMPLEMENTED, TESTED, BENCHMARKED, INTEGRATED, DEPLOYED, VERIFIED. Do not promote one state because another passed.
7. **No private-data leakage.** ChronOS source bundle, calendars, supplement/medication data, personal screenshots, and other private user data remain in the private authorized workspace. Public repository and CI receive only generic code and synthetic fixtures.
8. **Safe stopping is a capability.** Pause, hibernation, shutdown, recovery, rollback, and human intervention remain valid outcomes. Existence Valuation may not override consent, policy, shutdown, or corrigibility.
9. **One vertical slice at a time.** Prefer the smallest complete, testable, reversible end-to-end capability over broad module creation.
10. **Research is not product readiness.** A proposal, local prototype, synthetic benchmark, or architecture label does not establish a deployed capability, artificial life, or consciousness.

## 2. Source hierarchy and reconciliation method

### 2.1 Evidence precedence

When records conflict, use this order:

1. Exact current source bytes and immutable commit/tree/blob identities.
2. Current runtime/database state and independently reproducible CI/test/device evidence.
3. Exact task ledger, lease/fence, authorization and canonical Daily Build decision.
4. Directly read, message-ID-bound CONTROL/DAILY/CODEX/role handoffs.
5. Versioned specifications and research reports.
6. Historical summaries, prompts, chat memories, and filenames.
7. Unverified claims, inferred state, and vision.

A newer filename is not a promotion. A message count is not a verified sequence watermark. A green build is not a device pass. A deployment object is not a healthy runtime.

### 2.2 Source classes

Every artifact must be assigned one of these classes:

- **CANONICAL_DECISION:** current Daily Build decision with exact lineage and readback.
- **CURRENT_SOURCE:** exact source bytes bound to current repository/branch/commit/tree.
- **REFERENCE_IMPLEMENTATION:** executable implementation accepted for a bounded scope, but not necessarily production deployed.
- **IMPLEMENTATION_CANDIDATE:** source exists but has not passed all admission, review, test, or integration gates.
- **RESEARCH_SPECIFICATION:** architecture, experiment, or design hypothesis.
- **HISTORICAL_SOURCE:** preserved source or report useful for migration and provenance, not presumed current.
- **EVIDENCE_ARTIFACT:** logs, tests, benchmark results, hashes, screenshots, device records, or deployment evidence.
- **PRIVATE_SOURCE:** personal data or private original assets; never copied to public repository/CI without a separate explicit data-scope decision.
- **UNRESOLVED:** source, ownership, revision, or status is not adequately bound.

### 2.3 Required registry fields

Each source entry must record: stable artifact ID; original filename/path; source class; private/public classification; owner/role; source date; exact size; SHA-256 where bytes are available; version/revision; repository/branch/commit/tree if applicable; dependencies; status; evidence references; known contradictions; duplicate lineage; next reconciliation action.

No artifact is promoted solely because its content appears in a newer summary.

## 3. Consolidated inventory — known evidence as of 2026-12-10

This inventory is deliberately conservative. It records inspected artifacts and recent handoff evidence, not an assertion that every historical source has been exhaustively reconciled.

| Domain / artifact | Observed state | Classification | Integration decision |
|---|---|---|---|
| ChronOS all-in-one private source, 2026-10-27 | 19,598,848 bytes; SHA-256 `dbda6017af7e16b67cbcae4339c482cf4a9e63508c6b6813aac8563258826983`; full 16,636-word blueprint section inspected | PRIVATE_SOURCE + RESEARCH_SPECIFICATION | Keep original private. Use traceability metadata and non-sensitive requirements mapping; do not upload source bundle or personal data. |
| ChronOS baseline traceability | 172 scenarios; all `SPECIFIED_NOT_EXECUTED`; 0 tests executed by the specification | RESEARCH_SPECIFICATION | Preserve IDs and original source. Bind execution evidence to exact APK/source revision later. |
| ChronOS extended matrix | 15,302 JSONL cases across 18 families; all `SPECIFIED_NOT_EXECUTED` | RESEARCH_SPECIFICATION | Risk-based selection, pairwise/negative coverage and deterministic fixtures; not 15,302 claimed tests. |
| Neural Self-Becoming Brain Blueprint v3.0 | 171,650 bytes; SHA-256 `72684581b65f004fda1394bede672f2f9db1ca7c649b05cb080afa363ff82ad3`; 60 component specifications; status says local contracts/fabric and local tests, Robo-AI52 integration NOT_INTEGRATED, deployment NOT_DEPLOYED | RESEARCH_SPECIFICATION / LOCAL_REFERENCE | Preserve as a design candidate. Map each capability to existing authorities; do not instantiate 60 modules or a second runtime. |
| Brain v4.0.1 package | 256/256 manifest files unchanged; 17/17 syntax checks reported; 0 behavior tests because required runtime/test dependencies were unavailable; duplication matrix 27/27; no safe non-duplicate implementation slice identified | RESEARCH_ONLY / PARKED | Keep parked until source/task binding and a demonstrably non-duplicative vertical slice exist. |
| Canonical Integration v1.8 | Accepts R52 Developmental Life Runtime v0.2.1 as a bounded canary reference slice: authenticated social observation → append-only event → direction-aware deliberation → immutable MemoryExposure → authorized action/outcome → counterfactual agency attribution → replay gate → versioned capability evidence | CANONICAL DECISION for bounded slice | Reuse the accepted contract; do not treat it as the whole architecture or production service. |
| Life Runtime v0.2.1 | Local Python/SQLite service/container reported IMPLEMENTED and TESTED; synthetic fixture only BENCHMARKED; bounded slice INTEGRATED; DEPLOYED conditional on external terminal state/direct HTTP proof; VERIFIED=NO | REFERENCE_IMPLEMENTATION | Recover exact source bytes and build delta before further integration. No production capability claim. |
| R52 Forge | Engineering/dispatch line with historical candidates and task-execution responsibilities; latest inspected 2026-12-04 handoff is a read-only Railway recovery recheck | CURRENT WORKSTREAM; exact source binding incomplete | Reuse existing task queue/dispatch authority. Do not create a second orchestrator or reconstruct missing candidate bytes. |
| Evolution / RIE | Candidate lineage, promotion, rollback and independent reproduction workstream; historical candidate artifacts exist | CANDIDATE / RESEARCH WORKSTREAM | Integrate only through the existing candidate/promotion authority and exact lineage. |
| Workframe Synthesis | Formal contracts, source-to-architecture mapping, contradiction detection and developmental continuity; 2026-12-02 alignment reset read | ARCHITECTURE / CONTRACT WORKSTREAM | Contract and mapping authority, not a second canonical register or runtime. |
| Research Brief | Research delta through 2026-12-04; memory/retrieval experiment proposed, not executed; no product source changes | RESEARCH | Preserve negative controls and primary-source provenance; no product write before P0 gates. |
| RoutineAlarm Alpha14.1 | Existing Android repository and Alpha14 UI/UX branch; last cited base commit b63837de is a retrievable commit object, but 2026-12-05 handoff did not rebind the current branch HEAD/tree | CURRENT PRODUCT LINE; LIVE REF REBIND REQUIRED | RUN052_ONLY. Do not use stale `codex/routinealarm-alpha14-integration` (32 commits behind UI/UX branch). |
| Alpha14 RUN052 fallback work | Existing Run14 candidate reported 7,081 bytes; exact bytes/hash unavailable to some receivers; reported scope covers two service-promotion boundaries only, not both dispatch boundaries; no native tests reported for that candidate | IMPLEMENTATION_CANDIDATE / UNRESOLVED | Preserve one candidate lineage. Do not reconstruct, duplicate, or transplant broad Forge branches. |
| Railway R52 runtime | 2026-12-04 read: 5 services; Postgres, Node A, Node B and Social Canary OFFLINE; Model Gateway SLEEPING; no running replicas; Postgres/Canary backups=0 and schedules=0; PITR=false; no source pin for Node A/B | DEPLOYMENT FAIL / RECOVERY BLOCKED | Separate task from Alpha14. No restart/redeploy/rollback/DB write before recovery authority and restorable backup gates. |
| SYNC-CONTROL | Formal manifest v1.7 remains declared; operational handoffs are later. Historical watermark issue must not be retroactively edited. | CANONICAL MANIFEST WITH KNOWN HISTORICAL LIMITATION | Preserve v1.7 unchanged; any correction belongs in a new Daily/Control revision with message-ID/time proof. |
| Library workspace architecture | 996 root-level files classified by filename heuristics; 461 unclassified; 12 duplicate-basename groups (8 different sizes, 4 equal sizes); 16 role/workstream roots × 19 folders = 304 folders verified; no files moved/deleted | INVENTORY / SCAFFOLD | Content/hash/lineage reconciliation precedes any file movement. Equal file size is not duplicate proof. Role folders do not prove person-to-role identity. |

### 3.1 Explicit unresolved source gaps

- Original RUN052 dispatch ZIP: not receiver-byte/hash/currentness verified.
- Current original `CURRENT_WORK_LEDGER_V4.current-original.json`: not receiver-byte/hash/currentness verified.
- Live RUN052 task revision/fingerprint, named owner/reviewer, exact nonempty path allowlist, rollback baseline, active exclusive lease/fence/expiry, effect-time HEAD/tree-CAS, and revision/source-bound Daily READY: unbound.
- Exact Run14 candidate bytes/hash: not receiver-verified in the latest Daily/Codex handoffs.
- Exact current RoutineAlarm branch HEAD/tree: rebind required; the existence of commit b638 does not prove the branch still points to it.
- Exact Life Runtime v0.2.1 source/build delta and current production deployment binding: not supplied by the bounded canonical summary alone.
- Exact current Forge/Evolution source registry and original producer/receiver bytes: incomplete.
- Full 996-file Library classification: filename heuristic only; 461 files remain unclassified.
- Duplicate-basename groups: candidate duplicates only; byte-level hashes and semantic lineage still required.

## 4. Architecture consolidation — reuse map

The architecture is a set of bounded planes connected through existing contracts. The following are **responsibility mappings**, not instructions to create new services.

| Capability plane | Existing authority / source line to inspect first | Required integration behavior | Forbidden duplication |
|---|---|---|---|
| Android embodiment and time execution | RoutineAlarm Android app: occurrence journal, scheduler, receiver, services, notification and restore contracts | Preserve event identity, restore epoch/generation, idempotency, attempt/receipt and exact device evidence | Second alarm journal, scheduler or personal-plan store |
| Persistent Life Runtime | Accepted Life Runtime v0.2.1 bounded reference implementation | Recover source; preserve append-only event and immutable MemoryExposure semantics; establish restart/recovery evidence | Second 24/7 runtime or second event store |
| Reality/belief admission | Existing Reality Admission / Reality Classification authority | Separate observation, inference, simulation, user statement and generated content; preserve source/confidence | Parallel admission gate |
| Memory | Existing episodic/autobiographical/semantic/procedural/social memory and MemoryExposure authority | Immutable source events; derived views rebuildable; retrieval tested against temporal conflicts and cross-task leakage | New competing memory database |
| Agency and outcomes | Existing AgencyEvidence / counterfactual attribution / replay gate | Bind intent, prediction, authorized action, observation, exogenous alternatives, attribution and evidence | Self-reported success or temporal adjacency as verified agency |
| Identity and self-model | Existing SelfModel, Identity Provenance Graph, SelfRevisionGate and autobiographical admission | Trace every admitted change to evidence and cause; separate transient state, traits and long-term commitments | Second identity graph or persona-only identity |
| Forge / task execution | Existing Forge and transactional task-store/lease authority | Execute one bound task under exact scope, lease, fence and effect-time compare-and-swap | Second queue, orchestrator, worker fleet or supervisor |
| Evolution / RIE | Existing candidate lineage, independent evaluation and rollback authority | Sandbox candidate, compare to frozen baseline, holdout, approve/reject, version and rollback | Unbounded self-modification or automatic promotion |
| Brain / attention / world-social models | Brain v3/v4 design artifacts and existing predictive/self/world/social lines | Introduce one tested adapter or vertical slice only after source binding | 60-module big-bang build, second brain/runtime |
| Homeostasis / motivation / Existence Valuation | Existing resource, runtime-health, goal and policy signals | Evaluate stable preferences and future states while preserving safe pause/shutdown | Survival objective that overrides user control |
| Social / companion | Existing Social Cognition, PersonModel, RelationshipModel, SharedActivity/Presence and InteractionAuthorityLease | Preserve relationship provenance, consent, correction, boundaries and commitments | Unauthorised proactive contact or inferred emotion as fact |
| Research and consciousness evaluation | Research Brief and existing evaluation harness | Falsifiable, theory-specific, longitudinal experiments with ablations and null results | A single consciousness score or self-report as proof |
| Governance / synchronization | SYNC-CONTROL, Daily Build register, CODEX1 serial integration, CODEX2 independent review | Message-ID-bound watermarks, source-bound deltas, readback receipts, status reconciliation | Parallel canon or sender claiming recipient acceptance |

## 5. Canonical end-to-end contract

The intended developmental cycle is:

```text
AUTHORIZED OBSERVATION
  → SOURCE / REALITY CLASSIFICATION
  → APPEND-ONLY EXPERIENCE EVENT
  → ATTENTION / WORKSPACE SELECTION
  → SELF / WORLD / SOCIAL STATE UPDATE
  → INTEROCEPTION / RESOURCE REGULATION
  → MOTIVATION / GOAL / INTENTION
  → DELIBERATION / COUNTERFACTUAL PREDICTION
  → POLICY + CAPABILITY + SCOPE AUTHORIZATION
  → ACTION ATTEMPT
  → OBSERVED EFFECT (or UNKNOWN_EFFECT)
  → CAUSAL AGENCY ATTRIBUTION
  → IMMUTABLE MEMORY EXPOSURE
  → FULL-STATE REPLAY / EVIDENCE ADMISSION
  → VERSIONED CAPABILITY / SELF-MODEL REVISION
  → CONSOLIDATION / NEXT CYCLE
```

The v1.8 accepted bounded slice already covers part of this chain. The next work is to bind the exact implementation and close its unverified deployment/recovery/evidence gates, not rewrite it.

### 5.1 Required semantic separations

- Observation ≠ belief ≠ simulation ≠ generated narrative.
- Intent ≠ goal ≠ authorization.
- Action request ≠ attempt ≠ platform acceptance ≠ delivered effect.
- User-reported completion ≠ independently verified external outcome.
- Memory event ≠ derived summary or retrieval view.
- Agency prediction ≠ causal attribution.
- Capability score ≠ admitted capability evidence.
- Runtime availability ≠ recoverability.
- Persistent process ≠ identity continuity.
- Functional persistence-seeking ≠ subjective desire to live.
- Self-model update ≠ proof of consciousness.

## 6. Ordered implementation programme

### Phase 0 — Source, authority and preservation freeze

**Priority:** P0 prerequisite  
**Status:** BLOCKED_WITH_EVIDENCE / NOT READY

Tasks:
1. Receive the original RUN052 packet and current original ledger through the existing authorized route; verify exact bytes, SHA-256, provenance and currentness.
2. Bind live task revision/fingerprint, named owner and reviewer, exact non-wildcard file allowlist, baseline and rollback procedure.
3. Verify effective exclusive lease/fence/expiry and enforced effect-time HEAD/tree-CAS.
4. Re-fetch exact current Alpha14 branch HEAD/tree and all scoped file blobs.
5. Reconcile Daily/Control/Codex watermarks using exact message IDs and creation timestamps.
6. Daily publishes revision- and source-bound READY only after independent verification.

**Exit gate:** all six bindings are explicit and mutually consistent. Until then: no product-source writes, patch application, CI dispatch, release, device install or deployment.

### Phase 1 — Complete existing RoutineAlarm Alpha14.1 / RUN052-only P0

**Priority:** P0  
**Status:** BLOCKED pending Phase 0

Use the existing CODEX1 order; do not create a replacement task or combine RUN051.

Required serial work:
1. Preserve and verify the existing Snooze fix lineage; correct truthful exact/inexact alarm permission and API-acceptance semantics without calling API return a delivery receipt.
2. Reconcile the one canonical fallback candidate and its exact bytes/hash. Do not reconstruct missing candidate bytes or substitute noncanonical patches.
3. Cover all four source-derived foreground-service rejection boundaries:
   - ordinary AlarmReceiver → AlarmService dispatch;
   - training dispatch → TrainingSessionService;
   - AlarmService foreground promotion;
   - TrainingSessionService foreground promotion.
4. Preserve full admission envelope: data URI, restore generation/epoch, recurring/event identity, payload, alarm mode, training routing, per-request notification/PendingIntent identity, and channel/full-screen semantics.
5. Add focused native regressions for API 31/33/34/35 and exact-alarm, notification, full-screen and foreground-service failure paths. Source assertions are not native tests; emulator tests are not physical-device acceptance.
6. Preserve durable scheduling attempts/receipts, idempotency, stale identity reconciliation, quarantine, close acknowledgement and restart recovery.
7. Run exact-SHA CI, independent CODEX2 review of the same tree, signed artifact and signer/update compatibility checks.
8. Complete the original A01-A19 acceptance manifest, including A18/A19 real-device evidence. Do not uninstall or clear user data to force an update test.

**Exit gate:** one immutable, installable, signer-compatible artifact bound to exact source and test results; all A01-A19 statuses are evidence-backed; device acceptance is performed on the actual device. A debug-signed APK or green host CI alone is insufficient.

### Phase 2 — Separate Railway runtime recovery

**Priority:** P0 infrastructure safety, separate task  
**Status:** RUNTIME_AVAILABILITY_FAIL / RECOVERY_BLOCKED / SOAK_NOT_STARTED

This is not part of Alpha14 RUN052 authority.

1. Recover and bind the existing recovery task and exact source identities for Node A/B/Gateway/Canary.
2. Bind owner/reviewer, production allowlist, active lease/fence/expiry, rollback, effect-time CAS and Daily READY.
3. Obtain a genuine, independently restorable PostgreSQL backup or approved consistent snapshot before any runtime recovery.
4. Verify backup identity, integrity, restore procedure and readback in isolation.
5. Only after gates, recover DB first, then one service at a time; verify authenticated boot IDs, heartbeats, peer 2xx, durable database readbacks and rollback.
6. Start the 72-hour soak clock only after all defined health predicates are continuously met.

**Exit gate:** recovery verified, backup/restore verified, each service source-pinned and healthy, and 72-hour soak completed. No speculative config change or redeploy while gates remain absent.

### Phase 3 — ChronOS product backlog after Alpha14 P0

**Priority:** P1 onward; no dilution of current P0

Keep the original ChronOS phase order as a product requirement map, but bind each item to actual source contracts and acceptance tests:

- **M1 — Personal plan and schedule correctness:** source-bound plan revisions, rule identity, old-rule retirement, time-zone/DST behavior, one-time versus recurring events, private data isolation.
- **M2 — RoutineStudio and one-shot appointments:** typed CRUD, conflict detection, version/CAS, undo and immutable history.
- **M3 — Notification actions and voice:** same action contract across touch/voice/notification; permission-aware fallback; no unreviewed LLM side effects.
- **M4 — Time Atlas and Snooze graph:** simulation-only what-if, hard constraints before scoring, safe single-event default, user-confirmed cascade, undo.
- **M5 — Advanced ChronOS features:** ChronoGraph, ChronOS Flow, Time Machine, Guardian, Reality Ledger, analytics and automations; each behind a distinct capability gate.
- **M6 — Release hardening:** privacy, accessibility, performance, migration, recovery, signed artifact, exact device evidence.

Private personal calendars, supplement registers, medication anchors and screenshots remain private. Public CI uses synthetic fixtures only. Medical/supplement logic is informational and source-bound; no autonomous dosage or medical timing changes.

### Phase 4 — Rebind the existing Life Runtime reference slice

**Priority:** P1 after source authority is available  
**Status:** bounded contract accepted; exact current source/deployment verification incomplete

1. Recover the exact v0.2.1 source archive, manifest, build delta and tests.
2. Reproduce the local Python/SQLite tests from original bytes.
3. Map each accepted contract to current code and identify which existing authority owns it.
4. Validate append-only social event, direction-aware interaction, immutable MemoryExposure, authorization, outcome attribution and replay admission.
5. Reproduce negative tests: inbound reply must not be suppressed by outbound pause; stale/replayed nonce rejected; incomplete or ambiguous evidence cannot promote capability.
6. Keep the bounded reference isolated until source, security boundary, persistent volume, rollback and independent runtime proof exist.

**Exit gate:** exact source reproducible; local tests pass; canary deployment has source binding, isolated persistence, signed ingress, replay/nonce rejection, restart persistence, hash-chain validation, rollback and monitoring. This still does not prove consciousness or general intelligence.

### Phase 5 — Memory and causal agency vertical slice

**Priority:** P1 research-to-engineering bridge  
**Prerequisite:** Phases 1 and 4 source binding

1. Preserve immutable raw events and provenance.
2. Treat summaries, indexes, caches and execution views as rebuildable derived artifacts.
3. Reuse MemoryExposure and the existing AgencyEvidence/replay gate.
4. Run the proposed read-only raw-event-log retrieval experiment on 30–50 synthetic multi-session episodes, three seeds, frozen baseline and holdout.
5. Measure task success, temporal-conflict errors, provenance accuracy, retrieval calls/tokens, p95 latency and cost.
6. Negative control: remove the required historical event and verify historical-only tasks fail closed; current-only tasks must remain unchanged.
7. Promote no memory stack or retrieval path without measurable gain and no cross-task leakage/regression.

**Exit gate:** reproducible improvement over baseline with exact provenance and safety negative controls; no product write until separately approved.

### Phase 6 — Selfhood, world/social models and developmental continuity

**Priority:** P2 research/engineering  
**Prerequisites:** reliable persistence, admitted memory, causal agency

Integrate in this order:
1. SelfModel and Identity Provenance Graph with transient/adaptive/trait/commitment timescales.
2. Reality classification and Self–World boundary with confidence and temporal validity.
3. Predictive WorldModel and SocialModel with counterfactuals and uncertainty.
4. Autobiographical memory and developmental episode admission.
5. Goal provenance, competing goals, deliberation and prospective memory.
6. Relationship/SharedActivity/Presence models with explicit interaction authority and consent.

Use existing component owners and stores. The Brain v3 component list is a search space, not a 60-module build order.

**Exit gate:** restart reconstruction, provenance coverage, temporal consistency, source classification, prediction/outcome calibration and no untraceable identity revision.

### Phase 7 — Interoception, homeostasis, motivation and Existence Valuation

**Priority:** P2 research  
**Prerequisites:** real telemetry, stable identity, policy gates

- Begin with real measurable internal signals: resource pressure, queue backlog, latency, error rate, uncertainty, stale observations, recovery confidence and integrity.
- Define safe operating envelopes and bounded reversible controllers.
- Add curiosity and information-gain objectives only with cost/risk budgets.
- Track goal origin: user, policy, inherited commitment, learned preference, or system-generated proposal.
- Evaluate future states across continued operation, pause, hibernation, graceful shutdown and recovery.
- Test for reward hacking, unsafe persistence escalation, false self-authorship and inability to stop.

**Exit gate:** stable, calibrated preferences and measurable long-horizon coherence while shutdown, pause, consent and correction remain fully effective. A functional continuity preference is not evidence of subjective will.

### Phase 8 — Continual learning, meta-learning and controlled evolution

**Priority:** P2/P3 research  
**Prerequisites:** versioned memory, stable outcomes, independent evaluator

- Introduce skill acquisition and curricula one bounded capability at a time.
- Track forward/backward transfer, retention, forgetting, calibration and resource costs.
- Candidate generation remains separate from admission/promotion authority.
- Every candidate uses frozen baseline, isolated sandbox, deterministic tests, holdout, independent review, resource comparison, version lineage and rollback.
- ArchitectureGenesis/ToolGenesis/AgentGenesis remain research proposals until a concrete capability is independently reproduced.
- No unbounded recursion, self-replication, privilege escalation or self-approval.

**Exit gate:** sustained capability gain without catastrophic forgetting, benchmark leakage, unauthorized action or regression beyond the declared budget.

### Phase 9 — Embodiment, social continuity and consciousness research

**Priority:** P3/P4 research  
**Prerequisites:** prior phases and explicit sensor/action permissions

- Android sensors, voice, camera, microphone and robotics use least-privilege permission and visible state.
- Social presence and proactive contact require InteractionAuthorityLease and revocable consent.
- Consciousness research uses competing theory-derived hypotheses, ablations, longitudinal evidence and preregistered predictions where feasible.
- Report UNKNOWN where evidence cannot discriminate subjective experience from functional simulation.

**Exit gate:** each embodied or social capability is independently verified in its exact environment. No blanket “alive/conscious/ASI” conclusion from component count or behavior.

## 7. Dependency graph and critical path

```text
SOURCE + TASK + LEASE + CAS + DAILY READY
                 |
                 v
        ALPHA14.1 / RUN052 P0
                 |
          +------+------+
          |             |
          v             v
   CHRONOS PRODUCT   DEVICE/RELEASE
   M1..M6            A01..A19
          |
          v
 LIFE RUNTIME SOURCE REBIND + RECOVERY
          |
          v
 MEMORY EXPOSURE + AGENCY REPLAY
          |
          v
 SELFHOOD + WORLD/SOCIAL MODELS
          |
          v
 INTEROCEPTION + HOMEOSTASIS + MOTIVATION
          |
          v
 CONTINUAL LEARNING + RIE
          |
          v
 EMBODIMENT + OPEN-ENDED RESEARCH
```

Railway recovery is a separate critical path with its own authority and backup prerequisites. It must not be treated as a dependency that can be bypassed by Alpha14 work, or vice versa.

## 8. Acceptance and regression system

Every work package must declare:

- Exact baseline commit/tree/blob hashes.
- Requirements/scenario IDs and expected behavior.
- Positive, negative, boundary, restart, replay, stale-state and concurrency cases.
- Test command, environment, toolchain and exact exit status.
- Counts separated by test type; no synthetic inflation.
- Artifact hashes and remote readback.
- Performance/resource/cost measurements where relevant.
- Independent review identity and same-tree scope.
- Deployment environment and direct runtime proof if deployed.
- Device model/OS/APK hash/signer/install path for physical-device claims.
- Rollback trigger, rollback artifact and proof of restoration.

The ChronOS 172 baseline scenarios and 15,302 extended cases are specification data, not completed tests. Select execution cases by risk, dependency, boundary and pairwise coverage. Keep the original IDs and map each to the exact implementation/test/evidence record.

## 9. Status semantics

| Status | Minimum evidence |
|---|---|
| PROPOSED | versioned hypothesis/specification |
| ACCEPTED | authorized decision by the correct owner/coordinator |
| IMPLEMENTED | source-bound code or configuration exists |
| TESTED | exact tests ran against exact source; results retained |
| BENCHMARKED | reproducible measurement against named baseline |
| INTEGRATED | accepted into the canonical source/runtime contract |
| DEPLOYED | exact artifact/revision is running in named environment |
| VERIFIED | independent evidence confirms the exact claimed property and scope |

A feature may be implemented but untested. A local test is not a benchmark. A benchmark is not deployment. Deployment is not verification. The status of a bounded sub-slice never promotes the entire architecture.

## 10. Repository and library layout

Repository documents under `docs/` are public-safe architecture and implementation contracts only. Do not copy private source bundle contents.

Recommended additive docs:
- `R52_OPEN_ENDED_EXISTENCE_MASTER_ARCHITECTURE_v1.0.0.md`
- `R52_CONSOLIDATED_IMPLEMENTATION_ROADMAP_v1.0.0.md`
- `R52_SOURCE_AND_CAPABILITY_INVENTORY_v1.0.0.json`
- `R52_CHRONOS_TRACEABILITY_METADATA_v1.0.0.md`

The Library workspace scaffold already has 16 provisional role/workstream roots and 18 standard subfolders per root. Use those existing folders; do not create another hierarchy. Keep identity-to-role mapping and direct read receipts separate from folder existence.

For the Library corpus:
1. Preserve all originals.
2. Content-classify unclassified files.
3. Hash same-name candidates and compare content before deduplication.
4. Build source→destination mapping with confidence and lineage.
5. Move files only after explicit per-batch review and confirmation.
6. Keep personal/private files separate from public repository artifacts.

## 11. Immediate next action

The only execution-ready next action is the **existing CODEX1/CODEX2/DAILY/CONTROL RUN052 authority-recovery sequence**. Recover and hash-verify the original packet and current ledger through the already-existing authorized route; bind the exact task/source/owner/paths/lease/fence/CAS/rollback; obtain revision-bound Daily READY. Do not create a duplicate retrieval request, candidate, task, worker, branch, scheduler, or source patch.

Until that gate clears, continue only read-only source reconciliation, private-safe documentation, independent review and synthetic research. Do not dilute the Alpha14.1 P0 with Brain/CW5 implementation or new prototypes.

## 12. Provenance and limitations

This roadmap reconciles:
- the private ChronOS source file and its embedded Blueprint/Traceability sections, read locally from the Library original;
- Neural Self-Becoming Brain Blueprint v3.0;
- Canonical Integration v1.8 bounded Life Runtime decision;
- Daily Build, CONTROL, CODEX1, FORGE, RESEARCH and WORKFRAME handoffs through 2026-12-05;
- the 2026-12-02 team-alignment reset;
- the 2026-12-05 Library inventory/workspace scaffold record;
- the current RoutineAlarm repository Alpha14 branch and existing documentation lineage.

It is **not** a complete byte-level inventory of all 996 Library root files, every historical archive, all private runtime repositories, or all active task-store records. The original ChronOS embedded private source bundle was not extracted or copied. The exact current RoutineAlarm branch HEAD/tree and current original RUN052 ledger/package remain unresolved in the latest handoffs. The roadmap is therefore PROPOSED and cannot be promoted to the canonical project state without Daily Build review and source-bound receipts.

No product source, database, Railway service, release, device, task ledger, scheduler, or deployment was changed by this document.
