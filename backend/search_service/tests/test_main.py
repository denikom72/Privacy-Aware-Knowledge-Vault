import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from ..app.main import app

client = TestClient(app)

# --- Mocks ---
@pytest.fixture
def mock_opensearch():
    with patch('..app.main.mock_opensearch_query') as mock:
        mock.return_value = [
            {"document_id": "doc-hr", "snippet": "HR Policy snippet.", "score": 0.9},
            {"document_id": "doc-eng", "snippet": "Engineering Diagram snippet.", "score": 0.85},
            {"document_id": "doc-hr-manager", "snippet": "Private HR note.", "score": 0.7},
        ]
        yield mock

@pytest.fixture
def mock_abac_filter():
    with patch('..app.main.filter_results_by_abac') as mock:
        # Default mock, can be changed in tests
        mock.return_value = ["doc-hr"]
        yield mock

# --- Tests ---

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_search_success_with_filtering(mock_opensearch, mock_abac_filter):
    # Arrange
    hr_headers = {
        "x-user-id": "user-hr",
        "x-user-roles": "hr",
        "x-user-department": "hr"
    }
    # The mock_abac_filter is configured to only return 'doc-hr'
    
    # Act
    response = client.post(
        "/api/v1/search",
        json={"query": "some query"},
        headers=hr_headers
    )

    # Assert
    assert response.status_code == 200
    json_response = response.json()
    
    assert json_response["total"] == 1
    assert len(json_response["results"]) == 1
    assert json_response["results"][0]["documentId"] == "doc-hr"
    
    mock_opensearch.assert_called_once_with("some query")
    mock_abac_filter.assert_called_once()

def test_search_returns_no_results_if_none_are_accessible(mock_opensearch, mock_abac_filter):
    # Arrange
    guest_headers = {
        "x-user-id": "user-guest",
        "x-user-roles": "guest",
        "x-user-department": "marketing"
    }
    # Configure mock to return no accessible documents
    mock_abac_filter.return_value = []

    # Act
    response = client.post(
        "/api/v1/search",
        json={"query": "another query"},
        headers=guest_headers
    )

    # Assert
    assert response.status_code == 200
    json_response = response.json()
    
    assert json_response["total"] == 0
    assert len(json_response["results"]) == 0
    
    mock_opensearch.assert_called_once_with("another query")
    mock_abac_filter.assert_called_once()
