import uuid
from fastapi.testclient import TestClient

def test_register_user(client: TestClient):
    response = client.post(
        "/auth/register",
        json={
            "username": f"testuser_register_{uuid.uuid4()}",
            "email": f"test_register_{uuid.uuid4()}@example.com",
            "password": "testpassword",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"].startswith("testuser_register_")
    assert "id" in data
