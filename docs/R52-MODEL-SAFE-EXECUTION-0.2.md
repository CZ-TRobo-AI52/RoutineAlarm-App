# R52 model reasoning and safe execution 0.2

## Model-backed planning
- OpenAiResponsesReasoningAdapter calls the OpenAI Responses API through an injectable transport.
- Plans are constrained by JSON Schema and decoded into typed R52PlanStep values.
- Model ID and reasoning effort are explicit constructor inputs.
- The mobile app must never contain a permanent provider API key. R52ModelCredentialProvider must return a short-lived, scoped credential issued by an authenticated backend.
- The synchronous transport must run on a background worker, never on the Android main thread.
- Refusals, incomplete responses, HTTP errors, malformed output, and empty plans fail closed.
- The INTERNET permission is declared; no live provider call is possible until a secure credential provider and runtime composition are configured.

## Tool execution
- The model can refer only to registered tool IDs supplied to its planner.
- R52SafeToolExecutor enforces a closed-world allowlist, per-run execution budget, argument bounds, risk class, and explicit human approval.
- External side effects and privileged actions are disabled by default.
- No shell, arbitrary code execution, arbitrary URL fetch, dynamic class loading, or unrestricted filesystem access is exposed.
- Every tool handler must independently validate its domain arguments and side effects.

## Experiments
- R52ExperimentRunner compares a baseline with an isolated candidate measurement.
- A candidate is rejected and rolled back unless it demonstrates a minimum gain, has BENCHMARKED or VERIFIED evidence, has zero protected regressions, and stays within duration and memory budgets.
- Actual process/container isolation is supplied by the R52ExperimentSandbox implementation; this interface alone is not a sandbox and must not be presented as one.

## Integration still required
1. Implement authenticated backend token issuance and the app-side credential provider.
2. Configure the chosen model ID in a managed runtime configuration.
3. Register only safe, concrete application tools and inject the same registry into planner and executor.
4. Provide a real isolated experiment sandbox with process/resource boundaries and rollback.
5. Wire the adapter, tool registry, memory, and closed loop into the app's runtime composition root.
6. Run Gradle unit tests, Android build, and security review on the exact commit.

No permanent API key, automatic privileged access, arbitrary code execution, production deployment, or AGI capability is claimed.
