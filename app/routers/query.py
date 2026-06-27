from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..config import settings
from ..models import QueryRequest, QueryResponse
from ..rag import answer

router = APIRouter(prefix="/query", tags=["Query"])


@router.post(
    "",
    response_model=QueryResponse,
    summary="Query your documents",
    description=(
        "Ask a question against documents you have access to. "
        "Retrieval is scoped to your tenant and role — the LLM only ever "
        "receives chunks you are permitted to see."
    ),
)
def query(payload: QueryRequest, current_user: dict = Depends(get_current_user)):
    result = answer(
        query=payload.question,
        tenant_id=current_user["tenant_id"],
        user_role=current_user["role"],
        top_k=payload.top_k or settings.TOP_K,
    )
    return QueryResponse(**result)
