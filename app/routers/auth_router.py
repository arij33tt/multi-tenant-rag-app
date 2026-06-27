from fastapi import APIRouter, HTTPException, status

from ..auth import create_access_token, hash_password, verify_password
from ..database import create_user, get_user_by_username
from ..models import LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description=(
        "Creates a user account within the specified tenant and role. "
        "In a production deployment this endpoint should be admin-gated or invite-only."
    ),
)
def register(payload: RegisterRequest):
    if get_user_by_username(payload.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{payload.username}' is already taken.",
        )
    user = create_user(
        username=payload.username,
        password_hash=hash_password(payload.password),
        tenant_id=payload.tenant_id,
        role=payload.role,
    )
    token = create_access_token({**user, "id": user["id"]})
    return TokenResponse(access_token=token, tenant_id=user["tenant_id"], role=user["role"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and receive a JWT",
)
def login(payload: LoginRequest):
    user = get_user_by_username(payload.username)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )
    token = create_access_token(user)
    return TokenResponse(access_token=token, tenant_id=user["tenant_id"], role=user["role"])
