"""
main.py
-------
Run: uvicorn app.main:app --reload
Docs: http://127.0.0.1:8000/docs

NOTE: table creation is handled by Alembic migrations, not this file.
Run `alembic upgrade head` before starting the app the first time.
"""

from fastapi import FastAPI
from app.config import settings
from app.models import user, document, public_link, upload_policy  # noqa: F401
from app.routers import (
    auth,
    document as document_router,
    public_link as public_link_router,
    upload_policy as upload_policy_router,
)

app = FastAPI(title=settings.APP_NAME)

app.include_router(auth.router)
app.include_router(document_router.router)
app.include_router(public_link_router.router)
app.include_router(upload_policy_router.router)


@app.get("/")
def root():
    return {"message": f"{settings.APP_NAME} is running"}