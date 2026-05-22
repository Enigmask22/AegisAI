def test_health_endpoint(client) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_intent_endpoint(client, auth_headers) -> None:
    response = client.post(
        "/api/v1/intent/classify",
        json={"text": "contract clause and renewal timeline"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "contract_issue"
    assert "route_target" in body


def test_insight_endpoint(client, auth_headers) -> None:
    response = client.post(
        "/api/v1/insights/accounts/acc_002",
        json={"window_days": 30},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert "summary" in body
    assert body["risk_level"] in {"low", "medium", "high"}


def test_vlm_endpoint(client, auth_headers) -> None:
    response = client.post(
        "/api/v1/vlm/analyze",
        files={"file": ("test_doc.txt", b"Dieu khoan gia han tu dong co the huy truoc 30 ngay.")},
        data={"question": "Dieu khoan gia han the nao?"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert "answer" in body
    assert 0.0 <= body["confidence"] <= 1.0


def test_auth_headers_required(client) -> None:
    response = client.post(
        "/api/v1/intent/classify",
        json={"text": "contract clause and renewal timeline"},
    )
    assert response.status_code == 401


def test_forbidden_role_for_vlm(client) -> None:
    response = client.post(
        "/api/v1/vlm/analyze",
        json={"image_or_pdf": "contract_scan.pdf", "question": "Điều khoản gia hạn thế nào?"},
        headers={
            "X-User-Role": "sales",
            "X-Tenant-Id": "tenant_alpha",
            "X-User-Id": "sales_001",
        },
    )
    assert response.status_code == 403


def test_metrics_endpoint(client) -> None:
    response = client.get("/api/v1/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
