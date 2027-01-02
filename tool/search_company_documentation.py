import logging

import httpx
from sqlalchemy import select

import service.embedding_ai
import service.test_portal
from db.db import SessionLocal
from db.models import Chunk

TOOL_NAME = "search_company_documentation"
TOOL_DESCRIPTION = "searches company documentation given a text query. first one is closest match, second one next and so on"
TOOL_PARAMS = "query str mandatory"

async def execute(query: str, client: httpx.AsyncClient):
    gemma_query = f"task: search result | query: {query}"
    query_vector = await service.embedding_ai.fetch_embedding(gemma_query, client)
    async with SessionLocal() as db:
        result = await db.scalars(
            select(Chunk).order_by(Chunk.vector_content.cosine_distance(query_vector)).limit(20)
        )
        chunks = result.all()
        retrievals = [chunk.title + " " + chunk.content for chunk in chunks]
        logging.info(f"query: {query}, retrieval ids: {[chunk.id for chunk in chunks]}")
        logging.info(f"retrievals: {retrievals}")

    if not chunks:
        return ["I couldn't find documentation to answer that"]

    return {"retrievals": retrievals}


TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": TOOL_DESCRIPTION,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "search query string"},
            },
            "required": ["query"]
        }
    }
}