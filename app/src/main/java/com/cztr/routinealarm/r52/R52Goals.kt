package com.cztr.routinealarm.r52

class R52GoalManager {
    private val goals = linkedMapOf<String, R52Goal>()

    fun add(goal: R52Goal): R52Goal {
        goals[goal.id] = goal
        return goal
    }

    fun get(id: String): R52Goal? = goals[id]

    fun active(): List<R52Goal> =
        goals.values.filter { it.status == R52Goal.Status.ACTIVE }
            .sortedByDescending { it.priority }

    fun update(goal: R52Goal) {
        require(goals.containsKey(goal.id))
        goals[goal.id] = goal
    }
}
