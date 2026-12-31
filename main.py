import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from api.chunk import router as chunk_router
from api.document import router as document_router
from api.slack import router as slack_router
from service.slack import whoami

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient() as http_client:
        app.state.http_client = http_client
        app.state.bot_user_id = await whoami(app.state.http_client)
        yield
app = FastAPI(lifespan=lifespan)

app.include_router(document_router, prefix="/api")
app.include_router(chunk_router, prefix="/api")
app.include_router(slack_router, prefix="/api")


