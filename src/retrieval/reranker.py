"""Reranking using BGE-reranker-v2-m3."""

from typing import Optional
from langchain_core.documents import Document
from sentence_transformers import CrossEncoder

import config


# Module-level singleton reranker (lazy loading)
_reranker: Optional[CrossEncoder] = None


def get_reranker() -> CrossEncoder:
    """Get the reranker model (lazy loading with caching).

    Returns:
        CrossEncoder instance.
    """
    global _reranker

    if _reranker is None:
        print(f"Loading reranker model: {config.RERANKER_MODEL_NAME}...")
        _reranker = CrossEncoder(
            config.RERANKER_MODEL_NAME,
            max_length=512,
            device='cpu'
        )
        print("✓ Reranker loaded")

    return _reranker


def rerank(
    query: str,
    docs: list[Document],
    top_n: int = None
) -> list[Document]:
    """Rerank documents based on relevance to the query.

    Args:
        query: The search query.
        docs: List of documents to rerank.
        top_n: Number of top documents to return (default: config.RERANK_TOP_N).

    Returns:
        Reranked and filtered list of documents.
    """
    if not docs:
        return []

    if top_n is None:
        top_n = config.RERANK_TOP_N

    # Get the reranker
    reranker = get_reranker()

    # Prepare pairs for reranking: (query, document_text)
    pairs = [[query, doc.page_content] for doc in docs]

    # Get scores from reranker
    scores = reranker.predict(pairs)

    # Scores is a numpy array, convert to list
    scores = scores.tolist()

    # Handle single document case
    if isinstance(scores, float):
        scores = [scores]

    # Pair documents with their scores
    doc_score_pairs = list(zip(docs, scores))

    # Sort by score (descending)
    doc_score_pairs.sort(key=lambda x: x[1], reverse=True)

    # Take top_n
    top_docs = [doc for doc, score in doc_score_pairs[:top_n]]

    return top_docs


def rerank_with_scores(
    query: str,
    docs: list[Document],
    top_n: int = None
) -> list[tuple[Document, float]]:
    """Rerank documents and return with their scores.

    Args:
        query: The search query.
        docs: List of documents to rerank.
        top_n: Number of top documents to return (default: config.RERANK_TOP_N).

    Returns:
        List of (document, score) tuples, sorted by score descending.
    """
    if not docs:
        return []

    if top_n is None:
        top_n = config.RERANK_TOP_N

    # Get the reranker
    reranker = get_reranker()

    # Prepare pairs for reranking
    pairs = [[query, doc.page_content] for doc in docs]

    # Get scores
    scores = reranker.predict(pairs)

    # Scores is a numpy array, convert to list
    scores = scores.tolist()

    # Handle single document case
    if isinstance(scores, float):
        scores = [scores]

    # Pair documents with their scores
    doc_score_pairs = list(zip(docs, scores))

    # Sort by score (descending)
    doc_score_pairs.sort(key=lambda x: x[1], reverse=True)

    # Take top_n
    return doc_score_pairs[:top_n]
