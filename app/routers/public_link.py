from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.public_link import PublicLinkOut
from app.services import public_link_service
from app.services.public_link_service import build_public_url
from app.utils.file_handler import get_presigned_url

router = APIRouter(tags=["Public Links"])


@router.post("/documents/{document_id}/public-link", response_model=PublicLinkOut)
def create_public_link(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create (or fetch existing) shareable link — only works if the document is approved."""
    link = public_link_service.create_public_link(db, document_id, current_user.id)
    return PublicLinkOut(
        id=link.id, document_id=link.document_id, token=link.token,
        is_active=link.is_active, created_at=link.created_at, url=build_public_url(link.token),
    )


@router.delete("/documents/{document_id}/public-link", status_code=204)
def revoke_public_link(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    public_link_service.revoke_public_link(db, document_id, current_user.id)


@router.get("/public/{token}")
def view_public_document(token: str, db: Session = Depends(get_db)):
    """
    Public, NO-auth endpoint — anyone with the link/token gets redirected
    to a temporary S3 download link for the document.
    """
    doc = public_link_service.resolve_public_link(db, token)
    url = get_presigned_url(doc.stored_filename, doc.original_filename)
    return RedirectResponse(url)