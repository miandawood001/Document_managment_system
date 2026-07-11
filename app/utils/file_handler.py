"""
utils/file_handler.py
----------------------
Handles saving/deleting files — now in an S3 bucket instead of on this
server's disk.
"""

import uuid
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from fastapi import UploadFile, HTTPException, status

from app.config import settings

s3_client = boto3.client(
    "s3",
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    region_name=settings.AWS_REGION,
)


def validate_file(file: UploadFile) -> None:
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}",
        )


def save_upload_file(file: UploadFile) -> tuple[str, str]:
    validate_file(file)

    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    contents = file.file.read()
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size is {settings.MAX_FILE_SIZE_MB}MB.",
        )

    ext = Path(file.filename).suffix.lower()
    stored_filename = f"documents/{uuid.uuid4().hex}{ext}"

    try:
        s3_client.put_object(
            Bucket=settings.S3_BUCKET_NAME,
            Key=stored_filename,
            Body=contents,
            ContentType=file.content_type or "application/octet-stream",
        )
    except ClientError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to upload file to S3: {e}",
        )

    return stored_filename, file.filename


def delete_file(stored_filename: str) -> None:
    try:
        s3_client.delete_object(Bucket=settings.S3_BUCKET_NAME, Key=stored_filename)
    except ClientError:
        pass


def create_presigned_upload_post(
    stored_filename: str,
    content_type: str,
    max_bytes: int,
    expires_in: int,
) -> dict:
    """
    Generates a presigned POST: a URL + a dict of form 'fields'.
    The BROWSER (not our server) will send the actual file bytes
    straight to S3 using these.

    The `Conditions` list is S3's way of enforcing rules on the
    upload itself - S3 will reject the upload if these don't match,
    even though our server never saw the file:
      - content type must match exactly what we agreed on
      - file size must be between 1 byte and max_bytes
    """
    try:
        response = s3_client.generate_presigned_post(
            Bucket=settings.S3_BUCKET_NAME,
            Key=stored_filename,
            Fields={"Content-Type": content_type},
            Conditions=[
                {"Content-Type": content_type},
                ["content-length-range", 1, max_bytes],
            ],
            ExpiresIn=expires_in,
        )
    except ClientError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate upload link: {e}",
        )
    return response  # {"url": "...", "fields": {...}}


def object_exists(stored_filename: str) -> bool:
    """Checks S3 to confirm a file was actually uploaded before we
    trust the client and save a database record for it."""
    try:
        s3_client.head_object(Bucket=settings.S3_BUCKET_NAME, Key=stored_filename)
        return True
    except ClientError:
        return False


def get_presigned_url(stored_filename: str, download_filename: str) -> str:
    """
    Generates a temporary, secure link (valid for S3_PRESIGNED_URL_EXPIRY
    seconds) so someone can download this PRIVATE file without needing
    AWS credentials themselves.
    """
    try:
        url = s3_client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": settings.S3_BUCKET_NAME,
                "Key": stored_filename,
                "ResponseContentDisposition": f'attachment; filename="{download_filename}"',
            },
            ExpiresIn=settings.S3_PRESIGNED_URL_EXPIRY,
        )
    except ClientError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate download link: {e}",
        )
    return url