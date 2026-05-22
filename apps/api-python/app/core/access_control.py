import logging
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AccessContext:
    user_role: str
    tenant_id: str
    user_id: str | None


ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {"*"},
    "sales": {"chat:query", "insights:read", "intent:classify"},
    "support": {"chat:query", "intent:classify", "vlm:analyze"},
    "legal": {"chat:query", "intent:classify", "vlm:analyze"},
    "ops": {"chat:query", "intent:classify"},
}


def get_access_context(
    x_user_role: Annotated[str | None, Header(alias="X-User-Role")] = None,
    x_tenant_id: Annotated[str | None, Header(alias="X-Tenant-Id")] = None,
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> AccessContext:
    settings = get_settings()

    if not settings.auth_required:
        logger.warning(
            "Auth is DISABLED. Header-based identity mode active — "
            "PRODUCTION USE IS UNSAFE. Set AUTH_REQUIRED=true and ENVIRONMENT to 'production'."
        )
        role = (x_user_role or "readonly").strip().lower()
        tenant_id = (x_tenant_id or "tenant_alpha").strip().lower()
        return AccessContext(
            user_role=role,
            tenant_id=tenant_id,
            user_id=x_user_id,
        )

    if not x_user_role or not x_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication headers X-User-Role or X-Tenant-Id.",
        )

    role = x_user_role.strip().lower()
    tenant_id = x_tenant_id.strip().lower()
    if role not in ROLE_PERMISSIONS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{role}' is not authorized in the system.",
        )

    logger.debug("Access granted: role=%s tenant=%s user=%s", role, tenant_id, x_user_id)
    return AccessContext(user_role=role, tenant_id=tenant_id, user_id=x_user_id)


def _require_permission(access_context: AccessContext, permission: str) -> AccessContext:
    permissions = ROLE_PERMISSIONS.get(access_context.user_role, set())
    if "*" in permissions or permission in permissions:
        return access_context

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            f"Role '{access_context.user_role}' không có quyền '{permission}' "
            f"cho tenant '{access_context.tenant_id}'."
        ),
    )


def require_chat_access(access_context: AccessContext = Depends(get_access_context)) -> AccessContext:
    return _require_permission(access_context, "chat:query")


def require_insight_access(access_context: AccessContext = Depends(get_access_context)) -> AccessContext:
    return _require_permission(access_context, "insights:read")


def require_intent_access(access_context: AccessContext = Depends(get_access_context)) -> AccessContext:
    return _require_permission(access_context, "intent:classify")


def require_vlm_access(access_context: AccessContext = Depends(get_access_context)) -> AccessContext:
    return _require_permission(access_context, "vlm:analyze")
