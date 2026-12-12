import logging

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import service.embedding_ai
import service.chat_ai
from db.db import SessionLocal
from db.models import Chunk
from schemas.chat import ChatMessage


async def fetch_chat_response(chat_request: str, client: httpx.AsyncClient, db: AsyncSession):
    query_vector = await service.embedding_ai.fetch_embedding(chat_request, client)
    result = await db.scalars(
        select(Chunk).order_by(Chunk.vector_content.cosine_distance(query_vector)).limit(5)
    )
    chunks = result.all()
    retrievals = [chunk.content for chunk in chunks]
    print(retrievals)

    if not chunks:
        return "I couldn't find documentation to answer that"

    return await service.chat_ai.chat(chat_request, retrievals, client,)


async def generate_chat_response(chat: list[ChatMessage], client: httpx.AsyncClient, bot_user_id: str):
    query_vector = await service.embedding_ai.fetch_embedding(chat[-1].text, client)
    async with SessionLocal() as db:
        result = await db.scalars(
            select(Chunk).order_by(Chunk.vector_content.cosine_distance(query_vector)).limit(5)
        )
        chunks = result.all()
        retrievals = [chunk.content for chunk in chunks]
        logging.info(f"retrievals: {retrievals}")

    if not chunks:
        return "I couldn't find documentation to answer that"

    return await service.chat_ai.chat_thread(chat, retrievals, client, bot_user_id)

