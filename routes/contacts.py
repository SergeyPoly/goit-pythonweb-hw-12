from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, cast

from database import get_db
from models import Contact, User
from schemas import ContactCreate, ContactUpdate, ContactResponse
from auth import get_current_user
from repositories import (
    contacts as contacts_repository,
)

router = APIRouter(prefix="/contacts", tags=["Contacts"])


@router.post("/", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact(
    contact: ContactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Створює новий контакт для авторизованого користувача.

    Перевіряє наявність контакту з такою ж поштою для цього користувача перед створенням.

    Params
    ------
    contact : ContactCreate
        Дані нового контакту.
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач (Dependency Injection).

    Raises
    ------
    HTTPException
        400 BAD REQUEST: Контакт з цією поштою вже існує для користувача.

    Returns
    -------
    ContactResponse
        Створений об'єкт контакту (статус 201 CREATED).
    """
    # Логіка перевірки на дублікат залишена в роуті, оскільки вона викликає HTTPException
    db_contact = (
        db.query(Contact)
        .filter(Contact.email == contact.email, Contact.user_id == current_user.id)
        .first()
    )

    if db_contact:
        raise HTTPException(
            status_code=400,
            detail="Contact with this email already exists for this user",
        )

    new_contact = contacts_repository.create_contact(contact, current_user, db)
    return new_contact


@router.get("/", response_model=List[ContactResponse])
def read_contacts(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Отримує список усіх контактів поточного користувача з підтримкою пагінації.

    Params
    ------
    skip : int, optional
        Кількість записів, які потрібно пропустити. Default is 0.
    limit : int, optional
        Максимальна кількість записів для повернення. Default is 100.
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач.

    Returns
    -------
    list[ContactResponse]
        Список об'єктів контактів.
    """
    contacts = contacts_repository.get_contacts(skip, limit, current_user, db)
    return contacts


@router.get("/{contact_id}", response_model=ContactResponse)
def read_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Отримує контакт за його ідентифікатором, якщо він належить користувачу.

    Params
    ------
    contact_id : int
        Ідентифікатор контакту.
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач.

    Raises
    ------
    HTTPException
        404 NOT FOUND: Контакт не знайдено або він не належить користувачу.

    Returns
    -------
    ContactResponse
        Об'єкт контакту.
    """
    contact = contacts_repository.get_contact(contact_id, current_user, db)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@router.put("/{contact_id}", response_model=ContactResponse)
def update_contact(
    contact_id: int,
    contact: ContactUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Оновлює існуючий контакт за його ідентифікатором.

    Params
    ------
    contact_id : int
        Ідентифікатор контакту для оновлення.
    contact : ContactUpdate
        Оновлені дані контакту.
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач.

    Raises
    ------
    HTTPException
        404 NOT FOUND: Контакт не знайдено.

    Returns
    -------
    ContactResponse
        Оновлений об'єкт контакту.
    """
    updated_contact = contacts_repository.update_contact(
        contact_id, contact, current_user, db
    )

    if updated_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")

    return updated_contact


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Видаляє контакт за його ідентифікатором.

    Params
    ------
    contact_id : int
        Ідентифікатор контакту для видалення.
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач.

    Raises
    ------
    HTTPException
        404 NOT FOUND: Контакт не знайдено.

    Returns
    -------
    None
        Повертає пустий вміст (статус 204 NO CONTENT) у разі успіху.
    """
    deleted_contact = contacts_repository.delete_contact(contact_id, current_user, db)
    if deleted_contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")

    return None


@router.get("/search/", response_model=List[ContactResponse])
def search_contacts(
    query: str = Query(
        ..., min_length=3, description="Пошук за іменем, прізвищем чи email"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Здійснює пошук контактів користувача за іменем, прізвищем або email.

    Params
    ------
    query : str
        Рядок пошуку (мінімум 3 символи).
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач.

    Raises
    ------
    HTTPException
        404 NOT FOUND: Якщо не знайдено жодного контакту, що відповідає запиту.

    Returns
    -------
    list[ContactResponse]
        Список знайдених контактів.
    """
    contacts = contacts_repository.search_contacts(query, current_user, db)

    if not contacts:
        raise HTTPException(
            status_code=404, detail="No contacts found matching the query"
        )

    return contacts


@router.get("/birthdays/", response_model=List[ContactResponse])
def get_upcoming_birthdays(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Отримує список контактів користувача, у яких день народження припадає на найближчі 7 днів.

    Params
    ------
    db : Session
        Сесія бази даних SQLAlchemy.
    current_user : User
        Поточний авторизований користувач.

    Returns
    -------
    list[ContactResponse]
        Список контактів із днями народження, що наближаються.
    """
    upcoming_birthdays = contacts_repository.get_upcoming_birthdays(current_user, db)

    return upcoming_birthdays
