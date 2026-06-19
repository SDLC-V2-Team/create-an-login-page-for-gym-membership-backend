"""Database access helpers for User records."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserRegister
from app.security import hash_password


def get_user_by_username(db: Session, username: str) -> User | None:
    """Fetch a user by username."""
    return db.execute(select(User).where(User.username == username)).scalar_one_or_none()


def get_user_by_email(db: Session, email: str) -> User | None:
    """Fetch a user by email."""
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()


def create_user(db: Session, payload: UserRegister) -> User:
    """Persist a new user with a bcrypt-hashed password."""
    user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
