"""FastAPI app: lifespan-managed checkpointer, health endpoint, routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.db.checkpointer import open_checkpointer
from api.graph.graph import build_graph
from api.routes.consults import router as consults_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with open_checkpointer() as checkpointer:
        app.state.graph = build_graph(checkpointer)
        yield


app = FastAPI(title="Consilium", lifespan=lifespan)
app.include_router(consults_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
