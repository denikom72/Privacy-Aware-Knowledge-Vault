from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
import httpx
import os

from .auth import get_current_user # Import the new auth dependency

app = FastAPI(
    title="Privacy Aware Vault - Search Service",
    description="Handles full-text search queries with ABAC filtering.",
    version="1.0.0"
)

# --- Configuration ---
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/privacyvault")
# In a real app, you'd connect to the DB to get ABAC info. We'll mock this.

# --- Pydantic Schemas ---
class SearchQuery(BaseModel):
    query: str
    filters: Optional[dict] = None
    page: int = 1
    page_size: int = Field(10, alias="pageSize")

class SearchResultItem(BaseModel):
    document_id: str = Field(..., alias="documentId")
    snippet: str
    score: float

class SearchResponse(BaseModel):
    results: List[SearchResultItem]
    total: int

# --- Mock Search Engine ---
async def mock_opensearch_query(query: str) -> List[dict]:
    """
    Mocks a query to a search engine like OpenSearch.
    Returns a list of candidate document IDs and snippets.
    """
    print(f"--- MOCK OPENSEARCH QUERY for '{query}' ---")
    # In a real scenario, this would be a complex query.
    # Here, we just return a fixed list of potential results.
    return [
        {"document_id": "doc1", "snippet": "This is a snippet for the HR Policy document.", "score": 0.9},
        {"document_id": "doc2", "snippet": "Snippet for the Engineering Diagram.", "score": 0.85},
        {"document_id": "doc3", "snippet": "A private note for HR managers.", "score": 0.7},
    ]

# --- Mock ABAC Check ---
async def filter_results_by_abac(
    document_ids: List[str], user_id: str, user_roles: List[str], user_department: str
) -> List[str]:
    """
    Mocks the process of filtering search results against the database for ABAC.
    """
    print(f"--- MOCK ABAC FILTER ---")
    print(f"User: {user_id}, Roles: {user_roles}, Dept: {user_department}")
    print(f"Candidates: {document_ids}")
    
    # This is a hardcoded mock of the ABAC logic from documents_service.
    # In a real microservice architecture, this might involve:
    # 1. A direct DB query (if the service has read-access to the documents table).
    # 2. An internal API call to the documents_service.
    accessible_docs_map = {
        "doc1": {"department": "hr", "allowed_roles": ["hr"]},
        "doc2": {"department": "engineering", "allowed_roles": ["engineering"]},
        "doc3": {"department": "hr", "allowed_roles": ["hr-manager"]},
    }

    accessible_ids = []
    for doc_id in document_ids:
        doc_info = accessible_docs_map.get(doc_id)
        if not doc_info:
            continue
        
        is_in_department = user_department == doc_info["department"]
        has_role = any(role in doc_info["allowed_roles"] for role in user_roles)

        if is_in_department and has_role:
            accessible_ids.append(doc_id)
            
    print(f"Accessible: {accessible_ids}")
    return accessible_ids

# --- API Endpoint ---
@app.post("/api/v1/search", response_model=SearchResponse)
async def search_documents(
    query: SearchQuery,
    current_user: dict = Depends(get_current_user)
):
    """
    Performs a full-text search and filters the results based on the user's
    access rights (ABAC).
    """
    # 1. Get candidate documents from the search engine
    candidate_results = await mock_opensearch_query(query.query)
    candidate_ids = [res["document_id"] for res in candidate_results]

    # 2. Filter the candidate IDs based on the user's access rights
    accessible_ids = await filter_results_by_abac(
        document_ids=candidate_ids,
        user_id=current_user["user_id"],
        user_roles=current_user["roles"],
        user_department=current_user["department"]
    )

    # 3. Construct the final response with only the accessible documents
    final_results = [
        SearchResultItem.parse_obj(res) for res in candidate_results if res["document_id"] in accessible_ids
    ]

    return SearchResponse(results=final_results, total=len(final_results))

@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    return {"status": "ok"}