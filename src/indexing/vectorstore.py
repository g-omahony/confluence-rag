"""Vector store management using Chroma."""

import shutil
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document

import config


def get_vectorstore() -> Chroma:
    """Get the initialized Chroma vector store.

    Creates the store if it doesn't exist, or loads existing data.

    Returns:
        Chroma vector store instance.
    """
    # Initialize embeddings
    embeddings = HuggingFaceEmbeddings(
        model_name=config.EMBEDDING_MODEL_NAME,
        model_kwargs={'device': 'cpu'},
        encode_kwargs={'normalize_embeddings': True}
    )

    # Create or load the vector store
    vectorstore = Chroma(
        collection_name=config.CHROMA_COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(config.CHROMA_PERSIST_DIR)
    )

    return vectorstore


def index_documents(docs: list[Document], verbose: bool = True) -> int:
    """Add documents to the vector store.

    Args:
        docs: List of LangChain Document objects to index.
        verbose: Print progress messages.

    Returns:
        Number of documents successfully indexed.
    """
    if not docs:
        if verbose:
            print("No documents to index")
        return 0

    # Validate and clean metadata (Chroma requires primitives only)
    cleaned_docs = []
    for doc in docs:
        cleaned_metadata = _clean_metadata(doc.metadata)
        cleaned_docs.append(Document(
            page_content=doc.page_content,
            metadata=cleaned_metadata
        ))

    # Get vector store
    vectorstore = get_vectorstore()

    # Add documents in batches to avoid memory issues
    batch_size = 100
    total_indexed = 0

    for i in range(0, len(cleaned_docs), batch_size):
        batch = cleaned_docs[i:i + batch_size]

        if verbose:
            print(f"  Indexing batch {i // batch_size + 1} ({len(batch)} documents)...")

        try:
            vectorstore.add_documents(batch)
            total_indexed += len(batch)
        except Exception as e:
            print(f"  ✗ Failed to index batch: {e}")
            continue

    if verbose:
        print(f"  ✓ Indexed {total_indexed} documents")

    return total_indexed


def reset_collection(confirm: bool = True) -> bool:
    """Reset the vector store collection.

    Deletes all existing data and recreates the collection.

    Args:
        confirm: Require user confirmation before resetting.

    Returns:
        True if reset successful, False if cancelled.
    """
    # Check if collection exists
    if not config.CHROMA_PERSIST_DIR.exists():
        print("No existing collection to reset")
        return True

    # Get confirmation
    if confirm:
        response = input(
            f"\n⚠️  This will delete all data in collection '{config.CHROMA_COLLECTION_NAME}'.\n"
            f"   Persist directory: {config.CHROMA_PERSIST_DIR}\n"
            f"   Continue? (yes/no): "
        )
        if response.lower() not in ["yes", "y"]:
            print("Reset cancelled")
            return False

    # Delete the persist directory
    try:
        print(f"Deleting {config.CHROMA_PERSIST_DIR}...")
        shutil.rmtree(config.CHROMA_PERSIST_DIR)
        print("✓ Collection reset successfully")
        return True
    except Exception as e:
        print(f"✗ Failed to reset collection: {e}")
        return False


def get_collection_stats() -> dict:
    """Get statistics about the current collection.

    Returns:
        Dictionary with collection statistics.
    """
    try:
        vectorstore = get_vectorstore()

        # Get the underlying collection
        collection = vectorstore._collection

        # Get count
        count = collection.count()

        # Try to get metadata distribution
        chunk_types = {}
        spaces = {}

        # Sample some documents to get stats
        if count > 0:
            sample_size = min(count, 100)
            results = collection.peek(sample_size)

            if results and 'metadatas' in results:
                for metadata in results['metadatas']:
                    # Count chunk types
                    chunk_type = metadata.get('chunk_type', 'unknown')
                    chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1

                    # Count spaces
                    space = metadata.get('space_key', 'unknown')
                    spaces[space] = spaces.get(space, 0) + 1

        return {
            'total_documents': count,
            'chunk_types': chunk_types,
            'spaces': spaces,
            'persist_directory': str(config.CHROMA_PERSIST_DIR),
            'collection_name': config.CHROMA_COLLECTION_NAME,
            'embedding_model': config.EMBEDDING_MODEL_NAME,
        }

    except Exception as e:
        return {
            'error': str(e),
            'total_documents': 0,
        }


def _clean_metadata(metadata: dict) -> dict:
    """Clean metadata to ensure all values are Chroma-compatible primitives.

    Chroma only supports: str, int, float, bool

    Args:
        metadata: Original metadata dictionary.

    Returns:
        Cleaned metadata dictionary.
    """
    cleaned = {}

    for key, value in metadata.items():
        if value is None:
            # Skip None values
            continue
        elif isinstance(value, (str, int, float, bool)):
            # Already a primitive
            cleaned[key] = value
        elif isinstance(value, (list, tuple)):
            # Convert lists to comma-separated strings
            cleaned[key] = ", ".join(str(v) for v in value)
        elif isinstance(value, dict):
            # Convert dicts to JSON string
            import json
            cleaned[key] = json.dumps(value)
        else:
            # Convert everything else to string
            cleaned[key] = str(value)

    return cleaned


def search_documents(
    query: str,
    k: int = None,
    filter_dict: dict = None
) -> list[Document]:
    """Search for documents in the vector store.

    Args:
        query: Search query string.
        k: Number of results to return (default: config.RETRIEVAL_K).
        filter_dict: Optional metadata filters.

    Returns:
        List of Document objects.
    """
    if k is None:
        k = config.RETRIEVAL_K

    vectorstore = get_vectorstore()

    if filter_dict:
        results = vectorstore.similarity_search(query, k=k, filter=filter_dict)
    else:
        results = vectorstore.similarity_search(query, k=k)

    return results
