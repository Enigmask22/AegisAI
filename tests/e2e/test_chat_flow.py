def test_chat_query_returns_grounded_answer(client, auth_headers) -> None:
    response = client.post(
        "/api/v1/chat/query",
        json={
            "user_id": "user_001",
            "query": "Khi su co nghiem trong cao thi xu ly the nao",
            "context_scope": "internal",
            "tool_mode": "strict",
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert "answer" in body
    assert "tools_used" in body
    assert 0.0 <= body["confidence"] <= 1.0
