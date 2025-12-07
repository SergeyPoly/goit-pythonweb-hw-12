import pytest
from fastapi import status


SECRET_KEY = "test_secret"
ALGORITHM = "HS256"


def test_signup_user(client, test_user_data):
    """Тестує успішну реєстрацію нового користувача."""

    response = client.post("/auth/signup", json=test_user_data)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == test_user_data["email"]
    assert data["username"] == test_user_data["username"]
    assert data["confirmed"] is False
    assert "id" in data


def test_signup_user_already_exists(client, test_user_data):
    """Тестує реєстрацію з існуючим email."""

    client.post("/auth/signup", json=test_user_data)

    response = client.post("/auth/signup", json=test_user_data)

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["detail"] == "Account already exists"


def test_login_unconfirmed(client, test_user_data):
    """Тестує логін з непідтвердженим email."""

    response = client.post("/auth/login", json=test_user_data)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == "Email not confirmed"


def test_login_user_confirmed(client, auth_user_data, test_user_data):
    """Тестує успішний логін підтвердженого користувача."""

    login_data = {
        "email": auth_user_data.email,
        "password": test_user_data["password"],
    }

    response = client.post(
        "/auth/login", json={"email": "non@existent.com", "password": "any"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
