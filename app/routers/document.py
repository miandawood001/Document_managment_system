from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.document import DocumentOut, DocumentUpdate
from app.schemas.upload_policy import PresignedUploadRequest, PresignedUploadOut, ConfirmUploadRequest
from app.services import document_service, upload_policy_service
from app.utils.file_handler import get_presigned_url

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/", response_model=DocumentOut, status_code=201)
def upload_document(
    title: str = Form(...),
    description: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a new document. Starts life in 'draft' status."""
    return document_service.create_document(db, current_user.id, title, description, file)


@router.post("/presigned-upload", response_model=PresignedUploadOut)
def request_presigned_upload(
    data: PresignedUploadRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Step 1 of the new upload flow.
    Ask for a temporary, restricted link to upload a file straight
    to S3. The file type is checked against whatever the admin has
    currently allowed. The returned link expires after the admin's
    configured time limit.
    """
    return upload_policy_service.request_presigned_upload(db, data.filename, data.content_type)


@router.post("/confirm-upload", response_model=DocumentOut, status_code=201)
def confirm_upload(
    data: ConfirmUploadRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Step 2 of the new upload flow.
    Call this AFTER the browser has successfully POSTed the file
    directly to S3 using the link from /presigned-upload. This saves
    the document record in our database.
    """
    return document_service.confirm_uploaded_document(
        db, current_user.id, data.stored_filename, data.original_filename, data.title, data.description
    )


@router.get("/", response_model=list[DocumentOut])
def list_my_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return document_service.list_my_documents(db, current_user.id)


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return document_service.get_my_document(db, document_id, current_user.id)


@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Redirects the browser to a temporary, secure S3 download link."""
    doc = document_service.get_my_document(db, document_id, current_user.id)
    url = get_presigned_url(doc.stored_filename, doc.original_filename)
    return RedirectResponse(url)


@router.put("/{document_id}", response_model=DocumentOut)
def update_document(
    document_id: int,
    data: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update title/description. Only allowed while draft or rejected."""
    return document_service.update_document(db, document_id, current_user.id, data)


@router.put("/{document_id}/file", response_model=DocumentOut)
def replace_document_file(
    document_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Replace the uploaded file itself. Only allowed while draft or rejected."""
    return document_service.replace_document_file(db, document_id, current_user.id, file)


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document_service.delete_document(db, document_id, current_user.id)


@router.post("/{document_id}/submit", response_model=DocumentOut)
def submit_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a draft document to the admin for review. Locks editing."""
    return document_service.submit_document(db, document_id, current_user.id)