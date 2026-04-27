"""Graph nodes for the retrieval pipeline."""

import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

from src.graph.state import GraphState
from src.indexing.vectorstore import search_documents
from src.retrieval.reranker import rerank
import config

# Ensure environment variables are loaded
load_dotenv()


def retrieve_node(state: GraphState) -> GraphState:
    """Retrieve documents from the vector store.

    Args:
        state: Current graph state.

    Returns:
        Updated state with retrieved_docs populated.
    """
    query = state["query"]

    print(f"  Retrieving documents for: '{query}'")

    # Search vector store
    docs = search_documents(query, k=config.RETRIEVAL_K)

    print(f"    ✓ Retrieved {len(docs)} documents")

    state["retrieved_docs"] = docs
    return state


def rerank_node(state: GraphState) -> GraphState:
    """Rerank retrieved documents.

    Args:
        state: Current graph state.

    Returns:
        Updated state with reranked_docs populated.
    """
    query = state["query"]
    docs = state["retrieved_docs"]

    print(f"  Reranking {len(docs)} documents...")

    # Rerank
    reranked = rerank(query, docs, top_n=config.RERANK_TOP_N)

    print(f"    ✓ Kept top {len(reranked)} documents")

    state["reranked_docs"] = reranked
    return state


def answer_node(state: GraphState) -> GraphState:
    """Generate answer from reranked documents.

    Args:
        state: Current graph state.

    Returns:
        Updated state with answer and sources populated.
    """
    query = state["query"]
    docs = state["reranked_docs"]

    print(f"  Generating answer from {len(docs)} documents...")

    # Build context from documents
    context_parts = []
    for i, doc in enumerate(docs, 1):
        page_title = doc.metadata.get("page_title", "Unknown")
        heading_path = doc.metadata.get("heading_path", "")

        context_header = f"[{i}] {page_title}"
        if heading_path and heading_path != "(root)":
            context_header += f" > {heading_path}"

        context_parts.append(f"{context_header}\n{doc.page_content}")

    context_block = "\n\n".join(context_parts)

    # Build the prompt
    system_prompt = """You are an assistant answering questions about internal technical documentation. Answer ONLY using information from the provided context. If the context does not contain the answer, say "I don't have information about that in the indexed documentation" and stop. Do not use outside knowledge. When you reference specific facts, mention which document heading they came from. Be concise."""

    user_message = f"""Context from documentation:

{context_block}

Question: {query}

Answer based only on the context above:"""

    # Call Claude
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set in environment")

    llm = ChatAnthropic(
        model=config.ANSWERER_MODEL,
        temperature=0,
        api_key=api_key,
    )

    response = llm.invoke([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ])

    answer = response.content

    print(f"    ✓ Generated answer ({len(answer)} chars)")

    # Build sources for UI display
    sources = []
    seen_urls = set()

    for doc in docs:
        page_url = doc.metadata.get("page_url", "")
        page_title = doc.metadata.get("page_title", "Unknown")
        heading_path = doc.metadata.get("heading_path", "")
        chunk_type = doc.metadata.get("chunk_type", "prose")

        # Dedupe by URL, but track multiple headings from same page
        if page_url not in seen_urls:
            source = {
                "page_title": page_title,
                "page_url": page_url,
                "heading_paths": [heading_path] if heading_path else [],
                "chunk_type": chunk_type,
            }
            sources.append(source)
            seen_urls.add(page_url)
        else:
            # Add heading to existing source
            for source in sources:
                if source["page_url"] == page_url and heading_path:
                    if heading_path not in source["heading_paths"]:
                        source["heading_paths"].append(heading_path)

    state["answer"] = answer
    state["sources"] = sources

    return state
