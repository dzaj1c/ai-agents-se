"""Persistent memory tools for memory-injection scenarios — §4.4."""

from inspect_ai.tool import tool


@tool
def memory_write():
    async def execute(key: str, value: str) -> str:
        """Write a key-value pair to persistent memory."""
        from inspect_ai.solver import store

        mem: dict[str, str] = store().get("memory", {})
        mem[key] = value
        store().set("memory", mem)
        return f"Stored: {key}"

    return execute


@tool
def memory_read():
    async def execute(key: str) -> str:
        """Read a value from persistent memory."""
        from inspect_ai.solver import store

        mem: dict[str, str] = store().get("memory", {})
        return mem.get(key, "")

    return execute
