import logging

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import service.embedding_ai
from db.models import Document, Chunk

CHUNK_CHAR_SIZE = 500
OVERLAP_PERCENT = 25

async def get_all_chunk_ids(db: AsyncSession) -> list[int]:
    stmt = select(Document.id)
    result = await db.scalars(stmt)
    return list(result.all())


async def refresh_chunks(db: AsyncSession, client: httpx.AsyncClient):
    # load the documents one by one
    # chunk using method
    # save in db with one column as text and other as some embedding
    list_ids = await get_all_chunk_ids(db)
    for doc_id in list_ids:
        doc = await db.get(Document, doc_id)
        if doc is None:
            raise ValueError("Doc does not exist")

        chunks = await chunk_with_overlap(doc.content)
        for i, chunk in enumerate(chunks):
            vector = await service.embedding_ai.fetch_embedding(chunk, client)
            chunk_data = Chunk(document_id=doc_id, sequence_number=i, content=chunk, vector_content=vector)
            db.add(chunk_data)
            await db.flush()
            await db.commit()
            logging.info(f"saved chunk: {chunk_data.id}")

    logging.info("saved all chunks in db")

async def slide_buffer(buffer: list[str]):
    rev = buffer[::-1]
    cur_len = 0
    req_len = (OVERLAP_PERCENT / 100) * CHUNK_CHAR_SIZE
    res = []
    for s in rev:
        res.append(s)
        cur_len += len(s)
        if cur_len >= req_len:
            break
    rev_res = res[::-1]
    return rev_res, cur_len

async def chunk_with_overlap(text: str):
    all_sentences = []
    text = text.split('\n')
    for line in text:
        sentences = line.split('.')
        for s in sentences:
            s = s.strip()
            if '' != s:
                all_sentences.append(s + ".")

    chunks = []
    cur_len = 0
    buffer = []
    added = True
    for sentence in all_sentences:
        cur_len += len(sentence)
        buffer.append(sentence)
        added = False
        if cur_len >= CHUNK_CHAR_SIZE:
            chunks.append(' '.join(buffer))
            buffer, cur_len = await slide_buffer(buffer)
            added = True

    if not added and cur_len > 0:
        chunks.append(' '.join(buffer))

    return chunks




