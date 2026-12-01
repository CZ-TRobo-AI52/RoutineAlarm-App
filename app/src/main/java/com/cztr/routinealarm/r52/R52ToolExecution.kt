package com.cztr.routinealarm.r52

enum class R52ToolRisk { READ_ONLY, REVERSIBLE_WRITE, EXTERNAL_SIDE_EFFECT, PRIVILEGED }

data class R52ToolSpec(
    val id: String,
    val description: String,
    val risk: R52ToolRisk,
    val requiresHumanApproval: Boolean = risk != R52ToolRisk.READ_ONLY,
    val maxArgumentCount: Int = 12
)

fun interface R52ToolHandler { fun run(arguments: Map<String, String>): String }
fun interface R52ApprovalGate { fun isApproved(toolId: String, arguments: Map<String, String>): Boolean }

data class R52ToolExecutionPolicy(
    val allowedToolIds: Set<String>,
    val maxExecutionsPerRun: Int = 4,
    val maxArgumentCharacters: Int = 4096,
    val allowExternalSideEffects: Boolean = false,
    val allowPrivilegedActions: Boolean = false
) {
    init {
        require(maxExecutionsPerRun in 1..20)
        require(maxArgumentCharacters in 128..16384)
    }
}

/** Closed-world dispatcher: no shell, arbitrary code, dynamic classes, or arbitrary network destinations. */
class R52SafeToolExecutor(
    private val specs: Map<String, R52ToolSpec>,
    private val handlers: Map<String, R52ToolHandler>,
    private val policy: R52ToolExecutionPolicy,
    private val approvalGate: R52ApprovalGate = R52ApprovalGate { _, _ -> false }
) : R52ActionExecutor {
    private var executions = 0

    override fun execute(step: R52PlanStep): R52ActionResult {
        val id = step.toolId ?: return denied("Missing tool ID.")
        val spec = specs[id] ?: return denied("Unregistered tool: " + id)
        val handler = handlers[id] ?: return denied("Tool handler missing: " + id)
        if (id !in policy.allowedToolIds) return denied("Tool not allowlisted: " + id)
        if (executions >= policy.maxExecutionsPerRun) return denied("Run execution budget exhausted.")
        if (step.arguments.size > spec.maxArgumentCount) return denied("Too many arguments.")
        if (step.arguments.any { it.key.length > 80 || it.value.length > policy.maxArgumentCharacters }) {
            return denied("Argument too large.")
        }
        if (spec.risk == R52ToolRisk.EXTERNAL_SIDE_EFFECT && !policy.allowExternalSideEffects) {
            return denied("External side effects disabled.")
        }
        if (spec.risk == R52ToolRisk.PRIVILEGED && !policy.allowPrivilegedActions) {
            return denied("Privileged actions disabled.")
        }
        if (spec.requiresHumanApproval && !approvalGate.isApproved(id, step.arguments)) {
            return denied("Human approval required.")
        }
        executions += 1
        return try {
            R52ActionResult(true, handler.run(step.arguments).take(8000), 0.0, R52EvidenceLevel.OBSERVED,
                "Registered tool " + id + " executed.")
        } catch (e: Exception) {
            R52ActionResult(false, "Tool execution failed.", 1.0, R52EvidenceLevel.OBSERVED,
                e.javaClass.simpleName + ": " + (e.message ?: "no details"))
        }
    }

    private fun denied(reason: String) = R52ActionResult(
        false, "Action denied by execution policy.", 1.0, R52EvidenceLevel.OBSERVED, reason
    )
}
