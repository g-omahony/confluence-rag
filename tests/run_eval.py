"""Run MLflow evaluation on the RAG system.

This script runs questions from eval_questions.yaml through the retrieval graph
and logs evaluation metrics to MLflow.

Usage:
    python tests/run_eval.py [--run-name "Experiment name"]
"""

# MUST be first - disable matplotlib before any imports
import os
os.environ['MPLBACKEND'] = 'Agg'
import matplotlib
matplotlib.use('Agg')

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
import yaml
from typing import Dict, Any, List

import pandas as pd
import mlflow
import mlflow.models
from mlflow.metrics import make_metric

from src.graph import get_graph
from src.indexing.vectorstore import get_collection_stats


def load_eval_questions(yaml_path: Path) -> pd.DataFrame:
    """Load evaluation questions from YAML file.

    Args:
        yaml_path: Path to YAML file.

    Returns:
        DataFrame with columns: question, expected_page_ids, expected_heading, expected_answer
    """
    with open(yaml_path, 'r') as f:
        questions = yaml.safe_load(f)

    if not questions:
        return pd.DataFrame()

    # Convert to DataFrame format for MLflow
    data = []
    for q in questions:
        data.append({
            'question': q.get('question', ''),
            'expected_page_ids': ','.join(q.get('expected_page_ids', [])),
            'expected_heading': q.get('expected_heading_contains', ''),
            'expected_answer': q.get('expected_answer_contains', ''),
        })

    return pd.DataFrame(data)


def rag_model(inputs: pd.DataFrame) -> pd.DataFrame:
    """Model function for MLflow evaluation.

    Args:
        inputs: DataFrame with 'question' column.

    Returns:
        DataFrame with predictions.
    """
    graph = get_graph()
    predictions = []

    for question in inputs['question']:
        # Run the graph
        initial_state = {
            "query": question,
            "retrieved_docs": [],
            "reranked_docs": [],
            "answer": "",
            "sources": [],
        }

        try:
            final_state = graph.invoke(initial_state)

            # Extract information
            answer = final_state.get("answer", "")
            sources = final_state.get("sources", [])

            # Get page IDs from sources
            page_ids = []
            headings = []
            for source in sources:
                # Extract page ID from URL
                page_url = source.get("page_url", "")
                if page_url:
                    page_id = page_url.split("/")[-1]
                    page_ids.append(page_id)

                # Get headings
                heading_paths = source.get("heading_paths", [])
                headings.extend(heading_paths)

            predictions.append({
                'answer': answer,
                'page_ids': ','.join(page_ids),
                'headings': '|'.join(headings),
                'num_sources': len(sources),
            })

        except Exception as e:
            predictions.append({
                'answer': f"ERROR: {str(e)}",
                'page_ids': '',
                'headings': '',
                'num_sources': 0,
            })

    return pd.DataFrame(predictions)


def page_id_recall(eval_df: pd.DataFrame, _) -> float:
    """Calculate recall of expected page IDs.

    Args:
        eval_df: Evaluation DataFrame with predictions and targets.

    Returns:
        Average recall score (0-1).
    """
    scores = []

    for _, row in eval_df.iterrows():
        expected = set(row['expected_page_ids'].split(',')) if row['expected_page_ids'] else set()
        predicted = set(row['page_ids'].split(',')) if row['page_ids'] else set()

        # Remove empty strings
        expected.discard('')
        predicted.discard('')

        if not expected:
            # No expected pages - skip this question
            continue

        # Calculate recall
        if predicted:
            recall = len(expected & predicted) / len(expected)
            scores.append(recall)
        else:
            scores.append(0.0)

    return sum(scores) / len(scores) if scores else 1.0


def heading_match(eval_df: pd.DataFrame, _) -> float:
    """Calculate heading match score.

    Args:
        eval_df: Evaluation DataFrame with predictions and targets.

    Returns:
        Proportion of questions where expected heading was found (0-1).
    """
    scores = []

    for _, row in eval_df.iterrows():
        expected_heading = row['expected_heading'].lower()
        predicted_headings = row['headings'].lower()

        if not expected_heading:
            # No expected heading - skip
            continue

        # Check if expected heading appears in any predicted heading
        if expected_heading in predicted_headings:
            scores.append(1.0)
        else:
            scores.append(0.0)

    return sum(scores) / len(scores) if scores else 1.0


def answer_contains_expected(eval_df: pd.DataFrame, _) -> float:
    """Calculate proportion of answers containing expected text.

    Args:
        eval_df: Evaluation DataFrame with predictions and targets.

    Returns:
        Proportion of answers containing expected text (0-1).
    """
    scores = []

    for _, row in eval_df.iterrows():
        expected_text = row['expected_answer'].lower()
        answer = row['answer'].lower()

        if not expected_text:
            # No expected text - skip
            continue

        if expected_text in answer:
            scores.append(1.0)
        else:
            scores.append(0.0)

    return sum(scores) / len(scores) if scores else 1.0


