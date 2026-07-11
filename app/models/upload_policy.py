from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from app.database import Base


class UploadPolicy(Base):
    """
    Beginner note: this table will only ever have ONE row (id=1).
    It's basically a "settings" row the admin can update any time,
    instead of hardcoding rules in config.py (which would need a
    server restart to change).
    """
    __tablename__ = "upload_policies"

    id = Column(Integer, primary_key=True, index=True)

    # Comma-separated, e.g. ".pdf,.doc,.docx,.jpg,.jpeg,.png"
    allowed_extensions = Column(String, nullable=False, default=".pdf,.doc,.docx,.jpg,.jpeg,.png")

    max_file_size_mb = Column(Integer, nullable=False, default=10)

    # How many seconds an upload link stays valid after it's generated.
    # e.g. 300 = 5 minutes. After this, S3 itself will reject the upload.
    link_expiry_seconds = Column(Integer, nullable=False, default=300)

    # Optional global cutoff date. After this, no one (not even with a
    # valid presigned link) should be able to upload. None = no deadline.
    upload_deadline = Column(DateTime, nullable=True)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)