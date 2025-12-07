import pytest
from fastapi import status
from auth import create_access_token
from datetime import timedelta
from typing import Dict, Any

SECRET_KEY = "test_secret"
ALGORITHM = "HS256"


@pytest.fixture(scope="module")
def contact_id_setter() -> Dict[str, Any]:
    """Словник для зберігання ID контакту, створеного в одному тесті, для використання в інших."""
    return {"id": None}


@pytest.fixture
def auth_token(auth_user_data):
    """Фікстура для створення токена авторизації."""
    token = create_access_token(
        data={"sub": auth_user_data.email},
        expires_delta=timedelta(hours=1).total_seconds(),
    )
    return f"Bearer {token}"


def test_create_contact_success(client, auth_token, contact_data, contact_id_setter):
    """Тестує успішне створення контакту."""

    response = client.post(
        "/contacts/", json=contact_data, headers={"Authorization": auth_token}
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == contact_data["email"]
    assert "id" in data

    contact_id_setter["id"] = data["id"]


def test_create_contact_duplicate_email(client, auth_token, contact_data):
    """Тестує створення контакту з існуючим email."""

    client.post("/contacts/", json=contact_data, headers={"Authorization": auth_token})

    response = client.post(
        "/contacts/", json=contact_data, headers={"Authorization": auth_token}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already exists" in response.json()["detail"]


def test_read_contacts_success(client, auth_token):
    """Тестує отримання списку контактів."""

    response = client.get("/contacts/", headers={"Authorization": auth_token})

    assert response.status_code == status.HTTP_200_OK
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1  # Мінімум один контакт


def test_read_contact_found(client, auth_token, contact_id_setter):
    """Тестує отримання контакту за ID."""

    response = client.get(
        f"/contacts/{contact_id_setter["id"]}", headers={"Authorization": auth_token}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == contact_id_setter["id"]


def test_update_contact_success(client, auth_token, contact_id_setter):
    """Тестує успішне оновлення контакту."""

    update_data = {
        "first_name": "Updated",
        "last_name": "Name",
        "email": "updated@example.com",
        "phone_number": "9998887776",
        "birthday": "1995-05-05",
    }

    response = client.put(
        f"/contacts/{contact_id_setter["id"]}",
        json=update_data,
        headers={"Authorization": auth_token},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["first_name"] == "Updated"
    assert data["phone_number"] == "9998887776"


def test_delete_contact_success(client, auth_token, contact_id_setter):
    """Тестує успішне видалення контакту."""

    response = client.delete(
        f"/contacts/{contact_id_setter["id"]}", headers={"Authorization": auth_token}
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT

    response_check = client.get(
        f"/contacts/{contact_id_setter["id"]}", headers={"Authorization": auth_token}
    )
    assert response_check.status_code == status.HTTP_404_NOT_FOUND


def test_access_unauthorized(client):
    """Тестує доступ до захищеного роута без токена."""

    response = client.get("/contacts/")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == "Not authenticated"
