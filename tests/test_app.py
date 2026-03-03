def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"


def test_api_me_requires_login(client):
    response = client.get("/api/me")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_api_me_after_login(client):
    login_response = client.post(
        "/auth/login",
        data={"username": "tester", "password": "tester123"},
        follow_redirects=True,
    )
    assert login_response.status_code == 200

    response = client.get("/api/me")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["username"] == "tester"
    assert payload["role"] == "user"


def test_non_admin_cannot_access_config(client):
    client.post("/auth/login", data={"username": "tester", "password": "tester123"})
    response = client.get("/config")
    assert response.status_code == 302
    assert "/dashboard" in response.headers["Location"]
