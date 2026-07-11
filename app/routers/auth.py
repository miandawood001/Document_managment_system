from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_current_admin_user
from app.models.user import User
from app.schemas.user import UserCreate, UserOut, Token
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """Public signup — always creates a normal user (never admin)."""
    return auth_service.register_user(db, user_in)


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """ONE login endpoint for everyone — user or admin, same table, same check."""
    user = auth_service.authenticate_user(db, form_data.username, form_data.password)
    token = auth_service.create_token_for_user(user)
    return Token(access_token=token, role=user.role)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Either a user or an admin can call this to check who they are."""
    return current_user


@router.post("/create-admin", response_model=UserOut, status_code=201)
def create_admin(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: an existing admin creates another admin account."""
    return auth_service.create_admin_user(db, user_in)