import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from datetime import datetime

from ..app.main import app

client = TestClient(app)

# --- Mocks ---
@pytest.fixture
def mock_cloudwatch():
    with patch('..app.main.mock_cloudwatch_log') as mock:
        yield mock

# --- Tests ---

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_log_audit_event_success(mock_cloudwatch):
    # Arrange
    event_data = {
        "actorId": "user123",
        "roles": ["admin", "user"],
        "action": "view_document",
        "targetId": "doc-abc",
        "decision": "allow",
        "reason": "User has required role 'admin'",
        "requestId": "req-xyz-789"
    }

    # Act
    response = client.post("/api/v1/audit/events", json=event_data)

    # Assert
    assert response.status_code == 202
    assert response.json() == {"status": "event accepted"}
    
    # Check that our mock logger was called
    mock_cloudwatch.assert_called_once()
    # You could add more assertions here to check the content of the call
    # e.g., assert mock_cloudwatch.call_args[0][0].actor_id == "user123"

def test_log_audit_event_invalid_payload():
    # Arrange
    invalid_event_data = {
        "actorId": "user123",
        # Missing 'roles', 'action', etc.
    }

    # Act
    response = client.post("/api/v1/audit/events", json=invalid_event_data)

    # Assert
    assert response.status_code == 422 # Unprocessable Entity
