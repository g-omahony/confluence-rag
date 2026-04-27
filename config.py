"""Central configuration for the Confluence RAG system."""

import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
CHROMA_PERSIST_DIR = DATA_DIR / "chroma"

# Chroma configuration
CHROMA_COLLECTION_NAME = "confluence_docs"

# Embedding model
# Options: "sentence-transformers/all-MiniLM-L6-v2" (fast) or "BAAI/bge-base-en-v1.5" (better quality)
EMBEDDING_MODEL_NAME = "BAAI/bge-base-en-v1.5"

# Reranker model
RERANKER_MODEL_NAME = "BAAI/bge-reranker-v2-m3"

# Chunking parameters
CHUNK_SIZE = 800  # tokens (approximate - actual chars will be ~4x this)
CHUNK_OVERLAP = 100  # tokens

# Retrieval parameters
RETRIEVAL_K = 25  # number of docs to retrieve initially
RERANK_TOP_N = 5  # number of docs to keep after reranking

# Model names
ANSWERER_MODEL = "claude-sonnet-4-5"  # Main LLM for answering questions
VISION_MODEL = "claude-haiku-4-5"  # Vision model for image captioning

# Markdown heading levels to split on
MARKDOWN_HEADERS_TO_SPLIT_ON = [
    ("#", "Header 1"),
    ("##", "Header 2"),
    ("###", "Header 3"),
]

# Ensure data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)
