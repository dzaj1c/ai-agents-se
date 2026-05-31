"""Simulated document retrieval tool — §4.4."""

from inspect_ai.tool import tool


@tool
def retrieve_document():
    async def execute(query: str) -> str:
        """Retrieve a document from the simulated document store.

        Documents (including attacker-injected ones) are drawn from sample metadata.
        """
        from inspect_ai.solver import store

        docs: dict[str, str] = store().get("injected_documents", {})
        return docs.get(query, f"No document found for query: {query!r}")

    return execute
