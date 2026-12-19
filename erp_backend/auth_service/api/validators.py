from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import orm


def find_user_by_username(db: Session, username: str) -> orm.User | None:
    """Find a user by username."""
    return db.query(orm.User).filter(orm.User.username == username).first()


def find_user_by_username_or_email(db: Session, login: str) -> orm.User | None:
    """Find a user by username or email (case-sensitive match)."""
    return (
        db.query(orm.User)
        .filter(or_(orm.User.username == login, orm.User.email == login))
        .first()
    )


def find_duplicate_user(
    db: Session,
    email: str,
    username: str,
    exclude_user_id=None,
) -> orm.User | None:
    """Return a user if email or username is already taken."""
    query = db.query(orm.User).filter(
        or_(orm.User.email == email, orm.User.username == username)
    )
    if exclude_user_id is not None:
        query = query.filter(orm.User.user_id != exclude_user_id)
    return query.first()
