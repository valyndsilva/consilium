"""FastAPI app: lifespan-managed checkpointer, health endpoint, routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.ai_budget import load_limits
from api.db.checkpointer import open_checkpointer
from api.graph.graph import build_graph
from api.mcp.server import mcp_server
from api.routes.consults import router as consults_router
from api.routes.keep_alive import router as keep_alive_router

mcp_app = mcp_server.streamable_http_app(streamable_http_path="/")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # A limit that cannot be read stops the deploy, not the first visitor.
    load_limits()
    # The MCP session manager needs its own startup, run inside this app's
    # lifespan since mounting alone doesn't trigger a sub-app's lifespan.
    async with (
        mcp_app.router.lifespan_context(mcp_app),
        open_checkpointer() as checkpointer,
    ):
        app.state.graph = build_graph(checkpointer)
        yield


app = FastAPI(title="Consilium", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://consilium-alpha.vercel.app",
        "https://consilium.valynsilva.com",
    ],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(consults_router)
app.include_router(keep_alive_router)
app.mount("/mcp", mcp_app)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
