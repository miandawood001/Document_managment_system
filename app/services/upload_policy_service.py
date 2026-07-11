import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.upload_policy import UploadPolicy
from app.schemas.upload_policy import UploadPolicyUpdate
from app.utils.file_handler import create_presigned_upload_post

POLICY_ID = 1  # singleton row


def get_policy(db: Session) -> UploadPolicy:
    """Fetch the current rules. If none exist yet, create sensible defaults."""
    policy = db.query(UploadPolicy).filter(UploadPolicy.id == POLICY_ID).first()
    if not policy:
        policy = UploadPolicy(id=POLICY_ID)
        db.add(policy)
        db.commit()
        db.refresh(policy)
    return policy


def update_policy(db: Session, data: UploadPolicyUpdate) -> UploadPolicy:
    """Admin-only: change the allowed file types / size / link lifetime / deadline."""
    policy = get_policy(db)
    policy.allowed_extensions = ",".join(data.allowed_extensions)
    policy.max_file_size_mb = data.max_file_size_mb
    policy.link_expiry_seconds = data.link_expiry_seconds
    # Strip timezone info so it compares cleanly with datetime.utcnow() later.
    policy.upload_deadline = data.upload_deadline.replace(tzinfo=None) if data.upload_deadline else None
    db.commit()
    db.refresh(policy)
    return policy


def request_presigned_upload(db: Session, filename: str, content_type: str) -> dict:
    """
    Called when a normal user wants to upload a document.
    Checks the global deadline first, then the extension against the
    admin's rules, then asks S3 for a temporary, restricted upload link.
    """
    policy = get_policy(db)

    if policy.upload_deadline and datetime.utcnow() > policy.upload_deadline:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Uploads are closed. The deadline was {policy.upload_deadline.isoformat()}.",
        )

    allowed = {ext.strip().lower() for ext in policy.allowed_extensions.split(",") if ext.strip()}

    ext = Path(filename).suffix.lower()
    if ext not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' is not allowed. Allowed types: {sorted(allowed)}",
        )

    stored_filename = f"documents/{uuid.uuid4().hex}{ext}"
    max_bytes = policy.max_file_size_mb * 1024 * 1024

    presigned = create_presigned_upload_post(
        stored_filename=stored_filename,
        content_type=content_type,
        max_bytes=max_bytes,
        expires_in=policy.link_expiry_seconds,
    )

    return {
        "url": presigned["url"],
        "fields": presigned["fields"],
        "stored_filename": stored_filename,
        "expires_in_seconds": policy.link_expiry_seconds,
    }