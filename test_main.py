"""API contract and JWT validation tests."""
import datetime
import jwt
import pytest
from main import APP

EMAIL = "learner@example.com"
SECRET = "local-unit-test-secret-not-for-production"

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    APP.config.update(TESTING=True)
    with APP.test_client() as client:
        yield client

def issue(client):
    response = client.post("/auth", json={"email": EMAIL, "password": "example-password"})
    assert response.status_code == 200
    assert isinstance(response.json["token"], str)
    return response.json["token"]

def test_health(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json == "Healthy"

def test_auth(client):
    token = issue(client)
    claims = jwt.decode(token, SECRET, algorithms=["HS256"])
    assert claims["email"] == EMAIL
    assert "password" not in claims
    assert claims["exp"] > claims["nbf"]

def test_contents(client):
    response = client.get("/contents", headers={"Authorization": "Bearer " + issue(client)})
    assert response.status_code == 200
    assert response.json["email"] == EMAIL
    assert set(response.json) == {"email", "exp", "nbf"}

@pytest.mark.parametrize("body", [{}, {"email": EMAIL}, {"password": "pwd"}, {"email": "", "password": "pwd"}, ["not-an-object"]])
def test_bad_auth(client, body):
    assert client.post("/auth", json=body).status_code == 400

@pytest.mark.parametrize("header", [None, "invalid", "Bearer invalid.token.value"])
def test_unauthorized(client, header):
    headers = {"Authorization": header} if header else {}
    assert client.get("/contents", headers=headers).status_code == 401

def test_expired_token(client):
    now = datetime.datetime.now(datetime.timezone.utc)
    token = jwt.encode({"email": EMAIL, "nbf": now - datetime.timedelta(days=2),
                        "exp": now - datetime.timedelta(days=1)}, SECRET, algorithm="HS256")
    assert client.get("/contents", headers={"Authorization": "Bearer " + token}).status_code == 401

def test_wrong_signature(client):
    now = datetime.datetime.now(datetime.timezone.utc)
    token = jwt.encode({"email": EMAIL, "nbf": now,
                        "exp": now + datetime.timedelta(hours=1)}, "different-signing-secret-not-valid", algorithm="HS256")
    assert client.get("/contents", headers={"Authorization": "Bearer " + token}).status_code == 401
