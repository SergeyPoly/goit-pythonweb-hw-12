from sqlalchemy.orm import Session
from datetime import datetime
from models import User
from schemas import UserSchema
from typing import Optional, cast
from auth import get_password_hash


def get_user_by_email(email: str, db: Session) -> Optional[User]:
    """
    Отримує користувача з бази даних за його електронною поштою.

    Params
    ------
    email : str
        Електронна пошта користувача для пошуку.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    User or None
        Об'єкт користувача або None, якщо користувача не знайдено.
    """
    return db.query(User).filter(User.email == email).first()


def create_user(body: UserSchema, hashed_password: str, db: Session) -> User:
    """
    Створює нового користувача в базі даних.

    Params
    ------
    body : UserSchema
        Pydantic-схема з даними нового користувача (ім'я, пошта).
    hashed_password : str
        Захешований пароль користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    User
        Створений об'єкт користувача з бази даних.
    """
    new_user = User(
        username=body.username,
        email=body.email,
        password=hashed_password,
        created_at=datetime.now(),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def confirm_user_email(email: str, db: Session) -> Optional[User]:
    """
    Підтверджує електронну пошту користувача, встановлюючи поле `confirmed` на True.

    Params
    ------
    email : str
        Електронна пошта користувача, якого потрібно підтвердити.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    User or None
        Оновлений об'єкт користувача, якщо підтвердження відбулося,
        або початковий об'єкт (якщо вже підтверджений), або None, якщо користувача не знайдено.
    """
    user = get_user_by_email(email, db)
    if user and not user.confirmed:
        user.confirmed = True
        db.commit()
        db.refresh(user)
        return user
    return user


def update_user_avatar(email: str, url: str, db: Session) -> Optional[User]:
    """
    Оновлює поле 'avatar' користувача за його електронною поштою.

    Params
    ------
    email : str
        Email користувача, чий аватар потрібно оновити.
    url : str
        Новий URL-адреса аватара.
    db : Session
        Сесія бази даних.

    Returns
    -------
    User or None
        Оновлений об'єкт користувача або None, якщо користувача не знайдено.
    """
    db_user = db.query(User).filter(User.email == email).first()

    if db_user:
        db_user.avatar = url
        db.commit()
        db.refresh(db_user)
        return db_user

    return None


def update_password(email: str, new_password: str, db: Session) -> Optional[User]:
    """
    Хешує та оновлює пароль користувача за його email.
    """
    user = db.query(User).filter(User.email == email).first()

    if user:
        user.password = get_password_hash(new_password)
        db.commit()
        db.refresh(user)
        return user

    return None
