from sqlalchemy.orm import Session
from datetime import date, timedelta
from typing import List, cast, Optional

from models import Contact, User
from schemas import ContactCreate, ContactUpdate


def create_contact(contact: ContactCreate, user: User, db: Session) -> Contact:
    """
    Створює новий контакт у базі даних, прив'язаний до вказаного користувача.

    Params
    ------
    contact : ContactCreate
        Pydantic-схема з даними нового контакту.
    user : User
        Об'єкт користувача, який створює контакт.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    Contact
        Створений об'єкт контакту з бази даних.
    """
    db_contact = Contact(**contact.model_dump(), user_id=user.id)
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


def get_contacts(skip: int, limit: int, user: User, db: Session) -> List[Contact]:
    """
    Отримує список контактів поточного користувача з пагінацією.

    Params
    ------
    skip : int
        Кількість записів, які потрібно пропустити (зсув).
    limit : int
        Максимальна кількість записів для повернення.
    user : User
        Об'єкт поточного користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    list[Contact]
        Список об'єктів контактів.
    """
    return (
        db.query(Contact)
        .filter(Contact.user_id == user.id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_contact(contact_id: int, user: User, db: Session) -> Optional[Contact]:
    """
    Отримує один контакт за його ідентифікатором, якщо він належить вказаному користувачу.

    Params
    ------
    contact_id : int
        Ідентифікатор контакту.
    user : User
        Об'єкт поточного користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    Contact or None
        Об'єкт контакту або None, якщо контакт не знайдено або він не належить користувачу.
    """
    return (
        db.query(Contact)
        .filter(Contact.user_id == user.id, Contact.id == contact_id)
        .first()
    )


def update_contact(
    contact_id: int, contact: ContactUpdate, user: User, db: Session
) -> Optional[Contact]:
    """
    Оновлює існуючий контакт, що належить користувачу.

    Params
    ------
    contact_id : int
        Ідентифікатор контакту для оновлення.
    contact : ContactUpdate
        Pydantic-схема з оновленими даними.
    user : User
        Об'єкт поточного користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    Contact or None
        Оновлений об'єкт контакту або None, якщо контакт не знайдено.
    """
    db_contact = get_contact(contact_id, user, db)

    if db_contact:
        for key, value in contact.model_dump(exclude_unset=True).items():
            setattr(db_contact, key, value)

        db.commit()
        db.refresh(db_contact)

    return db_contact


def delete_contact(contact_id: int, user: User, db: Session) -> Optional[Contact]:
    """
    Видаляє контакт із бази даних, якщо він належить користувачу.

    Params
    ------
    contact_id : int
        Ідентифікатор контакту для видалення.
    user : User
        Об'єкт поточного користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    Contact or None
        Видалений об'єкт контакту (перед commit) або None, якщо контакт не знайдено.
    """
    db_contact = get_contact(contact_id, user, db)

    if db_contact:
        db.delete(db_contact)
        db.commit()

    return db_contact


def search_contacts(query: str, user: User, db: Session) -> List[Contact]:
    """
    Шукає контакти користувача за збігом імен, прізвищ чи email (регістронезалежно).

    Params
    ------
    query : str
        Рядок для пошуку (мін. 3 символи).
    user : User
        Об'єкт поточного користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    list[Contact]
        Список контактів, що відповідають пошуковому запиту.
    """
    contacts = (
        db.query(Contact)
        .filter(Contact.user_id == user.id)
        .filter(
            (Contact.first_name.ilike(f"%{query}%"))
            | (Contact.last_name.ilike(f"%{query}%"))
            | (Contact.email.ilike(f"%{query}%"))
        )
        .all()
    )
    return contacts


def _check_birthday(contact_date: date, today: date, in_7_days: date) -> bool:
    """
    Внутрішня допоміжна функція: перевіряє, чи припадає день народження на найближчі 7 днів.

    Params
    ------
    contact_date : date
        Дата народження контакту.
    today : date
        Поточна дата.
    in_7_days : date
        Дата через 7 днів.

    Returns
    -------
    bool
        True, якщо день народження знаходиться в діапазоні [today, in_7_days], False в іншому випадку.
    """
    if contact_date is None:
        return False

    # Обчислюємо дату народження цього року
    birthday_this_year = contact_date.replace(year=today.year)

    # Якщо день народження цього року вже пройшов, перевіряємо наступний рік
    if birthday_this_year < today:
        birthday_this_year = birthday_this_year.replace(year=today.year + 1)

    return today <= birthday_this_year <= in_7_days


def get_upcoming_birthdays(user: User, db: Session) -> List[Contact]:
    """
    Отримує контакти користувача, чий день народження припадає на найближчі 7 днів.

    Params
    ------
    user : User
        Об'єкт поточного користувача.
    db : Session
        Сесія бази даних SQLAlchemy.

    Returns
    -------
    list[Contact]
        Список контактів із днями народження, що наближаються.
    """
    today = date.today()
    in_7_days = today + timedelta(days=7)

    all_contacts = db.query(Contact).filter(Contact.user_id == user.id).all()

    upcoming_birthdays = [
        contact
        for contact in all_contacts
        if _check_birthday(cast(date, contact.birthday), today, in_7_days)
    ]
    return upcoming_birthdays
