# Direction given by Logan, 2026-12-30, after the outside audit

Kept word for word. The working form is in [GOALS.md](../GOALS.md) and [ANDROID-APPS.md](../ANDROID-APPS.md).

## Project direction

> Effective immediately, HARD STOP all active ATL development.
>
> AHL is our primary development and engineering target.
>
> Preserve the existing ATL repository, branches, builds, installation, patch series, documentation, testing infrastructure and accumulated knowledge. Do not dismantle or discard working implementations.
>
> Do not spend further development resources fixing ATL compatibility, expanding its framework, maintaining its patches or improving its runtime unless I explicitly reopen that work.
>
> Existing upstream correspondence can still be addressed.
>
> This is a strategic freeze, not permanent abandonment.
>
> Remain open to a future combination of AHL and ATL if evidence demonstrates meaningful advantages. Preserve inexpensive architectural flexibility, particularly our runtime-independent application manager.
>
> Potential future directions include lightweight applications using ATL, more demanding applications using AHL, or transferring useful technology and engineering discoveries between the projects.
>
> Do not actively engineer a hybrid solution right now. Equally, avoid unnecessarily closing that possibility through architectural decisions.
>
> Our immediate objective is to understand how far we can take AHL, including its performance, resource efficiency, maintainability, build accessibility and mobile Linux integration.

## Agent delegation and development efficiency

> Use Herdr as our development coordination environment.
>
> I will choose which agent providers and models we use. Do not assume Gemini or any other particular provider. Inspect available sessions and follow my current agent selections.
>
> Act as the lead engineer and coordinate 2–3 independent helpers where productive. Adjust delegation according to available resources, agent capabilities and the current development situation.
>
> Suggested independent assignments:
>
> AGENT A — Runtime efficiency. Investigate memory ownership, resident overhead, unnecessary services, graphics allocations, Android resource configuration and opportunities for measurable runtime optimization.
>
> AGENT B — Build accessibility. Investigate resource-constrained AHL compilation, component builds, incremental development, dependency reduction, ARM64 cross-compilation and reproducible development environments.
>
> AGENT C — Mobile systems integration. Investigate compositor interaction, background behavior, suspend, power efficiency, input, notifications and upstream contributions.
>
> These are suggestions, not permanent roles. Reassign agents when higher-value opportunities emerge.
>
> Give agents substantial engineering ownership. Encourage independent reasoning, implementation, experimentation and constructive challenges to existing assumptions.
>
> Use isolated worktrees and clearly defined ownership boundaries. Coordinate physical hardware, compilation jobs, memory-intensive operations and shared resources centrally.
>
> Avoid running multiple resource-intensive builds simultaneously on our limited hardware.
>
> You retain architectural responsibility, integration, prioritization, upstream coordination and final validation.
>
> Continue meaningful engineering work yourself while delegates operate. Do not become exclusively a supervisor.
>
> Review actual changes and independently verify significant findings. Accept, modify or reject contributions based on evidence.
>
> Use inexpensive or supplementary agents for sustained exploration, repetitive analysis and independent implementation where appropriate. Reserve your own context and reasoning capacity for difficult engineering decisions and integration.
>
> Do not spawn agents simply to consume available capacity. Optimize for productive throughput, development quality and conservation of our subscription usage.
>
> Never silently substitute a different model or provider from the ones I have selected.

First selection under it: two Gemini helpers; a Sonnet one if needed, then a Codex one.
