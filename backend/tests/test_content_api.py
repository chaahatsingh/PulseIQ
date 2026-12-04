SAMPLE_POST = {
    "source": "reddit",
    "source_post_id": "abc123",
    "author": "test_user",
    "text": "Markets rallied today after the Fed announcement.",
    "url": "https://reddit.com/r/finance/abc123",
    "language": "en",
    "published_at": "2026-12-01T10:00:00",
}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_content(client):
    response = client.post("/api/v1/content", json=SAMPLE_POST)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["source_post_id"] == "abc123"
    assert body["topic_id"] is None


def test_duplicate_source_post_id_returns_409(client):
    client.post("/api/v1/content", json=SAMPLE_POST)
    response = client.post("/api/v1/content", json=SAMPLE_POST)
    assert response.status_code == 409


def test_get_content_by_id(client):
    created = client.post("/api/v1/content", json=SAMPLE_POST).json()
    response = client.get(f"/api/v1/content/{created['id']}")
    assert response.status_code == 200
    assert response.json()["text"] == SAMPLE_POST["text"]


def test_get_missing_content_returns_404(client):
    assert client.get("/api/v1/content/999").status_code == 404


def test_list_content_paginates(client):
    for index in range(3):
        client.post("/api/v1/content", json={**SAMPLE_POST, "source_post_id": f"post{index}"})
    assert len(client.get("/api/v1/content").json()) == 3
    assert len(client.get("/api/v1/content?limit=2").json()) == 2


def test_invalid_payload_returns_422(client):
    response = client.post("/api/v1/content", json={"source": "reddit"})
    assert response.status_code == 422
