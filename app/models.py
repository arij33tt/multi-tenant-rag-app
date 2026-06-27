from pydantic import BaseModel, Field


# Auth models

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=8)
    tenant_id: str = Field(..., min_length=2, max_length=64)
    role: str = Field(..., min_length=2, max_length=64)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    tenant_id: str
    role: str


# Document models

class DocumentResponse(BaseModel):
    id: str
    filename: str
    tenant_id: str
    allowed_roles: str
    uploaded_by: str
    num_chunks: int
    file_size_kb: float
    created_at: str


# Query models

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: int | None = Field(default=None, ge=1, le=20)


class QuerySource(BaseModel):
    doc_id: str
    filename: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[QuerySource]
    chunks_used: int


# Admin and info models

class UserResponse(BaseModel):
    id: str
    username: str
    tenant_id: str
    role: str
    created_at: str
