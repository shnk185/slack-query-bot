import logging
import service.chunk

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from db.db import get_db
from schemas.chat import ChatRequest
import service.chat

router = APIRouter(prefix="/chat", tags=["chunks"])

@router.post("")
async def chat(chat_request: ChatRequest, request: Request, db: AsyncSession = Depends(get_db)):
    logging.info(f"received chat query {chat_request.query}")
    response = await service.chat.fetch_chat_response(chat_request.query, request.app.state.ollama_client, db)
    logging.info(f"scheduled recreate chunks")
    return response
