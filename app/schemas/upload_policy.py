from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, field_validator


class UploadPolicyUpdate(BaseModel):
    """What the admin sends to change the rules."""
    allowed_extensions: list[str]  # e.g. [".pdf", ".docx", ".jpg"]
    max_file_size_mb: int
    link_expiry_seconds: int
    upload_deadline: datetime | None = None  # None = no global deadline

    @field_validator("allowed_extensions")
    @classmethod
    def normalize_extensions(cls, exts: list[str]) -> list[str]:
        cleaned = []
        for ext in exts:
            ext = ext.strip().lower()
            if not ext.startswith("."):
                ext = f".{ext}"
            cleaned.append(ext)
        if not cleaned:
            raise ValueError("At least one allowed extension is required")
        return cleaned

    @field_validator("max_file_size_mb")
    @classmethod
    def positive_size(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("max_file_size_mb must be positive")
        return v

    @field_validator("link_expiry_seconds")
    @classmethod
    def sane_expiry(cls, v: int) -> int:
        if not (30 <= v <= 3600):
            raise ValueError("link_expiry_seconds must be between 30 and 3600 (1 hour)")
        return v

    @field_validator("upload_deadline")
    @classmethod
    def deadline_must_be_future(cls, v: datetime | None) -> datetime | None:
        if v is not None:
            now = datetime.now(v.tzinfo) if v.tzinfo else datetime.utcnow()
            if v <= now:
                raise ValueError("upload_deadline must be in the future")
        return v


class UploadPolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    allowed_extensions: str
    max_file_size_mb: int
    link_expiry_seconds: int
    upload_deadline: datetime | None


class PresignedUploadRequest(BaseModel):
    """What the user sends to ask for an upload link."""
    filename: str
    content_type: str


class PresignedUploadOut(BaseModel):
    """
    What we hand back. The frontend uses `url` + `fields` to build a
    multipart form POST straight to S3 (see the example at the end).
    """
    url: str
    fields: dict
    stored_filename: str
    expires_in_seconds: int


class ConfirmUploadRequest(BaseModel):
    """What the user sends AFTER the direct-to-S3 upload succeeds,
    so we can save the document record in our own database."""
    stored_filename: str
    original_filename: str
    title: str
    description: str | None = None