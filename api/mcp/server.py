"""MCP server exposing guideline retrieval as a tool.

Phase 4 built guideline retrieval as a plain function the advocate calls
directly (api/retrieval/search.py). Phase 7 serves that same lookup over the
Model Context Protocol instead, consumed by the advocate through
api/mcp/client.py rather than a Python import. The underlying pgvector query
and Voyage embedding call are unchanged; only how the advocate reaches them
is different. Mounted into the main FastAPI app at /mcp by api/main.py.
"""

import os

from mcp.server.mcpserver import MCPServer
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from api.retrieval.search import search_guidelines

mcp_server: MCPServer = MCPServer(
    name="consilium-guidelines",
    instructions=(
        "Look up published clinical guideline excerpts for a specialty, "
        "ranked by relevance to a drug query."
    ),
)


@mcp_server.tool()
async def lookup_guidelines(query: str, specialty: str, top_k: int = 3) -> list[dict]:
    """Return the top_k guideline excerpts for a specialty, ranked by
    relevance to query. Each result has id, text and source_citation."""
    voyage_key = os.environ["VOYAGE_AI_API_KEY"]
    database_url = os.environ["DATABASE_URL_DIRECT"]
    engine = create_async_engine(
        database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    )
    async with AsyncSession(engine) as session:
        excerpts = await search_guidelines(query, specialty, voyage_key, session, top_k)
    await engine.dispose()
    return [
        {"id": e.id, "text": e.text, "source_citation": e.source_citation}
        for e in excerpts
    ]
