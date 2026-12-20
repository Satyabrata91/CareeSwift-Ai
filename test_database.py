from datetime import timedelta

import database


def test_user_auth_and_recommendation_history(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "careeswift.sqlite3")
    database.initialize_database()

    user = database.create_user(
        "Ada Student",
        "ada@example.com",
        "a-long-test-password",
        database.timestamp(),
    )
    saved_user = database.get_user_by_email("ada@example.com")

    assert saved_user is not None
    assert database.verify_password(
        "a-long-test-password",
        saved_user["password_salt"],
        saved_user["password_hash"],
    )
    assert not database.verify_password(
        "wrong-password",
        saved_user["password_salt"],
        saved_user["password_hash"],
    )

    token = database.issue_session(user["id"], "user")
    assert database.get_session(token)["email"] == "ada@example.com"
    database.log_activity(user["id"], "login", {})
    database.record_recommendation(
        user["id"],
        {
            "stream": "Arts",
            "knowledge_completed": True,
            "knowledge_score": 8,
            "english": 85,
        },
        {"Which subject?": "English"},
        {"top_k": 3, "filter_by_stream": True},
        [{"course": "B.A. English", "score": 0.8}],
    )

    detail = database.get_admin_user_detail(user["id"])
    assert detail["user"]["email"] == "ada@example.com"
    assert [event["event_type"] for event in detail["events"]] == [
        "quiz_completed",
        "recommendations_generated",
        "login",
    ]
    assert detail["recommendations"][0]["quiz_answers"] == {
        "Which subject?": "English"
    }
    assert detail["recommendations"][0]["recommendations"][0]["course"] == "B.A. English"


def test_expired_inactive_accounts_are_deleted(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "careeswift.sqlite3")
    database.initialize_database()
    user = database.create_user(
        "Inactive Student",
        "inactive@example.com",
        "another-long-password",
        database.timestamp(),
    )
    expired_at = database.timestamp(database.utc_now() - timedelta(days=366))
    with database.connection() as db:
        db.execute(
            "UPDATE users SET last_activity_at = ? WHERE id = ?",
            (expired_at, user["id"]),
        )

    database.initialize_database()

    assert database.get_admin_users() == []
