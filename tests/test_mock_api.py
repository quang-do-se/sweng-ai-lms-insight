from fastapi.testclient import TestClient

from lms_insight.mock_api import app


def test_api_requires_identity():
    client = TestClient(app)
    response = client.get("/api/canvas/enrollments", params={"student_id": "stu-1001", "section_id": "sec-101"})
    assert response.status_code == 401


def test_api_enforces_scope_for_all_sources():
    client = TestClient(app)
    for path in ("/api/canvas/enrollments", "/api/at/enrollment-logs", "/api/odin/enrollment"):
        response = client.get(path, params={"student_id": "stu-1001", "section_id": "sec-101"}, headers={"X-Demo-Admin": "demo-south"})
        assert response.status_code == 403
        assert "stu-1001" not in response.text


def test_authorized_canvas_and_logs():
    client = TestClient(app)
    params = {"student_id": "stu-1001", "section_id": "sec-101"}
    headers = {"X-Demo-Admin": "demo-north"}
    canvas = client.get("/api/canvas/enrollments", params=params, headers=headers)
    logs = client.get("/api/at/enrollment-logs", params=params, headers=headers)
    assert canvas.status_code == 200
    assert canvas.json()["enrollment"]["enrollment_state"] == "active"
    assert len(logs.json()["events"]) == 3


def test_missing_canvas_record_is_not_an_api_error():
    client = TestClient(app)
    response = client.get("/api/canvas/enrollments", params={"student_id": "stu-1004", "section_id": "sec-102"}, headers={"X-Demo-Admin": "demo-north"})
    assert response.status_code == 200
    assert response.json()["found"] is False


def test_odin_service_failure_is_explicit():
    client = TestClient(app)
    response = client.get("/api/odin/enrollment", params={"student_id": "stu-1005", "section_id": "sec-103"}, headers={"X-Demo-Admin": "demo-south"})
    assert response.status_code == 503
