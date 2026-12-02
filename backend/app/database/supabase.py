"""Supabase client factory for admin and user-scoped operations.

Layman summary:
    Creates the connection to Supabase Auth and REST APIs. One client has
    full admin privileges (used only on the backend to verify user tokens),
    while the other acts as a normal logged-in user.

Technical details:
    Initializes a singleton `supabase_admin` using `SUPABASE_SERVICE_ROLE_KEY`
    and exposes `get_supabase_admin_client()`, `get_supabase_client()`, and
    `get_user_supabase_client(access_token)` for PostgREST JWT scoping.
"""

from supabase import Client, create_client

from app.config import settings

# Shared admin client instance configured with the privileged service_role key
supabase_admin: Client = create_client(
    supabase_url=settings.SUPABASE_URL,
    supabase_key=settings.SUPABASE_SERVICE_ROLE_KEY,
)


def get_supabase_admin_client() -> Client:
    """Return the admin Supabase client using the service-role key.

    Layman:
        Gives the backend full admin access to verify user login tokens.

    Technical:
        Returns the singleton `supabase_admin` `Client` initialized with
        `settings.SUPABASE_SERVICE_ROLE_KEY`.
    """
    return supabase_admin


def get_supabase_client() -> Client:
    """Return a standard Supabase client configured with the public anon key."""
    return create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_ANON_KEY,
    )


def get_user_supabase_client(access_token: str) -> Client:
    """Return a Supabase client scoped to an authenticated user's JWT access token.

    Layman:
        Creates a Supabase connection that acts strictly on behalf of one
        specific logged-in user.

    Technical:
        Instantiates an anon `Client` and injects `access_token` into
        `client.postgrest.auth(...)` so Row-Level Security (RLS) applies.
    """
    client = create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_ANON_KEY,
    )
    client.postgrest.auth(access_token)
    return client
