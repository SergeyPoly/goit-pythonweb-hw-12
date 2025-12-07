import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, get_db
from main import app
from models import User, Role
from datetime import date


SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Створює сесію та закриває її після тесту."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Створює та очищає таблиці перед/після тестування."""
    print("Setting up test database...")
    Base.metadata.create_all(bind=engine)
    yield
    print("Dropping test database...")
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def client():
    """TestClient для імітації запитів."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def test_user_data():
    """Дані для реєстрації користувача."""
    return {
        "email": "test_integration@example.com",
        "username": "IntegrationTester",
        "password": "SecurePassword123",
    }


@pytest.fixture
def auth_user_data(test_user_data):
    """Дані для авторизованого користувача після реєстрації."""
    db = TestingSessionLocal()
    user = User(
        email=test_user_data["email"],
        username=test_user_data["username"],
        password="$2b$12$...",
        confirmed=True,
        role=Role.user,
        created_at=date.today(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


@pytest.fixture
def auth_admin_data(test_user_data):
    """Створення користувача-адміністратора."""
    db = TestingSessionLocal()
    admin = User(
        email="admin@test.com",
        username="TestAdmin",
        password="$2b$12$...",
        confirmed=True,
        role=Role.admin,
        created_at=date.today(),
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    db.close()
    return admin


@pytest.fixture
def contact_data():
    """Дані для створення контакту."""
    return {
        "first_name": "Test",
        "last_name": "Contact",
        "email": "testcontact@example.com",
        "phone_number": "1234567890",
        "birthday": "1990-01-01",
        "additional_data": "Test info",
    }
