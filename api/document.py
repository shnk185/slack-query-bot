import logging

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

import service.document
from db.db import get_db
from schemas.document import DocumentResponse

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("", response_model=DocumentResponse)
async def create_document(file: UploadFile, db: AsyncSession = Depends(get_db)):
    logging.info(f"create document request {file.filename}")
    response = await service.document.create_document(file, db)
    logging.info(f"created document id: {response.id} content: {response.content[:10]}")
    return response
