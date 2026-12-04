from tests.conftest import register_and_login


def test_register_duplicate_and_login(client):
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Hemant", "email": "hemant@test.com", "password": "password123"},
    )
    assert res.status_code == 201
    assert res.json()["user"]["email"] == "hemant@test.com"
    assert "password" not in res.json()["user"]

    dup = client.post(
        "/api/v1/auth/register",
        json={"name": "Hemant", "email": "hemant@test.com", "password": "password123"},
    )
    assert dup.status_code == 409


def test_access_vs_refresh_token_guard_and_rotation(client):
    auth = register_and_login(client, email="rotate@test.com")

    me_ok = client.get("/api/v1/user/me", headers=auth["headers"])
    assert me_ok.status_code == 200
    assert me_ok.json()["email"] == "rotate@test.com"

    # Refresh token must be rejected as a Bearer access token
    me_bad = client.get(
        "/api/v1/user/me",
        headers={"Authorization": f"Bearer {auth['refresh_token']}"},
    )
    assert me_bad.status_code == 401

    # Rotate refresh token
    ref = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth["refresh_token"]},
    )
    assert ref.status_code == 200
    new_refresh = ref.json()["refresh_token"]
    assert new_refresh != auth["refresh_token"]

    # Old refresh token is now revoked
    old_ref = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth["refresh_token"]},
    )
    assert old_ref.status_code == 401

    # Logout revokes the new refresh token
    out = client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert out.status_code == 200

    after_out = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after_out.status_code == 401
