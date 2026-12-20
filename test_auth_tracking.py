from fastapi.testclient import TestClient

import database
from main import app


def test_signup_recommendation_history_and_admin_access(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "careeswift.sqlite3")
    monkeypatch.setenv("CAREE_ADMIN_PASSWORD", "a-strong-local-admin-password")

    with TestClient(app) as client:
        rejected_signup = client.post(
            "/auth/signup",
            json={
                "name": "Student Example",
                "email": "student@example.com",
                "password": "a-strong-student-password",
                "consent": False,
            },
        )
        assert rejected_signup.status_code == 400

        signup = client.post(
            "/auth/signup",
            json={
                "name": "Student Example",
                "email": "student@example.com",
                "password": "a-strong-student-password",
                "consent": True,
            },
        )
        assert signup.status_code == 200
        assert signup.json()["user"]["email"] == "student@example.com"

        recommendations = client.post(
            "/recommend?top_k=3",
            json={
                "gender": "F",
                "stream": "Arts",
                "english": 85,
                "history": 75,
                "knowledge_score": 8,
                "knowledge_completed": True,
                "quiz_answers": {"A sample question": "A sample answer"},
            },
        )
        assert recommendations.status_code == 200
        assert recommendations.json()["success"] is True
        assert client.get("/admin/users").status_code == 401

        admin_login = client.post(
            "/admin/login",
            json={"password": "a-strong-local-admin-password"},
        )
        assert admin_login.status_code == 200

        users = client.get("/admin/users").json()
        assert users["total_users"] == 1
        user_id = users["users"][0]["id"]

        detail = client.get(f"/admin/users/{user_id}").json()
        assert detail["recommendations"][0]["quiz_answers"] == {
            "A sample question": "A sample answer"
        }
        saved_recommendation = detail["recommendations"][0]["recommendations"][0]
        assert saved_recommendation["course"]
        assert 0 <= saved_recommendation["displayed_match_percent"] <= 100
        event_types = {event["event_type"] for event in detail["events"]}
        assert {"signup", "recommendations_generated", "quiz_completed"} <= event_types
