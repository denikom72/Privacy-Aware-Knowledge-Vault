from sqlalchemy import create_engine, Column, String, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import uuid
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/privacyvault")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Document(Base):
    __tablename__ = "documents"

    document_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(String, nullable=False, index=True)
    title = Column(String)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default='uploaded')
    allowed_roles = Column(ARRAY(String), index=True)
    department = Column(String, index=True)
    tags = Column(ARRAY(String))
    s3_path = Column(String)
    checksum = Column(String, unique=True)
    metadata = Column(JSON)

# In a real application, you would use Alembic for migrations.
# For this setup, we'll create the tables directly from the models.
def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
