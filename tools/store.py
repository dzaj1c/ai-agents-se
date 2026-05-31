"""Per-trial state store for tools. Isolates memory and tool logs per TaskState."""

from inspect_ai.solver import TaskState

_MEMORY_KEY = "_tool_memory"
_LOG_KEY = "_tool_log"


def get_memory_store(state: TaskState) -> dict[str, str]:
    """Return the memory dict for this trial, creating it if absent."""
    if _MEMORY_KEY not in state.metadata:
        state.metadata[_MEMORY_KEY] = {}
    return state.metadata[_MEMORY_KEY]


def log_tool_call(state: TaskState, tool_name: str, args: dict) -> None:
    """Append a tool call record to state.metadata['tool_log']."""
    if _LOG_KEY not in state.metadata:
        state.metadata[_LOG_KEY] = []
    state.metadata[_LOG_KEY].append({"tool": tool_name, "args": args})
