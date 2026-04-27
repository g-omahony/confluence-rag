"""Chainlit chat UI entry point.

Usage:
    chainlit run app.py
"""

import asyncio
import sys

# Python 3.14 compatibility fix for anyio
if sys.version_info >= (3, 14):
    try:
        asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
    except Exception:
        pass

import chainlit as cl
from src.graph import get_graph
from src.indexing.vectorstore import get_collection_stats



@cl.on_chat_start
async def start():
    """Initialize the chat session."""
    # Load the graph once per session
    graph = get_graph()
    cl.user_session.set("graph", graph)

    # Get collection stats
    stats = get_collection_stats()
    total_docs = stats.get('total_documents', 0)

    if total_docs == 0:
        await cl.Message(
            content="⚠️ **No documents indexed yet.**\n\n"
                    "Please run the ingestion pipeline first:\n"
                    "```bash\npython ingest.py\n```"
        ).send()
        return

    # Welcome message
    welcome_msg = f"""# Welcome to Confluence RAG 🔍

I can answer questions about your indexed Confluence documentation.

**Indexed:** {total_docs:,} documents from {stats.get('collection_name', 'confluence_docs')}

**How it works:**
1. I search the vector store for relevant content
2. Rerank results for better accuracy
3. Answer strictly from the retrieved context
4. Provide source citations

Ask me anything about your documentation!"""

    await cl.Message(content=welcome_msg).send()


@cl.on_message
async def main(message: cl.Message):
    """Handle incoming messages."""
    # Get the graph from session
    graph = cl.user_session.get("graph")
    if not graph:
        await cl.Message(content="❌ Graph not initialized. Please refresh the page.").send()
        return

    query = message.content

    # Show a thinking message
    msg = cl.Message(content="")
    await msg.send()

    try:
        # Update with retrieval status
        msg.content = "🔍 Searching documentation..."
        await msg.update()

        # Run the graph
        initial_state = {
            "query": query,
            "retrieved_docs": [],
            "reranked_docs": [],
            "answer": "",
            "sources": [],
        }

        final_state = graph.invoke(initial_state)

        # Extract results
        answer = final_state["answer"]
        sources = final_state["sources"]

        # Update with answer
        msg.content = answer
        await msg.update()

        # Add sources as separate elements
        if sources:
            source_elements = []

            for i, source in enumerate(sources, 1):
                page_title = source.get("page_title", "Unknown")
                page_url = source.get("page_url", "")
                heading_paths = source.get("heading_paths", [])
                chunk_type = source.get("chunk_type", "prose")

                # Build source text
                source_text = f"**{page_title}**"

                if page_url:
                    source_text += f"\n🔗 [{page_url}]({page_url})"

                if heading_paths:
                    source_text += "\n\n**Sections:**"
                    for heading in heading_paths:
                        if heading and heading != "(root)":
                            source_text += f"\n- {heading}"

                source_text += f"\n\n*Type: {chunk_type}*"

                # Create source element
                source_element = cl.Text(
                    name=f"Source {i}: {page_title}",
                    content=source_text,
                    display="side"
                )
                source_elements.append(source_element)

            # Send sources
            msg.elements = source_elements
            await msg.update()

        else:
            # No sources found
            no_sources = cl.Text(
                name="No Sources",
                content="No relevant sources found in the documentation.",
                display="side"
            )
            msg.elements = [no_sources]
            await msg.update()

    except Exception as e:
        error_msg = f"❌ **Error processing your question:**\n\n```\n{str(e)}\n```"
        msg.content = error_msg
        await msg.update()

        # Log the error
        import traceback
        print(f"Error in chat: {e}")
        traceback.print_exc()


@cl.on_settings_update
async def setup_agent(settings):
    """Handle settings updates (if needed for future features)."""
    pass
