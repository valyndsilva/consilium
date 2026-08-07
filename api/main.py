"""FastAPI app: lifespan-managed checkpointer, health endpoint, routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db.checkpointer import open_checkpointer
from api.graph.graph import build_graph
from api.routes.consults import router as consults_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with open_checkpointer() as checkpointer:
        app.state.graph = build_graph(checkpointer)
        yield


app = FastAPI(title="Consilium", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    # Local dev only: the Next.js dev server on a different port. Phase 8's
    # deploy makes this the real Vercel origin, not a wildcard.
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)
app.include_router(consults_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
