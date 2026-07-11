from pydantic import BaseModel, ConfigDict
from datetime import datetime


class PublicLinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    token: str
    is_active: bool
    created_at: datetime
    url: str