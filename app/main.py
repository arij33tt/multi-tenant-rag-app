from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers import admin, auth_router, documents, query


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Multi-Tenant RAG — Document-Level Access Control",
    description=(
        "Upload documents per tenant, scope each document to specific roles, "
        "and query with retrieval scoped by **tenant AND role** before any text "
        "reaches the LLM. "
        "Interactive docs below — click **Authorize** and paste your Bearer token to test."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router.router)
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(admin.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
