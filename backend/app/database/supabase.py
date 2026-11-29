from supabase import Client, create_client

from app.config import settings

# Shared admin client instance configured with the privileged service_role key
supabase_admin: Client = create_client(
    supabase_url=settings.SUPABASE_URL,
    supabase_key=settings.SUPABASE_SERVICE_ROLE_KEY,
)


def get_supabase_admin_client() -> Client:
    """Return the admin Supabase client using the service-role key.

    Used by the backend for privileged operations (e.g. JWT verification,
    ingestion writes, and server-side data access).
    """
    return supabase_admin


def get_supabase_client() -> Client:
    """Return a standard Supabase client configured with the anon key."""
    return create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_ANON_KEY,
    )


def get_user_supabase_client(access_token: str) -> Client:
    """Return a Supabase client scoped to an authenticated user's JWT access token."""
    client = create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_ANON_KEY,
    )
    client.postgrest.auth(access_token)
    return client
