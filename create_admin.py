"""
Run once from project root: python create_admin.py
"""
import sys
from getpass import getpass

from app.database import SessionLocal, Base, engine
from app.models import user, document, public_link  # noqa: F401
from app.models.user import User, RoleEnum
from app.utils.security import hash_password


def main():
    Base.metadata.create_all(bind=engine)  # safety net if migrations haven't run yet
    db = SessionLocal()

    email = input("Admin email: ").strip()
    if db.query(User).filter(User.email == email).first():
        print(f"A user with email '{email}' already exists. Aborting.")
        sys.exit(1)

    password = getpass("Admin password: ")
    confirm = getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match. Aborting.")
        sys.exit(1)

    full_name = input("Full name (optional): ").strip() or None

    admin = User(
        email=email,
        hashed_password=hash_password(password),
        full_name=full_name,
        role=RoleEnum.admin,
    )
    db.add(admin)
    db.commit()
    print(f"Admin account created: {email}")


if __name__ == "__main__":
    main()