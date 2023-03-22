from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime

# --- Pydantic Schemas for API data validation ---

class DocumentBase(BaseModel):
    title: Optional[str] = None
    tags: Optional[List[str]] = []
    allowed_roles: Optional[List[str]] = Field(None, alias="allowedRoles")
    department: Optional[str] = None

class DocumentCreate(DocumentBase):
    checksum: str
    s3_path: str
    owner_id: str

class DocumentMetadata(DocumentBase):
    document_id: uuid.UUID = Field(..., alias="documentId")
    status: str
    uploaded_at: datetime = Field(..., alias="uploadedAt")

    class Config:
        orm_mode = True
        allow_population_by_field_name = True

class DocumentUploadResponse(BaseModel):
    document_id: uuid.UUID = Field(..., alias="documentId")
    status: str

    class Config:
        allow_population_by_field_name = True
