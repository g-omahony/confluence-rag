"""State schema for the retrieval graph."""

from typing import TypedDict
from langchain_core.documents import Document


class GraphState(TypedDict):
    """State for the retrieval graph.

    Attributes:
        query: User's question.
        retrieved_docs: Initial documents from vector search.
        reranked_docs: Top documents after reranking.
        answer: Final answer from the LLM.
        sources: Source citations for the UI (page title, URL, heading, etc.).
    """
    query: str
    retrieved_docs: list[Document]
    reranked_docs: list[Document]
    answer: str
    sources: list[dict]
