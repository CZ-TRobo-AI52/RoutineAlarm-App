# R52 Cognitive Core 0.1

## Status

IMPLEMENTED on isolated branch; CI verification pending.

This is the first executable cognitive substrate for Robo-AI52. It is model-agnostic so a stronger reasoning model can be plugged in without rewriting state, memory, goals, capabilities, learning, or improvement contracts.

## Implemented

- cognitive state contract
- event and experience memory contract
- working-memory window
- goal management
- generic task-planning interface
- capability registry and evidence levels
- capability-gap detection
- prediction-error learning records
- transferable lessons
- differentiated agent roles
- evidence-first conflict resolution
- bounded self-improvement proposal generation
- benchmark-driven capability updates

## Explicit gaps

- durable Android persistence adapter
- model-backed task interpretation
- real tool execution
- autonomous experiment runner
- learned world model
- multimodal perception
- code-generation sandbox
- automatic benchmark generation
- recursive model/architecture modification
- Codex2-6 orchestration and independent evidence exchange

These remain unimplemented and are not represented as completed capabilities.

## AGI evaluation rule

Architecture alone never sets an AGI flag. AGI readiness requires external evidence for novel-task understanding, generalization, transfer, learning efficiency, long-horizon planning, failure recovery, tool acquisition, and reproducible benchmark performance.
