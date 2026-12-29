from fastapi.testclient import TestClient

from app.main import app


def test_docs_page_is_served():
    response = TestClient(app).get("/docs")

    assert response.status_code == 200