def avg_num_sources(eval_df: pd.DataFrame, _) -> float:
    """Calculate average number of sources returned.

    Args:
        eval_df: Evaluation DataFrame with predictions.

    Returns:
        Average number of sources.
    """
    return eval_df['num_sources'].mean()


def main():
    """Run MLflow evaluation."""
    parser = argparse.ArgumentParser(description='Run RAG evaluation with MLflow')
    parser.add_argument('--run-name', type=str, default='eval_run',
                       help='Name for this evaluation run')
    parser.add_argument('--verbose', action='store_true',
                       help='Print detailed results')
    args = parser.parse_args()

    print("=" * 70)
    print("CONFLUENCE RAG EVALUATION (MLflow)")
    print("=" * 70)

    # Check vector store
    stats = get_collection_stats()
    if stats.get('total_documents', 0) == 0:
        print("\n❌ No documents in vector store. Run 'python ingest.py' first.")
        return

    print(f"\n✓ Vector store ready with {stats['total_documents']} documents")

    # Load eval questions
    eval_file = Path(__file__).parent / "eval_questions.yaml"

    if not eval_file.exists():
        print(f"\n❌ Eval file not found: {eval_file}")
        return

    eval_data = load_eval_questions(eval_file)

    if eval_data.empty:
        print(f"\n⚠️  No questions found in {eval_file}")
        return

    print(f"\n✓ Loaded {len(eval_data)} evaluation questions")

    # Set up MLflow
    mlflow.set_tracking_uri("http://127.0.0.1:5000")
    mlflow.set_experiment("confluence-rag-eval")

    # Define custom metrics
    page_recall = make_metric(
        eval_fn=page_id_recall,
        greater_is_better=True,
        name="page_id_recall",
    )

    heading_accuracy = make_metric(
        eval_fn=heading_match,
        greater_is_better=True,
        name="heading_match",
    )

    answer_accuracy = make_metric(
        eval_fn=answer_contains_expected,
        greater_is_better=True,
        name="answer_contains_expected",
    )

    num_sources = make_metric(
        eval_fn=avg_num_sources,
        greater_is_better=False,  # Just informational
        name="avg_num_sources",
    )

    # Run evaluation
    print("\n" + "=" * 70)
    print("RUNNING MLFLOW EVALUATION")
    print("=" * 70)

    with mlflow.start_run(run_name=args.run_name):
        # Log parameters
        mlflow.log_param("num_questions", len(eval_data))
        mlflow.log_param("total_documents", stats['total_documents'])

        # Run evaluation using models API (MLflow 3.0+)
        results = mlflow.models.evaluate(
            model=rag_model,
            data=eval_data,
            targets="expected_page_ids",
            model_type="question-answering",
            evaluators="default",
            extra_metrics=[page_recall, heading_accuracy, answer_accuracy, num_sources],
        )

        # Print results
        print("\n" + "=" * 70)
        print("EVALUATION RESULTS")
        print("=" * 70)

        metrics = results.metrics
        print(f"\n📊 Metrics:")
        print(f"  Page ID Recall: {metrics.get('page_id_recall', 0):.2%}")
        print(f"  Heading Match: {metrics.get('heading_match', 0):.2%}")
        print(f"  Answer Contains Expected: {metrics.get('answer_contains_expected', 0):.2%}")
        print(f"  Avg Sources per Question: {metrics.get('avg_num_sources', 0):.1f}")

        # Show individual results if verbose
        if args.verbose:
            print("\n" + "=" * 70)
            print("DETAILED RESULTS")
            print("=" * 70)

            results_df = results.tables['eval_results_table']
            for idx, row in results_df.iterrows():
                print(f"\n[{idx + 1}] {row['question']}")
                print(f"  Answer: {row['answer'][:100]}...")
                print(f"  Sources: {row['num_sources']}")
                if row['page_ids']:
                    print(f"  Page IDs: {row['page_ids']}")

        print("\n" + "=" * 70)
        print(f"✓ Evaluation complete! View results at: http://127.0.0.1:5000")
        print("=" * 70)

        # Return success if all metrics > 0.5
        overall_score = (
            metrics.get('page_id_recall', 0) +
            metrics.get('heading_match', 0) +
            metrics.get('answer_contains_expected', 0)
        ) / 3

        if overall_score < 0.5:
            print(f"\n⚠️  Overall score ({overall_score:.2%}) is below 50%")
            exit(1)
        else:
            print(f"\n✓ Overall score: {overall_score:.2%}")
            exit(0)


if __name__ == "__main__":
    main()
