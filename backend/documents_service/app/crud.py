from sqlalchemy.orm import Session
from . import models, schemas
from typing import List

def get_document_by_checksum(db: Session, checksum: str) -> models.Document:
    """
    Retrieves a document from the database by its checksum.
    """
    return db.query(models.Document).filter(models.Document.checksum == checksum).first()

def create_document(db: Session, document: schemas.DocumentCreate) -> models.Document:
    """
    Creates a new document record in the database.
    """
    db_document = models.Document(
        title=document.title,
        tags=document.tags,
        checksum=document.checksum,
        s3_path=document.s3_path,
        owner_id=document.owner_id,
        allowed_roles=document.allowed_roles,
        department=document.department,
        status='uploaded'
    )
    db.add(db_document)
    db.commit()
    db.refresh(db_document)
    return db_document

def list_documents_for_user(
    db: Session, user_id: str, user_roles: List[str], user_department: str, skip: int = 0, limit: int = 50
) -> List[models.Document]:
    """
    Lists documents accessible to a user based on ABAC rules.
    - User can see documents they own.
    - User can see documents matching their department AND at least one of their roles.
    """
    # This is a simplified ABAC implementation.
    # A more robust solution might use a dedicated policy engine.
    return db.query(models.Document).filter(
        (models.Document.owner_id == user_id) |
        (
            (models.Document.department == user_department) &
            (models.Document.allowed_roles.overlap(user_roles))
        )
    ).offset(skip).limit(limit).all()
