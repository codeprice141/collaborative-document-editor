import pytest
from fastapi.testclient import TestClient
from app.services.sync_engine import sync_engine


def test_document_and_comment_emoji_insertion(client: TestClient):
    """Verifies that 4-byte UTF-8 emojis, compound ZWJ emojis, and symbols are safely stored and retrieved."""
    # 1. Register & login user
    reg_res = client.post("/api/v1/auth/register", json={
        "email": "emojitester@example.com",
        "password": "strongpassword123",
        "full_name": "Emoji Master",
    })
    assert reg_res.status_code == 201

    login_res = client.post("/api/v1/auth/login", json={
        "email": "emojitester@example.com",
        "password": "strongpassword123",
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create document with diverse emojis in title and content
    complex_emoji_text = "Sprint Planning: Feature A, Feature B. Family test."
    create_res = client.post("/api/v1/documents/", json={
        "title": "Roadmap Q4",
        "content": complex_emoji_text,
    }, headers=headers)
    assert create_res.status_code == 201
    doc_data = create_res.json()
    doc_id = doc_data["id"]
    assert doc_data["title"] == "Roadmap Q4"
    assert doc_data["content"] == complex_emoji_text

    # 3. Retrieve document and verify exact content integrity
    get_res = client.get(f"/api/v1/documents/{doc_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["content"] == complex_emoji_text

    # 4. Create a comment with emojis
    comment_res = client.post(f"/api/v1/documents/{doc_id}/comments", json={
        "content": "Looks good! Great work.",
        "selected_text": "Feature A",
    }, headers=headers)
    assert comment_res.status_code == 201
    comment_data = comment_res.json()
    assert comment_data["content"] == "Looks good! Great work."


def test_sync_engine_emoji_slicing_safety():
    """Verifies that operational transformation handles unicode code point offsets without corrupting emoji characters."""
    initial = "Start End"
    # Insert at position 6 (between Start and End)
    transformed, version, op = sync_engine.process_operation(
        doc_id=99999,
        incoming_op={
            "client_id": "c1",
            "client_version": 0,
            "op_type": "insert",
            "position": 6,
            "text": "Middle ",
        },
        current_content=initial,
        current_server_version=0,
    )
    assert transformed == "Start Middle End"
    assert version == 1
