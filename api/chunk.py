import logging
import service.chunk

from fastapi import APIRouter, Depends, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from db.db import get_db

router = APIRouter(prefix="/chunks", tags=["chunks"])

@router.put("")
async def recreate_chunks(request: Request, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    logging.info(f"recreate chunks request")
    background_tasks.add_task(service.chunk.refresh_chunks, db, request.app.state.ollama_client)
    logging.info(f"scheduled recreate chunks")
    return ""
