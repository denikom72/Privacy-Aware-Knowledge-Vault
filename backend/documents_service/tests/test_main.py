import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock
import os
from io import BytesIO

# Set environment variables for testing
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'

from ..app.main import app, get_db
from ..app.database import Base

# --- Test Database Setup ---
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

# --- Mocks ---
@pytest.fixture
def mock_s3_upload():
    with patch('..app.s3_utils.upload_file_to_s3') as mock:
        mock.return_value = "inbox/mock-uuid/test.pdf"
        yield mock

@pytest.fixture
def mock_calculate_checksum():
    with patch('..app.s3_utils.calculate_checksum') as mock:
        mock.return_value = "mock_checksum_123"
        yield mock

# --- Tests ---

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_upload_document_success(mock_s3_upload, mock_calculate_checksum):
    # Arrange
    file_content = b"This is a test pdf."
    file = ("test.pdf", BytesIO(file_content), "application/pdf")
    headers = {
        "x-user-id": "test-user",
        "x-user-roles": "engineering",
        "x-user-department": "engineering"
    }

    # Act
    response = client.post(
        "/api/v1/documents",
        files={"file": file},
        data={"title": "Test Document", "department": "engineering"},
        headers=headers
    )

    # Assert
    assert response.status_code == 201
    json_response = response.json()
    assert "documentId" in json_response
    assert json_response["status"] == "uploaded"
    mock_s3_upload.assert_called_once()
    mock_calculate_checksum.assert_called_once()

def test_upload_document_idempotency(mock_calculate_checksum):
    # Arrange: First, upload a document
    file_content = b"This is a test pdf."
    file = ("test.pdf", BytesIO(file_content), "application/pdf")
    headers = {
        "x-user-id": "test-user",
        "x-user-roles": "engineering",
        "x-user-department": "engineering"
    }
    client.post(
        "/api/v1/documents",
        files={"file": file},
        data={"title": "Test Document", "department": "engineering"},
        headers=headers
    )
    
    # Act: Upload the same document again (mock checksum will be the same)
    response = client.post(
        "/api/v1/documents",
        files={"file": file},
        data={"title": "Test Document", "department": "engineering"},
        headers=headers
    )

    # Assert
    assert response.status_code == 200 # Should be 200 OK for existing resource
    json_response = response.json()
    assert "documentId" in json_response
    assert json_response["status"] == "uploaded"

def test_list_documents_abac():
    # Arrange: Create documents for different users/departments
    db = next(override_get_db())
    from ..app import models
    db.add(models.Document(owner_id='user-hr', title='HR Policy', department='hr', allowed_roles=['hr'], checksum='cs1'))
    db.add(models.Document(owner_id='user-eng', title='Eng Diagram', department='engineering', allowed_roles=['engineering'], checksum='cs2'))
    db.add(models.Document(owner_id='user-hr', title='Private HR Note', department='hr', allowed_roles=['hr-manager'], checksum='cs3'))
    db.commit()

    # Act & Assert for HR user
    hr_headers = {"x-user-id": "user-hr", "x-user-roles": "hr", "x-user-department": "hr"}
    response_hr = client.get("/api/v1/documents", headers=hr_headers)
    assert response_hr.status_code == 200
    docs_hr = response_hr.json()
    assert len(docs_hr) == 1
    assert docs_hr[0]['title'] == 'HR Policy'

    # Act & Assert for Engineering user
    eng_headers = {"x-user-id": "user-eng", "x-user-roles": "engineering", "x-user-department": "engineering"}
    response_eng = client.get("/api/v1/documents", headers=eng_headers)
    assert response_eng.status_code == 200
    docs_eng = response_eng.json()
    assert len(docs_eng) == 1
    assert docs_eng[0]['title'] == 'Eng Diagram'

    # Act & Assert for user with no access
    guest_headers = {"x-user-id": "user-guest", "x-user-roles": "guest", "x-user-department": "marketing"}
    response_guest = client.get("/api/v1/documents", headers=guest_headers)
    assert response_guest.status_code == 200
    assert len(response_guest.json()) == 0
