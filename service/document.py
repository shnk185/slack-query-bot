from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile

from db.models import Document
from schemas.document import DocumentResponse


async def create_document(file: UploadFile, db: AsyncSession):
    contents = await file.read()
    doc = Document(content=contents.decode("utf-8-sig"))
    db.add(doc)
    await db.flush()
    await db.commit()
    return DocumentResponse(id=doc.id, content=doc.content)
