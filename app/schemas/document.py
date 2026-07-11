from pydantic import BaseModel, ConfigDict
from datetime import datetime
from app.models.document import DocumentStatus


class DocumentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    title: str
    description: str | None
    original_filename: str
    status: DocumentStatus
    review_comment: str | None
    created_at: datetime
    updated_at: datetime


class DocumentReviewUpdate(BaseModel):
    """Shared with the admin side — approve/reject."""
    status: DocumentStatus
    review_comment: str | None = None