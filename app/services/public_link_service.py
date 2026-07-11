import secrets
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.document import Document, DocumentStatus
from app.models.public_link import PublicLink
from app.config import settings


def build_public_url(token: str) -> str:
    return f"{settings.PUBLIC_BASE_URL}/public/{token}"


def create_public_link(db: Session, document_id: int, owner_id: int) -> PublicLink:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if doc.owner_id != owner_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your document")
    if doc.status != DocumentStatus.approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only approved documents can be shared publicly",
        )

    if doc.public_link:
        doc.public_link.is_active = True
        db.commit()
        db.refresh(doc.public_link)
        return doc.public_link

    link = PublicLink(document_id=doc.id, token=secrets.token_urlsafe(16))
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


def revoke_public_link(db: Session, document_id: int, owner_id: int) -> None:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc or doc.owner_id != owner_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if not doc.public_link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No public link exists")

    doc.public_link.is_active = False
    db.commit()


def resolve_public_link(db: Session, token: str) -> Document:
    link = db.query(PublicLink).filter(PublicLink.token == token, PublicLink.is_active == True).first()  # noqa: E712
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found or inactive")
    return link.document