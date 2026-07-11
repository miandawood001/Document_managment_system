from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile

from app.models.document import Document, DocumentStatus
from app.schemas.document import DocumentUpdate
from app.utils.file_handler import save_upload_file, delete_file, object_exists

EDITABLE_STATUSES = {DocumentStatus.draft, DocumentStatus.rejected}


def _get_owned_document(db: Session, document_id: int, user_id: int) -> Document:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if doc.owner_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your document")
    return doc


def create_document(db: Session, owner_id: int, title: str, description: str | None, file: UploadFile) -> Document:
    stored_filename, original_filename = save_upload_file(file)

    doc = Document(
        owner_id=owner_id,
        title=title,
        description=description,
        stored_filename=stored_filename,
        original_filename=original_filename,
        status=DocumentStatus.draft,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def confirm_uploaded_document(
    db: Session,
    owner_id: int,
    stored_filename: str,
    original_filename: str,
    title: str,
    description: str | None,
) -> Document:
    """
    Used after a direct-to-S3 presigned-POST upload finishes.
    We double-check the file really is in S3 before trusting the
    client and creating a database record for it.
    """
    if not object_exists(stored_filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File not found in storage. Did the upload complete?",
        )

    doc = Document(
        owner_id=owner_id,
        title=title,
        description=description,
        stored_filename=stored_filename,
        original_filename=original_filename,
        status=DocumentStatus.draft,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_my_documents(db: Session, owner_id: int) -> list[Document]:
    return db.query(Document).filter(Document.owner_id == owner_id).order_by(Document.created_at.desc()).all()


def get_my_document(db: Session, document_id: int, owner_id: int) -> Document:
    return _get_owned_document(db, document_id, owner_id)


def update_document(db: Session, document_id: int, owner_id: int, data: DocumentUpdate) -> Document:
    doc = _get_owned_document(db, document_id, owner_id)

    if doc.status not in EDITABLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot edit a document in '{doc.status.value}' status",
        )

    if data.title is not None:
        doc.title = data.title
    if data.description is not None:
        doc.description = data.description

    if doc.status == DocumentStatus.rejected:
        doc.status = DocumentStatus.draft

    db.commit()
    db.refresh(doc)
    return doc


def replace_document_file(db: Session, document_id: int, owner_id: int, file: UploadFile) -> Document:
    doc = _get_owned_document(db, document_id, owner_id)

    if doc.status not in EDITABLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot replace file while status is '{doc.status.value}'",
        )

    old_stored_filename = doc.stored_filename
    stored_filename, original_filename = save_upload_file(file)

    doc.stored_filename = stored_filename
    doc.original_filename = original_filename
    if doc.status == DocumentStatus.rejected:
        doc.status = DocumentStatus.draft

    db.commit()
    db.refresh(doc)

    delete_file(old_stored_filename)
    return doc


def delete_document(db: Session, document_id: int, owner_id: int) -> None:
    doc = _get_owned_document(db, document_id, owner_id)

    if doc.status not in EDITABLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete a document in '{doc.status.value}' status",
        )

    stored_filename = doc.stored_filename
    db.delete(doc)
    db.commit()
    delete_file(stored_filename)


def submit_document(db: Session, document_id: int, owner_id: int) -> Document:
    doc = _get_owned_document(db, document_id, owner_id)

    if doc.status != DocumentStatus.draft:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only draft documents can be submitted (current: '{doc.status.value}')",
        )

    doc.status = DocumentStatus.under_review
    doc.review_comment = None
    db.commit()
    db.refresh(doc)
    return doc