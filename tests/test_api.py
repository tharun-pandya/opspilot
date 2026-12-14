"""API tests with a temporary SQLite database."""

import os
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.pop("GEMINI_API_KEY", None)

SCHEDULE_KEYS = {
    "run_id", "created_at", "strategy", "solver_status", "used_fallback",
    "plan_start", "metrics", "violations", "ops", "jobs", "downtimes",
}
METRIC_KEYS = {
    "weighted_tardiness", "total_tardiness", "late_jobs", "makespan",
    "utilisation", "average_flow_time",
}


@pytest.fixture(scope="module")
def client(small_predictor):
    from opspilot.api import db
    from opspilot.api.main import app, app_state

    db.Base.metadata.drop_all(db.engine)
    with TestClient(app) as test_client:
        app_state["predictor"] = small_predictor
        yield test_client


def test_basic_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    config = client.get("/config").json()
    assert set(config) == {
        "review_threshold", "families", "priorities", "machine_types",
        "work_minutes_per_day",
    }
    machine = client.get("/machines").json()[0]
    assert set(machine) == {"machine_id", "machine_type", "speed"}
    response = client.get("/config", headers={"Origin": "http://localhost:5173"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_latest_schedule_404_before_run(client):
    response = client.get("/schedule/latest")
    assert response.status_code == 404
    assert response.json()["detail"] == "No schedule yet. Run one first."


def test_upload_duplicate_and_patch(client, clean_image):
    with clean_image.open("rb") as handle:
        response = client.post("/documents", files={"file": (clean_image.name, handle)})
    assert response.status_code == 200
    body = response.json()
    assert set(body["fields"]) >= {"order_id", "customer", "quantity"}
    with clean_image.open("rb") as handle:
        duplicate = client.post("/documents", files={"file": (clean_image.name, handle)})
    assert duplicate.status_code == 409

    heavy = Path("data/generated/heavy/ORD-00002_B_heavy.png")
    if heavy.exists():
        with heavy.open("rb") as handle:
            second = client.post("/documents", files={"file": (heavy.name, handle)})
        assert second.status_code in (200, 409)
        target = second.json().get("order_id") if second.status_code == 200 else body["order_id"]
    else:
        target = body["order_id"]
    existing = client.get(f"/orders/{target}").json()
    issue = existing["issue_date"] or "2026-03-02"
    due = (date.fromisoformat(issue) + timedelta(days=7)).isoformat()
    patched = client.patch(
        f"/orders/{target}",
        json={
            "customer": "Aoba Manufacturing", "family": "gear", "quantity": 100,
            "priority": "high", "issue_date": issue, "due_date": due,
        },
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "accepted"
    review = client.get("/orders?status=needs_review")
    assert review.status_code == 200


def test_downtime_and_document_endpoints(client):
    created = client.post(
        "/machines/CUT-1/downtime",
        json={"machine_id": "CUT-1", "start_min": 5000, "end_min": 5050,
              "reason": "inspection"},
    )
    assert created.status_code == 200
    downtime_id = created.json()["id"]
    rows = client.get("/downtimes").json()
    assert any(item["id"] == downtime_id for item in rows)
    deleted = client.delete(f"/downtimes/{downtime_id}")
    assert deleted.status_code == 200
    assert client.delete(f"/downtimes/{downtime_id}").status_code == 404

    orders = client.get("/orders").json()
    if orders:
        order_id = orders[0]["order_id"]
        document = client.get(f"/orders/{order_id}/document")
        assert document.status_code == 200
        assert len(document.content) > 0
    assert client.get("/orders/ORD-99999/document").status_code == 404


def test_schedule_explain_and_runs(client):
    response = client.post(
        "/schedule/run", json={"strategy": "cpsat", "time_limit_seconds": 5}
    )
    assert response.status_code == 200
    body = response.json()
    assert set(body) == SCHEDULE_KEYS
    assert set(body["metrics"]) == METRIC_KEYS
    assert body["violations"] == []
    latest = client.get("/schedule/latest").json()
    assert latest["run_id"] == body["run_id"]
    runs = client.get("/schedule/runs?limit=10").json()
    assert runs[0]["id"] == body["run_id"]
    order_id = body["ops"][0]["order_id"]
    explanation = client.get(f"/explain/{order_id}")
    assert explanation.status_code == 200
    assert "minutes" in explanation.json()["text"]


def test_ask_without_key(client):
    response = client.post(
        "/ask", json={"question": "What if a machine misses two oil checks?"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["used_llm"] is False
    assert any(item["file"] == "machine_care.md" for item in body["passages"])
