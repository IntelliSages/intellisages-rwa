import hmac
import os

from fastapi import Header, HTTPException


def require_import_admin(x_registry_admin_token: str | None = Header(default=None)):
    """Guard for every route that changes registry data or administers imports.

    The token is a server-side secret (REGISTRY_ADMIN_TOKEN). When it is not configured
    the guarded routes are disabled (503) rather than left open.
    """
    expected = os.getenv("REGISTRY_ADMIN_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail="Registry import administration is disabled: REGISTRY_ADMIN_TOKEN is not configured.")
    if x_registry_admin_token is None or not hmac.compare_digest(x_registry_admin_token, expected):
        raise HTTPException(status_code=401, detail="A valid registry administrator token is required.")
