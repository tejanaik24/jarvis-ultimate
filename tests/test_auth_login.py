import uuid
from fastapi.testclient import TestClient

def test_login_for_access_token(client: TestClient):
    # First, register a user
    username = f"loginuser_token_{uuid.uuid4()}"
    email = f"login_token_{uuid.uuid4()}@example.com"
    password = "loginpassword"

    client.post(
        "/auth/register",
        json={
            "username": username,
            "email": email,
            "password": password,
        },
    )
    # Then, attempt to log in
    response = client.post(
        "/auth/token",
        data={
            "username": username,
            "password": password,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_for_access_token_invalid_credentials(client: TestClient):
    response = client.post(
        "/auth/token",
        data={
            "username": f"nonexistentuser_{uuid.uuid4()}",
            "password": "wrongpassword",
        },
    )
    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect username or password"}
