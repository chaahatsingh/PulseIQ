from tests.test_content_api import SAMPLE_POST


def test_create_and_list_topics(client):
    response = client.post("/api/v1/topics", json={"name": "Stock Market", "category": "finance"})
    assert response.status_code == 201
    client.post("/api/v1/topics", json={"name": "AI", "category": "technology"})

    assert len(client.get("/api/v1/topics").json()) == 2
    finance_topics = client.get("/api/v1/topics?category=finance").json()
    assert [topic["name"] for topic in finance_topics] == ["Stock Market"]


def test_duplicate_topic_returns_409(client):
    client.post("/api/v1/topics", json={"name": "AI", "category": "technology"})
    response = client.post("/api/v1/topics", json={"name": "AI", "category": "technology"})
    assert response.status_code == 409


def test_topic_content(client):
    topic = client.post("/api/v1/topics", json={"name": "Stock Market", "category": "finance"}).json()
    client.post("/api/v1/content", json={**SAMPLE_POST, "topic_id": topic["id"]})
    client.post("/api/v1/content", json={**SAMPLE_POST, "source_post_id": "untagged"})

    response = client.get(f"/api/v1/topics/{topic['id']}/content")
    assert response.status_code == 200
    assert [item["source_post_id"] for item in response.json()] == [SAMPLE_POST["source_post_id"]]


def test_missing_topic_content_returns_404(client):
    assert client.get("/api/v1/topics/999/content").status_code == 404
