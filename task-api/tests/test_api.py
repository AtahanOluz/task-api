import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    # Her test kendi geçici bellek-içi veritabanını kullanır
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth_headers(client, username="alice", password="secret123"):
    client.post("/auth/register", json={"username": username, "password": password})
    r = client.post("/auth/login", data={"username": username, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# ---------- Kimlik doğrulama ----------

def test_register_and_duplicate(client):
    r = client.post("/auth/register", json={"username": "alice", "password": "secret123"})
    assert r.status_code == 201
    assert r.json()["username"] == "alice"
    assert "password" not in r.json()

    r = client.post("/auth/register", json={"username": "alice", "password": "secret123"})
    assert r.status_code == 409


def test_register_validation(client):
    r = client.post("/auth/register", json={"username": "al", "password": "short"})
    assert r.status_code == 422


def test_login_wrong_password(client):
    client.post("/auth/register", json={"username": "alice", "password": "secret123"})
    r = client.post("/auth/login", data={"username": "alice", "password": "wrong-pass"})
    assert r.status_code == 401


def test_tasks_require_token(client):
    assert client.get("/tasks").status_code == 401
    r = client.get("/tasks", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


# ---------- Görevler ----------

def test_create_and_list_tasks(client):
    h = auth_headers(client)
    r = client.post("/tasks", json={"title": "Write tests", "priority": "high"}, headers=h)
    assert r.status_code == 201
    assert r.json()["done"] is False

    r = client.get("/tasks", headers=h)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["title"] == "Write tests"


def test_filter_by_done_and_priority(client):
    h = auth_headers(client)
    a = client.post("/tasks", json={"title": "A", "priority": "high"}, headers=h).json()
    client.post("/tasks", json={"title": "B", "priority": "low"}, headers=h)
    client.patch(f"/tasks/{a['id']}", json={"done": True}, headers=h)

    done = client.get("/tasks", params={"done": True}, headers=h).json()
    assert [t["title"] for t in done] == ["A"]

    low = client.get("/tasks", params={"priority": "low"}, headers=h).json()
    assert [t["title"] for t in low] == ["B"]


def test_update_task(client):
    h = auth_headers(client)
    t = client.post("/tasks", json={"title": "Old"}, headers=h).json()
    r = client.patch(f"/tasks/{t['id']}", json={"title": "New", "done": True}, headers=h)
    assert r.status_code == 200
    assert r.json()["title"] == "New"
    assert r.json()["done"] is True


def test_delete_task(client):
    h = auth_headers(client)
    t = client.post("/tasks", json={"title": "Temp"}, headers=h).json()
    assert client.delete(f"/tasks/{t['id']}", headers=h).status_code == 204
    assert client.get(f"/tasks/{t['id']}", headers=h).status_code == 404


def test_users_cannot_see_each_others_tasks(client):
    alice = auth_headers(client, "alice")
    bob = auth_headers(client, "bobby")
    t = client.post("/tasks", json={"title": "Secret"}, headers=alice).json()

    assert client.get(f"/tasks/{t['id']}", headers=bob).status_code == 404
    assert client.delete(f"/tasks/{t['id']}", headers=bob).status_code == 404
    assert client.get("/tasks", headers=bob).json() == []


def test_task_validation(client):
    h = auth_headers(client)
    assert client.post("/tasks", json={"title": ""}, headers=h).status_code == 422
    r = client.post("/tasks", json={"title": "x", "priority": "urgent"}, headers=h)
    assert r.status_code == 422
