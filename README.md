# Confluence RAG Demo

An internal RAG (Retrieval Augmented Generation) tool that indexes Atlassian Confluence pages and provides a chat interface for querying documentation.

## Features

- **Smart ingestion**: Processes Confluence pages including text, tables, and images
- **Image captioning**: Uses Claude vision models to describe images for better searchability
- **Table handling**: Extracts and indexes table rows independently
- **Heading-aware chunking**: Preserves document structure in chunks
- **Reranking**: Uses BGE-reranker-v2-m3 to improve retrieval quality
- **Grounded answers**: Strictly answers from indexed content only
- **Source attribution**: Shows which pages and sections informed each answer

## Prerequisites

- [uv](https://docs.astral.sh/uv/) - Fast Python package manager
- Python 3.11 or higher (uv will install this automatically if needed)
- Atlassian Confluence account with API access
- Anthropic API key

## Setup

### 1. Install uv

If you don't have uv installed:

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or with pip
pip install uv
```

### 2. Get Confluence credentials

1. **API Token**: Go to <https://id.atlassian.com/manage-profile/security/api-tokens> and create a new token
2. **Find your space key**:
   - Navigate to your Confluence space
   - The URL will look like: `https://<PROJECT>.atlassian.net/wiki/spaces/<SPACEKEY>/pages/`
   - The `SPACEKEY` portion is your space key (e.g., "ENG", "DOCS", "TECH")
3. **Find page IDs** (optional, if you want to index specific pages only):
   - Navigate to a Confluence page
   - The URL will look like: `https://<PROJECT>.atlassian.net/wiki/spaces/<SPACE>/pages/123456/Page+Title`
   - The number `123456` is the page ID

### 3. Configure environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your credentials
# - ATLASSIAN_URL: Your Confluence instance URL
# - ATLASSIAN_USERNAME: Your email
# - ATLASSIAN_API_TOKEN: Token from step 1
# - ANTHROPIC_API_KEY: Your Anthropic API key
# - CONFLUENCE_SPACE_KEY: Your Confluence space key
# - CONFLUENCE_PAGE_IDS: Comma-separated page IDs (optional - leave empty to index entire space)
```

### 4. Install dependencies

```bash
# uv automatically creates a virtual environment and installs dependencies
uv sync

# This reads pyproject.toml and uv.lock to install exact versions
# The virtual environment is created in .venv/ automatically
```

If you need to add new dependencies later:

```bash
# Add a new package
uv add package-name

# Add a development dependency
uv add --dev package-name

# Remove a package
uv remove package-name
```

## Usage

All commands should be run with `uv run` to ensure they use the correct virtual environment and dependencies.

### Ingest documentation

```bash
uv run python ingest.py
```

This will:

- Load specified Confluence pages
- Caption images using Claude vision
- Extract and index tables
- Chunk content intelligently
- Store everything in local Chroma DB

### Run the chat interface

```bash
uv run chainlit run app.py
```

Then open <http://localhost:8000> in your browser.

### Reset the index

To clear and rebuild the index, simply run `uv run python ingest.py` again. You'll be prompted to confirm before the collection is reset.

### Run evaluations

Test the system with your evaluation questions:

```bash
uv run python tests/run_eval.py
```

See `tests/README.md` for details on creating evaluation questions.

### Running Python scripts directly

Instead of activating the virtual environment manually, use `uv run` to execute any Python script:

```bash
# Run any test file
uv run python test_chunking.py

# Or use uv's shorthand for the default Python
uv run test_loader.py
```

## Troubleshooting

### uv command not found

After installation, you may need to restart your terminal or add uv to your PATH:

```bash
# Check if uv is installed
uv --version

# If not found, ensure ~/.cargo/bin is in your PATH
export PATH="$HOME/.cargo/bin:$PATH"
```

### Dependency conflicts

If you encounter dependency resolution issues:

```bash
# Clear the cache and reinstall
uv cache clean
uv sync --reinstall
```

### Using a different Python version

uv can automatically install and use specific Python versions:

```bash
# Install and use Python 3.12
uv python install 3.12
uv sync --python 3.12
```

## Known Limitations

- **Local only**: No authentication on the UI (single-user demo)
- **Static images**: Image captions are generated at ingest time, so new uploads require re-ingestion
- **No incremental updates**: Full re-index required to pick up changes
- **No space filtering**: Searches across all indexed pages regardless of Confluence space

## Project Structure

```
confluence-rag/
├── config.py              # Central configuration
├── ingest.py             # Ingestion entry point
├── app.py                # Chainlit UI
├── src/
│   ├── loaders/          # Confluence page loading
│   ├── processing/       # Captioning, tables, chunking
│   ├── indexing/         # Chroma vector store
│   ├── graph/            # LangGraph retrieval pipeline
│   └── retrieval/        # Reranking
├── data/chroma/          # Local vector database (gitignored)
└── tests/                # Evaluation questions
```
