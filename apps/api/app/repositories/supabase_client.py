from functools import lru_cache

from supabase import Client, create_client

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError


@lru_cache
def get_supabase_client() -> Client:
    """Return cached Supabase client using configured credentials."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_key:
        raise ExternalServiceError("SUPABASE_URL and SUPABASE_KEY must be configured.")
    return create_client(settings.supabase_url, settings.supabase_key)
