from contextlib import asynccontextmanager

from fastapi import FastAPI
import httpx
from api.document import router as document_router
from api.chunk import router as chunk_router
from api.chat import router as chat_router
from api.slack import router as slack_router
from service.slack import whoami

import logging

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
app.include_router(chat_router, prefix="/api")
app.include_router(slack_router, prefix="/api")


