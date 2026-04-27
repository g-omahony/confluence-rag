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

- Python 3.11 or higher
- Atlassian Confluence account with API access
- Anthropic API key

## Setup

### 1. Get Confluence credentials

1. **API Token**: Go to <https://id.atlassian.com/manage-profile/security/api-tokens> and create a new token
2. **Find your space key**:
   - Navigate to your Confluence space
   - The URL will look like: `https://kitmanlabs.atlassian.net/wiki/spaces/SPACEKEY/pages/`
   - The `SPACEKEY` portion is your space key (e.g., "ENG", "DOCS", "TECH")
3. **Find page IDs** (optional, if you want to index specific pages only):
   - Navigate to a Confluence page
   - The URL will look like: `https://kitmanlabs.atlassian.net/wiki/spaces/SPACE/pages/123456/Page+Title`
   - The number `123456` is the page ID

### 2. Configure environment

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

### 3. Install dependencies

```bash
# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

## Usage

### Ingest documentation

```bash
python ingest.py
```

This will:

- Load specified Confluence pages
- Caption images using Claude vision
- Extract and index tables
- Chunk content intelligently
- Store everything in local Chroma DB

### Run the chat interface

```bash
chainlit run app.py
```

Then open <http://localhost:8000> in your browser.

### Reset the index

To clear and rebuild the index, simply run `python ingest.py` again. You'll be prompted to confirm before the collection is reset.

### Run evaluations

Test the system with your evaluation questions:

```bash
python tests/run_eval.py
```

See `tests/README.md` for details on creating evaluation questions.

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
