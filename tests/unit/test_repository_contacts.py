import pytest
from repositories import contacts as contacts_repository
from models import Contact
from datetime import date
from unittest.mock import MagicMock


def test_create_contact(mock_session, mock_user, contact_create_schema):
    """Тестує успішне створення контакту."""

    result = contacts_repository.create_contact(
        contact_create_schema, mock_user, mock_session
    )

    mock_session.add.assert_called_once()
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()

    added_contact = mock_session.add.call_args[0][0]
    assert added_contact.user_id == mock_user.id
    assert added_contact.email == contact_create_schema.email


def test_get_contacts_success(mock_session, mock_query, mock_user, mock_contact):
    """Тестує отримання списку контактів з пагінацією."""

    mock_query.all.return_value = [mock_contact, MagicMock(spec=Contact)]

    contacts = contacts_repository.get_contacts(0, 10, mock_user, mock_session)

    assert len(contacts) == 2
    mock_query.filter.assert_called_once()
    mock_query.offset.assert_called_once_with(0)
    mock_query.limit.assert_called_once_with(10)


def test_get_contact_found(mock_session, mock_query, mock_user, mock_contact):
    """Тестує отримання одного контакту за ID."""

    mock_query.first.return_value = mock_contact

    contact = contacts_repository.get_contact(1, mock_user, mock_session)

    assert contact is mock_contact
    mock_query.filter.assert_called_once()


def test_get_contact_not_found(mock_session, mock_query, mock_user):
    """Тестує випадок, коли контакт не знайдено."""

    mock_query.first.return_value = None

    contact = contacts_repository.get_contact(999, mock_user, mock_session)

    assert contact is None


def test_update_contact_success(
    mocker, mock_session, mock_user, mock_contact, contact_update_schema
):
    """Тестує успішне оновлення контакту."""

    mocker.patch("repositories.contacts.get_contact", return_value=mock_contact)

    result = contacts_repository.update_contact(
        1, contact_update_schema, mock_user, mock_session
    )

    assert result is not None

    assert result.last_name == "Doe"
    assert result.phone_number == "1112223334"
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()


def test_update_contact_not_found(
    mocker, mock_session, mock_user, contact_update_schema
):
    """Тестує оновлення, коли контакт не знайдено."""

    mocker.patch("repositories.contacts.get_contact", return_value=None)

    result = contacts_repository.update_contact(
        999, contact_update_schema, mock_user, mock_session
    )

    assert result is None
    mock_session.commit.assert_not_called()


def test_delete_contact_success(mocker, mock_session, mock_user, mock_contact):
    """Тестує успішне видалення контакту."""

    mocker.patch("repositories.contacts.get_contact", return_value=mock_contact)

    result = contacts_repository.delete_contact(1, mock_user, mock_session)

    assert result is mock_contact
    mock_session.delete.assert_called_once_with(mock_contact)
    mock_session.commit.assert_called_once()


def test_delete_contact_not_found(mocker, mock_session, mock_user):
    """Тестує видалення, коли контакт не знайдено."""

    mocker.patch("repositories.contacts.get_contact", return_value=None)

    result = contacts_repository.delete_contact(999, mock_user, mock_session)

    assert result is None
    mock_session.delete.assert_not_called()
    mock_session.commit.assert_not_called()


def test_search_contacts(mock_session, mock_query, mock_user, mock_contact):
    """Тестує пошук контактів за запитом."""

    mock_query.all.return_value = [mock_contact]

    contacts = contacts_repository.search_contacts("John", mock_user, mock_session)

    assert len(contacts) == 1
    mock_query.filter.assert_called_once()


def test_get_upcoming_birthdays_found(
    mocker, mock_session, mock_query, mock_user, mock_contact
):
    """Тестує отримання контактів з найближчими днями народження."""

    mocker.patch("repositories.contacts._check_birthday", return_value=True)

    mock_query.all.return_value = [mock_contact, MagicMock(spec=Contact)]

    birthdays = contacts_repository.get_upcoming_birthdays(mock_user, mock_session)

    assert len(birthdays) == 2


def test_check_birthday_upcoming():
    """Тестує внутрішню функцію _check_birthday: ДН через 5 днів."""
    today = date(2025, 12, 7)
    in_7_days = date(2025, 12, 14)
    contact_date = date(1990, 12, 12)

    result = contacts_repository._check_birthday(contact_date, today, in_7_days)
    assert result is True


def test_check_birthday_passed(mocker):
    """Тестує внутрішню функцію _check_birthday: ДН вже минув (повинно перескочити на наступний рік)."""
    today = date(2025, 1, 1)
    in_7_days = date(2025, 1, 8)
    contact_date = date(1990, 12, 25)
    mocker.patch("repositories.contacts.date", MagicMock(today=lambda: today))

    contact_date_passed = date(1990, 1, 1)

    result = contacts_repository._check_birthday(contact_date_passed, today, in_7_days)
    assert result is True

    today_c = date(2025, 12, 10)
    in_7_days_c = date(2025, 12, 17)
    contact_date_c = date(1990, 12, 5)

    result_c = contacts_repository._check_birthday(contact_date_c, today_c, in_7_days_c)
    assert result_c is False
    today_new_year = date(2025, 12, 30)
    in_7_days_new_year = date(2026, 1, 6)
    contact_date_new_year = date(1990, 1, 3)

    result_ny = contacts_repository._check_birthday(
        contact_date_new_year, today_new_year, in_7_days_new_year
    )
    assert result_ny is True
