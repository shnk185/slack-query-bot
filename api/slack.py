from fastapi import APIRouter, Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.background import BackgroundTasks

import service.slack
from db.db import get_db

router = APIRouter(prefix="/slack", tags=["documents"])

@router.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    valid_payload = await service.slack.verify_webhook_payload(request)
    response = ""
    if valid_payload:
        response = await service.slack.process_webhook(request, db, background_tasks)
    return response
