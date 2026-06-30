import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password, verify_password
from app.models.user import User


logger = logging.getLogger(__name__)

DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"
DEFAULT_ADMIN_FULL_NAME = "Administrator"
DEFAULT_ADMIN_ROLE = "root"


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str) -> User | None:
    normalized_username = username.strip()
    return db.query(User).filter(User.username == normalized_username).first()


def has_any_user(db: Session) -> bool:
    return db.query(User.id).first() is not None


def create_default_admin_if_empty(db: Session) -> User | None:
    if has_any_user(db):
        return None

    admin = User(
        username=DEFAULT_ADMIN_USERNAME,
        password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
        full_name=DEFAULT_ADMIN_FULL_NAME,
        role=DEFAULT_ADMIN_ROLE,
        is_active=True,
        must_change_password=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def ensure_default_admin_on_startup() -> None:
    db = SessionLocal()
    try:
        admin = create_default_admin_if_empty(db)
        if admin:
            logger.warning(
                "Created default admin account. Username: %s",
                DEFAULT_ADMIN_USERNAME,
            )
    except SQLAlchemyError as exc:
        db.rollback()
        logger.warning("Could not seed default admin account: %s", exc)
    finally:
        db.close()


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def change_user_password(db: Session, user: User, new_password: str) -> User:
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

