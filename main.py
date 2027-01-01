import asyncio
import logging
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from api.chunk import router as chunk_router
from api.document import router as document_router
from api.slack import router as slack_router
from service.slack import whoami, resume_unfinished_threads

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

LANG_GRAPH_DB_URL = os.environ["LANG_GRAPH_DB_URL"]

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient() as http_client, AsyncPostgresSaver.from_conn_string(LANG_GRAPH_DB_URL) as checkpointer:
        await checkpointer.setup()
        app.state.checkpointer = checkpointer
        app.state.http_client = http_client
        app.state.bot_user_id = await whoami(app.state.http_client)
        task = asyncio.create_task(resume_unfinished_threads(checkpointer, http_client, app.state.bot_user_id))
        yield
app = FastAPI(lifespan=lifespan)

@app.middleware("http")
async def log_requests(request, call_next):
    print(f"{request.method} {request.url.path} UA={request.headers.get('user-agent')}")
    return await call_next(request)

app.include_router(document_router, prefix="/api")
app.include_router(chunk_router, prefix="/api")
app.include_router(slack_router, prefix="/api")


