from pydantic import BaseModel
from datetime import datetime

class DocumentOut(BaseModel):
    id: int
    filename: str
    status: str
    page_count: int
    created_at: datetime
    class Config:
        from_attributes = True

class AskRequest(BaseModel):
    question: str
    document_id: int | None = None
