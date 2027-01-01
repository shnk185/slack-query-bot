import logging

from fastapi import APIRouter, Request, BackgroundTasks

import service.chunk

router = APIRouter(prefix="/chunks", tags=["chunks"])

@router.put("")
async def recreate_chunks(request: Request, background_tasks: BackgroundTasks):
    logging.info(f"recreate chunks request")
    background_tasks.add_task(service.chunk.refresh_chunks, request.app.state.http_client)
    logging.info(f"scheduled recreate chunks")
    return ""
