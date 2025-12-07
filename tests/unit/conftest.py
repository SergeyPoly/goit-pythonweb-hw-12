import pytest
from unittest.mock import MagicMock
from models import User, Contact, Role
from schemas import ContactCreate, ContactUpdate
from datetime import datetime, date


@pytest.fixture()
def mock_session():
    """Фікстура для мокування сесії бази даних (db: Session)."""
    return MagicMock()


@pytest.fixture()
def mock_query(mock_session):
    """Фікстура для мокування ланцюга викликів запиту SQLAlchemy (db.query().filter()...)."""
    mock_query = MagicMock()
    mock_session.query.return_value = mock_query

    mock_query.filter.return_value = mock_query
    mock_query.offset.return_value = mock_query
    mock_query.limit.return_value = mock_query

    return mock_query


@pytest.fixture
def mock_user():
    """Фікстура для мокування об'єкта User."""
    return User(
        id=1,
        email="test@example.com",
        username="TestUser",
        password="hashed_password",
        confirmed=True,
        role=Role.user,
        created_at=datetime.now(),
    )


@pytest.fixture
def mock_contact():
    """Фікстура для мокування об'єкта Contact."""
    return Contact(
        id=1,
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="1234567890",
        birthday=date(1990, 1, 1),
        user_id=1,
    )


@pytest.fixture
def contact_create_schema():
    """Фікстура для схеми створення контакту."""
    return ContactCreate(
        first_name="Jane",
        last_name="Smith",
        email="jane.smith@example.com",
        phone_number="0987654321",
        birthday=date(1995, 5, 5),
    )


@pytest.fixture
def contact_update_schema():
    """Фікстура для схеми оновлення контакту."""
    return ContactUpdate(
        first_name="Jane",
        last_name="Doe",
        email="jane.doe@example.com",
        phone_number="1112223334",
        birthday=date(1995, 5, 5),
    )
