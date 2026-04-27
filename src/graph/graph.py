"""LangGraph retrieval pipeline."""

from langgraph.graph import StateGraph, END

from src.graph.state import GraphState
from src.graph.nodes import retrieve_node, rerank_node, answer_node

import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment('confluence-rag')
mlflow.langchain.autolog()

def get_graph():
    """Build and compile the retrieval graph.

    Returns:
        Compiled graph ready for invocation.
    """
    # Create the graph
    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("rerank", rerank_node)
    workflow.add_node("answer", answer_node)

    # Define the flow: retrieve → rerank → answer → END
    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "rerank")
    workflow.add_edge("rerank", "answer")
    workflow.add_edge("answer", END)

    # Compile
    graph = workflow.compile()

    return graph


def query(question: str) -> dict:
    """Run a query through the retrieval graph.

    This is a convenience function for testing.

    Args:
        question: User's question.

    Returns:
        Final state with answer and sources.
    """
    print(f"\nQuery: {question}")
    print("-" * 70)

    graph = get_graph()

    # Initial state
    initial_state = {
        "query": question,
        "retrieved_docs": [],
        "reranked_docs": [],
        "answer": "",
        "sources": [],
    }

    # Run the graph
    final_state = graph.invoke(initial_state)

    print("-" * 70)

    return final_state
