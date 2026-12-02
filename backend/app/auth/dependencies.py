"""Authentication dependencies for verifying Supabase JWTs in FastAPI.

Layman summary:
    Acts like a security guard at the door of every protected API route.
    It checks the incoming login token from the browser, asks Supabase if
    the token is genuine and not expired, and blocks unauthorized requests
    with a `401 Unauthorized` error.

Technical details:
    Uses `HTTPBearer(auto_error=False)` to extract `Authorization: Bearer <jwt>`,
    validates the token via `supabase_admin.auth.get_user(token)`, and returns
    an `AuthenticatedUser` Pydantic model.
"""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr
from supabase_auth.errors import AuthApiError

from app.database.supabase import get_supabase_admin_client

# Bearer token extractor; auto_error=False allows us to return a consistent custom 401 error
security = HTTPBearer(auto_error=False)


class AuthenticatedUser(BaseModel):
    """Authenticated user representation extracted from a verified Supabase JWT."""

    id: UUID
    email: EmailStr | None = None


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> AuthenticatedUser:
    """Verify the Supabase bearer JWT token and return the authenticated user.

    Layman:
        Checks that the request has a valid login token and returns who is
        making the request. Rejects missing or expired tokens immediately.

    Technical:
        Validates `credentials.credentials` against Supabase Auth via
        `admin_client.auth.get_user(token)`. Raises `HTTPException(401)` on
        missing credentials, `AuthApiError`, or unexpected verification failures.
    """
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    admin_client = get_supabase_admin_client()

    try:
        response = admin_client.auth.get_user(token)
        user = response.user
        if user is None or not user.id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return AuthenticatedUser(
            id=UUID(user.id),
            email=user.email,
        )
    except AuthApiError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {e.message}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
