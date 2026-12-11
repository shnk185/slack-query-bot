from contextlib import asynccontextmanager

from fastapi import FastAPI
import httpx
from api.document import router as document_router
from api.chunk import router as chunk_router
from api.chat import router as chat_router
from service.embedding_ai import OLLAMA_URL


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(
        base_url=OLLAMA_URL,
        timeout=httpx.Timeout(600.0, connect=5.0),
    ) as client:
        app.state.ollama_client = client
        yield
app = FastAPI(lifespan=lifespan)

app.include_router(document_router, prefix="/api")
app.include_router(chunk_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


