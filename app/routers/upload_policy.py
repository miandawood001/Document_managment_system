from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin_user
from app.models.user import User
from app.schemas.upload_policy import UploadPolicyOut, UploadPolicyUpdate
from app.services import upload_policy_service

router = APIRouter(prefix="/admin/upload-policy", tags=["Admin - Upload Policy"])


@router.get("/", response_model=UploadPolicyOut)
def get_upload_policy(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: see the current upload rules."""
    return upload_policy_service.get_policy(db)


@router.put("/", response_model=UploadPolicyOut)
def set_upload_policy(
    data: UploadPolicyUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: change allowed file types, max size, and how long
    an upload link stays valid before it expires."""
    return upload_policy_service.update_policy(db, data)