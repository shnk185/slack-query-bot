from pydantic import BaseModel

class DocumentResponse(BaseModel):
    id: int
    content: str