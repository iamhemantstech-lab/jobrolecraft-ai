from app.models import Application, InterviewSession, JobPosting, ResumeMeta
from tests.conftest import register_and_login


def _seed_user_application(db_session, user_id: int, company: str, score: float, status: str):
    resume = ResumeMeta(
        user_id=user_id,
        file_name="resume.pdf",
        file_path="/tmp/resume.pdf",
        status="ready",
    )
    job = JobPosting(
        user_id=user_id,
        title="Backend Engineer",
        company=company,
        experience_level="Mid",
    )
    db_session.add_all([resume, job])
    db_session.flush()

    application = Application(
        user_id=user_id,
        job_id=job.id,
        resume_id=resume.id,
        status=status,
        match_score=score,
    )
    db_session.add(application)
    db_session.flush()
    return application


def test_user_isolation_on_applications(client, db_session):
    user_a = register_and_login(client, email="usera@test.com")
    user_b = register_and_login(client, email="userb@test.com")

    app_a = _seed_user_application(db_session, user_id=1, company="Stripe", score=85.0, status="applied")
    db_session.commit()

    # User B cannot see or mutate User A's application
    list_b = client.get("/api/v1/applications/", headers=user_b["headers"])
    assert list_b.status_code == 200
    assert list_b.json() == []

    patch_b = client.patch(
        f"/api/v1/applications/{app_a.id}",
        headers=user_b["headers"],
        json={"status": "offer"},
    )
    assert patch_b.status_code == 404

    # User A can update their own application
    patch_a = client.patch(
        f"/api/v1/applications/{app_a.id}",
        headers=user_a["headers"],
        json={"status": "interview"},
    )
    assert patch_a.status_code == 200
    assert patch_a.json()["status"] == "interview"


def test_sql_analytics_summary(client, db_session):
    user = register_and_login(client, email="analytics@test.com")

    app1 = _seed_user_application(db_session, user_id=1, company="Stripe", score=80.0, status="interview")
    _seed_user_application(db_session, user_id=1, company="Stripe", score=90.0, status="applied")
    _seed_user_application(db_session, user_id=1, company="Google", score=70.0, status="saved")

    session = InterviewSession(
        user_id=1,
        application_id=app1.id,
        avg_answer_score=8.5,
        status="completed",
    )
    db_session.add(session)
    db_session.commit()

    resp = client.get("/api/v1/analytics/summary", headers=user["headers"])
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_applications"] == 3
    assert data["stage_counts"] == {
        "saved": 1,
        "applied": 1,
        "interview": 1,
        "offer": 0,
        "rejected": 0,
    }
    assert data["avg_match_score"] == 80.0
    # 1 progressed (interview) out of 2 submitted (applied + interview) = 50.0%
    assert data["interview_conversion_rate_pct"] == 50.0
    assert data["total_interview_sessions"] == 1
    assert data["avg_interview_score"] == 8.5
    assert data["by_company"][0] == {
        "company": "Stripe",
        "applications_count": 2,
        "avg_match_score": 85.0,
    }
