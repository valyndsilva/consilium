"""MCP client for the specialty advocate: calls guideline retrieval over the
Model Context Protocol instead of importing api/retrieval/search.py
directly.

Connects to the same MCPServer instance defined in api/mcp/server.py via
InMemoryTransport rather than a real network round trip. That server is
also mounted at /mcp in api/main.py as a genuinely external-reachable MCP
endpoint (any MCP client, not just this one, can connect to it); the
in-memory path here is the same client/server protocol machinery
(ClientSession, tool discovery, structured content) without the fragility
of a service calling itself over HTTP.
"""

from mcp import ClientSession
from mcp.client._memory import InMemoryTransport
from pydantic import BaseModel

from api.mcp.server import mcp_server


class GuidelineExcerptResult(BaseModel):
    id: str
    text: str
    source_citation: str


async def lookup_guidelines(
    query: str, specialty: str, top_k: int = 3
) -> list[GuidelineExcerptResult]:
    async with (
        InMemoryTransport(mcp_server) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        result = await session.call_tool(
            "lookup_guidelines",
            {"query": query, "specialty": specialty, "top_k": top_k},
        )
    structured = result.structured_content
    rows = structured["result"] if structured and "result" in structured else []
    return [GuidelineExcerptResult(**row) for row in rows]
