from fastapi import FastAPI, status, Depends
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from datetime import datetime
import os
import json

from .auth import get_current_user # Import the new auth dependency

app = FastAPI(
    title="Privacy Aware Vault - Audit Service",
    description="Receives and logs immutable audit events.",
    version="1.0.0"
)

# --- Configuration ---
LOG_GROUP_NAME = os.getenv("LOG_GROUP_NAME", "/ecs/privacyvault-audit")

# --- Pydantic Schemas ---
class AuditEvent(BaseModel):
    actor_id: str = Field(..., alias="actorId")
    roles: List[str]
    action: str
    target_id: str = Field(..., alias="targetId")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    decision: str # e.g., "allow", "deny"
    reason: str
    request_id: str = Field(..., alias="requestId")
    
    class Config:
        allow_population_by_field_name = True

# --- Mock CloudWatch Logger ---
def mock_cloudwatch_log(event: AuditEvent):
    """
    Mocks logging an audit event to AWS CloudWatch Logs.
    In a real implementation, this would use boto3.
    """
    # In a real scenario:
    # import boto3
    # logs = boto3.client("logs", region_name="eu-central-1")
    # log_stream_name = datetime.utcnow().strftime('%Y/%m/%d')
    # logs.put_log_events(
    #     logGroupName=LOG_GROUP_NAME,
    #     logStreamName=log_stream_name,
    #     logEvents=[
    #         {
    #             'timestamp': int(round(datetime.utcnow().timestamp() * 1000)),
    #             'message': event.json()
    #         },
    #     ],
    # )
    log_message = event.dict()
    # Pydantic v1 uses .dict(), v2 uses .model_dump()
    # FastAPI depends on v1 for now.
    log_message['timestamp'] = log_message['timestamp'].isoformat()

    print(f"--- MOCK CLOUDWATCH LOG ---")
    print(f"Log Group: {LOG_GROUP_NAME}")
    print(json.dumps(log_message, indent=2))
    print(f"--- END MOCK CLOUDWATCH LOG ---")


# --- API Endpoint ---
@app.post("/api/v1/audit/events", status_code=status.HTTP_202_ACCEPTED)
async def log_audit_event(
    event: AuditEvent,
    current_user: dict = Depends(get_current_user) # Add auth dependency
):
    """
    Receives an audit event and logs it to an immutable store (mocked as CloudWatch).
    
    This endpoint should be called by other services (e.g., documents_service, search_service)
    whenever an auditable action occurs.
    """
    try:
        mock_cloudwatch_log(event)
        return {"status": "event accepted"}
    except Exception as e:
        # In a real app, you'd have more robust error handling,
        # perhaps with a dead-letter queue.
        print(f"Failed to log audit event: {e}")
        # Still return 202, as the client's request was valid.
        # The logging failure is an internal issue.
        return {"status": "event accepted, but logging failed internally"}


@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    return {"status": "ok"}