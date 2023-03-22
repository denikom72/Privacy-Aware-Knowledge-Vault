from fastapi import FastAPI, UploadFile, File, Form, HTTPException, status, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from . import crud, schemas, s3_utils
from .database import get_db, init_db
from .auth import get_current_user # Import the new auth dependency

app = FastAPI(
    title="Privacy Aware Vault - Documents Service",
    description="Manages document uploads, storage, and metadata.",
    version="1.0.0"
)

@app.on_event("startup")
def on_startup():
    # Initialize the database tables
    init_db()

# --- API Endpoints ---

@app.post("/api/v1/documents", status_code=status.HTTP_201_CREATED, response_model=schemas.DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    tags: Optional[List[str]] = Form(None),
    allowed_roles: Optional[List[str]] = Form(None),
    department: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user) # Use the real auth dependency
):
    """
    Uploads a file, stores it in S3, and records its metadata in the database.

    - **Idempotency:** If a file with the same checksum already exists, it returns the existing document's ID.
    - **ABAC:** `allowed_roles` and `department` are stored with the document for access control.
    """
    if file.size > 50 * 1024 * 1024: # 50MB
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File exceeds 50MB limit")

    checksum = await s3_utils.calculate_checksum(file)
    existing_document = crud.get_document_by_checksum(db, checksum)

    if existing_document:
        return schemas.DocumentUploadResponse(
            documentId=existing_document.document_id,
            status=existing_document.status
        )

    document_id = uuid.uuid4()
    s3_path = await s3_utils.upload_file_to_s3(file, str(document_id))
    if not s3_path:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Failed to upload file to S3")

    document_data = schemas.DocumentCreate(
        title=title or file.filename,
        tags=tags,
        checksum=checksum,
        s3_path=s3_path,
        owner_id=current_user["user_id"],
        allowed_roles=allowed_roles or current_user["roles"],
        department=department or current_user["department"]
    )

    new_document = crud.create_document(db, document_data)

    return schemas.DocumentUploadResponse(documentId=new_document.document_id, status=new_document.status)


@app.get("/api/v1/documents", response_model=List[schemas.DocumentMetadata])
async def list_documents(
    page: int = 1,
    size: int = 50,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user) # Use the real auth dependency
):
    """
    Lists documents with metadata, filtered by the current user's access rights (ABAC).
    """
    skip = (page - 1) * size
    documents = crud.list_documents_for_user(
        db=db,
        user_id=current_user["user_id"],
        user_roles=current_user["roles"],
        user_department=current_user["department"],
        skip=skip,
        limit=size
    )
    return documents

@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """
    Simple health check endpoint.
    """
    return {"status": "ok"}
