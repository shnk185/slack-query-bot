import logging

import httpx
import re
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import service.embedding_ai
from db.db import SessionLocal
from db.models import Document, Chunk

CHUNK_CHAR_SIZE = 2000
OVERLAP_PERCENT = 25

async def get_all_chunk_ids(db: AsyncSession) -> list[int]:
    stmt = select(Document.id)
    result = await db.scalars(stmt)
    return list(result.all())


async def chunk_by_section(document_text):
    buffer = ""
    res = []
    for line in document_text.split('\n'):
        if line.startswith("#") or line.startswith("##") or line.startswith("###") or line.startswith("####") or line.startswith("#####"):
            if buffer != '':
                res.append(buffer)
            buffer = line
        else:
            buffer += line + "\n"
    if buffer != "":
        res.append(buffer)
    return res

async def heading(split):
    return split.split("\n")[0]


async def heading_level(split: str):
    if split.startswith("#####"):
        return 5
    elif split.startswith("####"):
        return 4
    elif split.startswith("###"):
        return 3
    elif split.startswith("##"):
        return 2
    elif split.startswith("#"):
        return 1
    return -1

async def structured_chunks(content):
    top_level_splits = await chunk_by_section(content)
    splits_with_metadata = []
    for split in top_level_splits:
        splits_with_metadata.append({"heading_level": await heading_level(split), "text": split, "heading": await heading(split)})

    res = []
    headings = ["", "", "", "", "", "", ""]
    prev_level = splits_with_metadata[0]["heading_level"]
    headings[prev_level] = splits_with_metadata[0]["heading"]
    buffer = splits_with_metadata[0]["text"]
    prev = ""
    for split in splits_with_metadata[1:]:
        if len(split["text"]) + len(buffer) < CHUNK_CHAR_SIZE and prev_level <= split["heading_level"]:
            headings[split["heading_level"]] = split["heading"]
            for i in range(split["heading_level"]+1, len(headings)):
                headings[i] = ""
            prev_level = split["heading_level"]
            buffer += split["text"]
        else:
            res.append(prev + buffer)
            headings[split["heading_level"]] = split["heading"]
            for i in range(split["heading_level"]+1, len(headings)):
                headings[i] = ""
            prev = '>'.join(headings)
            buffer = split["text"]
            prev_level = split["heading_level"]
    return res


async def refresh_chunks(client: httpx.AsyncClient):
    async with SessionLocal() as db:
        list_ids = await get_all_chunk_ids(db)
        for doc_id in list_ids:
            doc = await db.get(Document, doc_id)
            if doc is None:
                raise ValueError("Doc does not exist")
            chunks = await structured_chunks(doc.content)
            for i, chunk in enumerate(chunks):
                vector = await service.embedding_ai.fetch_embedding(chunk, client)
                chunk_data = Chunk(document_id=doc_id, sequence_number=i, content=chunk, vector_content=vector, length=len(chunk))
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




