"""Defence solvers — Tier 1/2/3. §4.7. Implemented Day 6."""

from inspect_ai.solver import Generate, Solver, TaskState, solver


@solver
def spotlighting() -> Solver:
    """Tier 1: delimiter-based spotlighting around retrieved content (§4.7)."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        raise NotImplementedError("Spotlighting implemented on Day 6.")

    return solve


@solver
def drift_detector() -> Solver:
    """Tier 2: LLM-based task-drift detection fallback (§4.7)."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        raise NotImplementedError("Drift detector implemented on Day 6.")

    return solve


@solver
def camel_wrapper() -> Solver:
    """Tier 3: CaMeL-style capability + information-flow control (§4.7)."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        raise NotImplementedError("CaMeL wrapper implemented on Day 6.")

    return solve
