from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..database import list_users_for_tenant
from ..models import UserResponse
from ..vector_store import vector_store

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/users",
    response_model=list[UserResponse],
    summary="List users in your tenant",
)
def list_tenant_users(current_user: dict = Depends(get_current_user)):
    return [UserResponse(**u) for u in list_users_for_tenant(current_user["tenant_id"])]


@router.get(
    "/info",
    summary="System info for your tenant",
)
def system_info(current_user: dict = Depends(get_current_user)):
    return {
        "tenant_id": current_user["tenant_id"],
        "embedding_model": vector_store.embedding_model_name,
        "total_vectors_in_store": vector_store.count(),
    }
