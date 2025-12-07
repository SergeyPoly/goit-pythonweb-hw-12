import pytest
from unittest.mock import MagicMock
from repositories import users as users_repository
from models import User
from schemas import UserSchema
from auth import get_password_hash


def test_get_user_by_email_found(mock_session, mock_query, mock_user):
    """Тестує успішне отримання користувача за email."""
    mock_query.first.return_value = mock_user

    result = users_repository.get_user_by_email("test@example.com", mock_session)

    assert result is mock_user
    mock_session.query.assert_called_once_with(User)
    mock_query.filter.assert_called_once()
    mock_query.first.assert_called_once()


def test_get_user_by_email_not_found(mock_session, mock_query):
    """Тестує випадок, коли користувача не знайдено."""
    mock_query.first.return_value = None

    result = users_repository.get_user_by_email("nonexistent@example.com", mock_session)

    assert result is None


def test_create_user(mock_session):
    """Тестує успішне створення нового користувача."""

    user_data = UserSchema(
        email="new@example.com", username="NewUser", password="securepassword"
    )
    hashed_pass = get_password_hash(user_data.password)

    created_user = MagicMock(spec=User, id=2, email=user_data.email)
    mock_session.refresh.side_effect = lambda x: created_user.id

    result = users_repository.create_user(user_data, hashed_pass, mock_session)

    mock_session.add.assert_called_once()
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()

    added_user = mock_session.add.call_args[0][0]
    assert added_user.email == "new@example.com"
    assert result is not None


def test_confirm_user_email_successful(mock_session, mock_query):
    """Тестує успішне підтвердження email."""

    user_to_confirm = MagicMock(spec=User, confirmed=False)
    mock_query.first.return_value = user_to_confirm

    result = users_repository.confirm_user_email(
        "unconfirmed@example.com", mock_session
    )

    assert result is user_to_confirm
    assert result is not None
    assert result.confirmed is True
    mock_session.commit.assert_called_once()
    mock_session.refresh.assert_called_once()


def test_confirm_user_email_already_confirmed(mock_session, mock_query):
    """Тестує випадок, коли email вже підтверджений."""

    user_confirmed = MagicMock(spec=User, confirmed=True)
    mock_query.first.return_value = user_confirmed

    result = users_repository.confirm_user_email("confirmed@example.com", mock_session)

    assert result is user_confirmed
    assert result is not None
    assert result.confirmed is True
    mock_session.commit.assert_not_called()
