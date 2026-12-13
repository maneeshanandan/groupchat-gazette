from __future__ import annotations

from fastapi.testclient import TestClient

from .conftest import upload


def recovery_token(client: TestClient, chat_id: str) -> str:
    r = client.post(f"/api/chats/{chat_id}/recovery")
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    assert isinstance(token, str) and len(token) >= 40
    return token


def test_owner_gets_a_stable_token_that_is_stored_hashed_and_encrypted(client: TestClient, tmp_path) -> None:
    chat = upload(client, "ios_group.txt")
    token = recovery_token(client, chat["id"])
    assert recovery_token(client, chat["id"]) == token

    raw = (tmp_path / "data" / "app.db").read_bytes() + b"".join(
        p.read_bytes() for p in (tmp_path / "data").glob("app.db-wal")
    )
    assert token.encode() not in raw


def test_non_owner_cannot_get_the_token(client: TestClient) -> None:
    chat = upload(client)
    other = TestClient(client.app)
    assert other.post(f"/api/chats/{chat['id']}/recovery").status_code == 404


def test_recovery_moves_the_chat_to_the_new_session(client: TestClient) -> None:
    chat = upload(client, "ios_group.txt")
    token = recovery_token(client, chat["id"])

    fresh = TestClient(client.app)  # a browser with no session cookie yet
    r = fresh.post("/api/recover", json={"token": token})
    assert r.status_code == 200, r.text
    assert r.json() == {"chat_id": chat["id"]}
    assert "gg_session" in fresh.cookies
    assert [c["id"] for c in fresh.get("/api/chats").json()["chats"]] == [chat["id"]]
    assert fresh.get(f"/api/chats/{chat['id']}/stats").status_code == 200

    # The old session loses it; the same link keeps working for the new owner.
    assert client.get(f"/api/chats/{chat['id']}").status_code == 404
    assert client.get("/api/chats").json() == {"chats": []}
    assert recovery_token(fresh, chat["id"]) == token


def test_recovery_into_an_existing_session_keeps_its_chats(client: TestClient) -> None:
    first = upload(client, "ios_group.txt")
    token = recovery_token(client, first["id"])
    other = TestClient(client.app)
    second = upload(other)
    assert other.post("/api/recover", json={"token": token}).status_code == 200
    assert {c["id"] for c in other.get("/api/chats").json()["chats"]} == {first["id"], second["id"]}


def test_invalid_tokens_are_rejected(client: TestClient) -> None:
    upload(client)
    assert client.post("/api/recover", json={"token": "x" * 43}).status_code == 404
    assert client.post("/api/recover", json={"token": "é" * 30}).status_code == 404
    assert client.post("/api/recover", json={"token": "short"}).status_code == 422
    assert client.post("/api/recover", json={}).status_code == 422


def test_expired_chat_cannot_be_recovered(client: TestClient) -> None:
    chat = upload(client)
    token = recovery_token(client, chat["id"])
    store = client.app.state.app_state.store
    with store.db.tx() as conn:
        conn.execute("UPDATE chats SET expires_at = '2000-01-01T00:00:00+00:00' WHERE id = ?", (chat["id"],))
    assert TestClient(client.app).post("/api/recover", json={"token": token}).status_code == 404


def test_deleting_the_chat_removes_its_recovery_token(client: TestClient) -> None:
    chat = upload(client)
    token = recovery_token(client, chat["id"])
    assert client.delete(f"/api/chats/{chat['id']}").status_code == 204
    store = client.app.state.app_state.store
    assert store.db.fetchone("SELECT 1 FROM chat_recovery WHERE chat_id = ?", (chat["id"],)) is None
    assert TestClient(client.app).post("/api/recover", json={"token": token}).status_code == 404
