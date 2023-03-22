import os
import requests
from jose import jwt
from jose.exceptions import JWTError
from fastapi import HTTPException, status, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Dict, Any

# Configuration for Cognito
COGNITO_REGION = os.getenv("AWS_REGION", "eu-central-1")
COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID")
COGNITO_APP_CLIENT_ID = os.getenv("COGNITO_APP_CLIENT_ID")

if not COGNITO_USER_POOL_ID or not COGNITO_APP_CLIENT_ID:
    print("WARNING: COGNITO_USER_POOL_ID or COGNITO_APP_CLIENT_ID not set. JWT validation will be skipped.")

# URL for Cognito's JSON Web Key Set (JWKS)
JWKS_URL = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}/.well-known/jwks.json"

# Cache for JWKS
jwks_client = None

async def get_jwks():
    global jwks_client
    if jwks_client is None:
        try:
            response = requests.get(JWKS_URL)
            response.raise_for_status()
            jwks_client = response.json()
        except requests.exceptions.RequestException as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Could not fetch JWKS: {e}")
    return jwks_client

security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> Dict[str, Any]:
    """
    Dependency to validate JWT token and extract user claims.
    """
    if not COGNITO_USER_POOL_ID or not COGNITO_APP_CLIENT_ID:
        # If Cognito config is missing, skip validation (for local dev without Cognito)
        print("Skipping JWT validation due to missing Cognito configuration.")
        # Return mock user data for local development
        return {
            "user_id": "mock-user-id",
            "roles": ["admin", "hr"],
            "department": "mock-department"
        }

    token = credentials.credentials
    try:
        jwks = await get_jwks()
        # Decode and verify the JWT token
        # audience parameter is crucial for security, it should match your Cognito App Client ID
        payload = jwt.decode(
            token,
            jwks,
            audience=COGNITO_APP_CLIENT_ID,
            issuer=f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}",
            options={"verify_signature": True, "verify_aud": True, "verify_exp": True}
        )

        # Extract claims
        user_id = payload.get("sub")
        # Cognito groups are typically in 'cognito:groups' claim
        roles = payload.get("cognito:groups", [])
        # Custom attributes might be prefixed with 'custom:'
        department = payload.get("custom:department") # Assuming a custom attribute for department

        if not user_id or not roles or not department:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient claims in token")

        return {
            "user_id": user_id,
            "roles": roles,
            "department": department
        }
    except JWTError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid authentication token: {e}")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Authentication error: {e}")
