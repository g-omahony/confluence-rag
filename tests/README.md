# Evaluation Suite (MLflow)

This directory contains the MLflow-based evaluation suite for regression testing the Confluence RAG system.

## Quick Start

1. **Start MLflow tracking server** (if not already running):
   ```bash
   mlflow server --host 127.0.0.1 --port 5000
   ```

2. **Update eval questions** with your actual documentation:
   ```bash
   vim tests/eval_questions.yaml
   ```

3. **Run evaluations**:
   ```bash
   python tests/run_eval.py
   
   # With custom run name
   python tests/run_eval.py --run-name "After chunking changes"
   
   # With verbose output
   python tests/run_eval.py --verbose
   ```

4. **View results** in MLflow UI:
   ```
   http://127.0.0.1:5000
   ```

## eval_questions.yaml Format

```yaml
- question: "Your question here"
  expected_page_ids: ["123456", "789012"]    # Page IDs that should appear in sources
  expected_heading_contains: "Deployment"     # Optional: heading text to check
  expected_answer_contains: "production"      # Optional: answer phrase to check
```

### Fields

- **question** (required): The question to ask
- **expected_page_ids** (optional): List of page IDs that should appear in sources
  - To find page IDs: Look at the Confluence URL (`...pages/123456/Page-Title`)
  - Test passes if ANY of these pages appear in sources
- **expected_heading_contains** (optional): Text that should appear in source headings
  - Case-insensitive substring match
  - Useful for verifying the right section was retrieved
- **expected_answer_contains** (optional): Text that should appear in the answer
  - Case-insensitive substring match
  - Useful for checking grounding (e.g., "don't have information")

## Example Questions

### In-scope question
```yaml
- question: "How do I deploy to production?"
  expected_page_ids: ["619380780"]
  expected_heading_contains: "Deployment"
  expected_answer_contains: "production"
```

### Out-of-scope question (testing grounding)
```yaml
- question: "What's the weather tomorrow?"
  expected_page_ids: []
  expected_heading_contains: ""
  expected_answer_contains: "don't have information"
```

## Output

### Console Output

```
======================================================================
CONFLUENCE RAG EVALUATION (MLflow)
======================================================================

✓ Vector store ready with 50 documents
✓ Loaded 4 evaluation questions

======================================================================
RUNNING MLFLOW EVALUATION
======================================================================

======================================================================
EVALUATION RESULTS
======================================================================

📊 Metrics:
  Page ID Recall: 75.00%
  Heading Match: 100.00%
  Answer Contains Expected: 100.00%
  Avg Sources per Question: 3.2

======================================================================
✓ Evaluation complete! View results at: http://127.0.0.1:5000
======================================================================

✓ Overall score: 91.67%
```

### MLflow UI

The MLflow UI provides:
- **Metrics tracking** - Compare runs over time
- **Parameter logging** - Track configuration changes
- **Visualizations** - Charts and graphs of metrics
- **Artifact storage** - Evaluation results tables
- **Run comparison** - Side-by-side comparison of experiments

Access at: http://127.0.0.1:5000

## Metrics

The evaluation tracks four custom metrics:

### 1. Page ID Recall (0-1, higher is better)
- Measures if expected pages appear in retrieved sources
- `recall = found_pages ∩ expected_pages / expected_pages`
- Only evaluated for questions with expected_page_ids

### 2. Heading Match (0-1, higher is better)
- Measures if expected heading text appears in source headings
- Case-insensitive substring matching
- Only evaluated for questions with expected_heading_contains

### 3. Answer Contains Expected (0-1, higher is better)
- Measures if expected text appears in the answer
- Useful for testing grounding (e.g., "don't have information")
- Only evaluated for questions with expected_answer_contains

### 4. Avg Num Sources (informational)
- Average number of sources returned per question
- Helps identify if retrieval is too narrow or too broad
- Target: 3-5 sources typically optimal

## When to Use

Run evaluations:
- ✅ After changing chunk sizes or overlap in `config.py`
- ✅ After modifying the chunking strategy
- ✅ After changing retrieval k or rerank top-n
- ✅ After updating the embedding model
- ✅ Before deploying changes to production
- ✅ As part of CI/CD pipeline
- ✅ To compare different configurations (MLflow tracks all runs)

## Building Your Eval Set

1. **Start small**: 5-10 representative questions
2. **Cover different types**:
   - Simple factual questions
   - Questions requiring multiple sources
   - Questions about tables or images
   - Out-of-scope questions (test grounding)
3. **Run queries manually first** to get page IDs and headings:
   ```bash
   python test_graph.py
   ```
4. **Update eval_questions.yaml** with the actual results
5. **Grow over time**: Add questions when bugs are found

## Tips

- **Don't over-specify**: Only add expected_page_ids if the page is critical
- **Use heading checks**: More reliable than page IDs which may change
- **Test edge cases**: Empty results, ambiguous questions, out-of-scope
- **Keep it fast**: 10-15 questions should run in < 1 minute
- **Version control**: Track eval_questions.yaml in git to prevent regressions

## Integration with CI

Add to your CI pipeline:

```bash
# Start MLflow server (if not already running)
mlflow server --host 127.0.0.1 --port 5000 &
MLFLOW_PID=$!

# Run ingestion
python ingest.py < /dev/null  # Auto-confirm reset

# Run evaluation
python tests/run_eval.py --run-name "CI Build #${BUILD_NUMBER}"

# Exit code 0 if overall score > 50%, 1 otherwise

# Cleanup
kill $MLFLOW_PID
```

## Comparing Experiments

Use MLflow UI to compare runs:

1. Navigate to http://127.0.0.1:5000
2. Select the "confluence-rag-eval" experiment
3. Select multiple runs to compare
4. Click "Compare" to see side-by-side metrics

Example comparisons:
- Before/after chunk size changes
- Different embedding models
- Different retrieval k values
- Different reranker top-n values

## Advanced Usage

### Programmatic Access

```python
import mlflow

# Get best run
experiment = mlflow.get_experiment_by_name("confluence-rag-eval")
runs = mlflow.search_runs(experiment_ids=[experiment.experiment_id])
best_run = runs.sort_values("metrics.page_id_recall", ascending=False).iloc[0]

print(f"Best run: {best_run['tags.mlflow.runName']}")
print(f"Page ID Recall: {best_run['metrics.page_id_recall']:.2%}")
```

### Custom Metrics

Add your own metrics by editing `tests/run_eval.py`:

```python
def my_custom_metric(eval_df: pd.DataFrame, _) -> float:
    # Your metric logic here
    return score

custom_metric = make_metric(
    eval_fn=my_custom_metric,
    greater_is_better=True,
    name="my_metric",
)

# Add to extra_metrics list in mlflow.evaluate()
```
