import os
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from ..auth import get_current_user
from ..config import settings
from ..database import (
    create_document,
    delete_document_record,
    get_document,
    list_documents_for_tenant,
)
from ..ingestion import chunk_text, extract_text
from ..models import DocumentResponse
from ..vector_store import vector_store

router = APIRouter(prefix="/documents", tags=["Documents"])

_ALLOWED_EXTENSIONS = {".pdf", ".txt"}
_MAX_FILE_SIZE_MB = 50


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document",
    description=(
        "Upload a PDF or TXT file. Set `allowed_roles` to a comma-separated list "
        "of roles that can query this document (e.g. `hr,finance`), or `*` to allow "
        "all roles within the tenant."
    ),
)
async def upload_document(
    file: UploadFile = File(...),
    allowed_roles: str = Form(
        ...,
        description='Comma-separated roles e.g. "hr,finance" or "*" for all roles in tenant',
    ),
    current_user: dict = Depends(get_current_user),
):
    # Validate extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(_ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()
    file_size_kb = len(content) / 1024

    if file_size_kb > _MAX_FILE_SIZE_MB * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {_MAX_FILE_SIZE_MB}MB limit.",
        )

    # Write to a temp path, extract, then clean up
    temp_path = os.path.join(settings.UPLOAD_DIR, f"{uuid.uuid4()}{ext}")
    try:
        with open(temp_path, "wb") as f:
            f.write(content)
        text = extract_text(temp_path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    chunks = chunk_text(text)
    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No extractable text found in the uploaded file.",
        )

    # Normalise allowed_roles: strip spaces, lowercase
    normalised_roles = ",".join(
        r.strip().lower() for r in allowed_roles.split(",") if r.strip()
    ) if allowed_roles.strip() != "*" else "*"

    doc = create_document(
        filename=file.filename,
        tenant_id=current_user["tenant_id"],
        allowed_roles=normalised_roles,
        uploaded_by=current_user["username"],
        num_chunks=len(chunks),
        file_size_kb=file_size_kb,
    )

    ids = [f"{doc['id']}_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "doc_id": doc["id"],
            "filename": file.filename,
            "tenant_id": current_user["tenant_id"],
            "allowed_roles": normalised_roles,
            "chunk_index": i,
        }
        for i in range(len(chunks))
    ]
    vector_store.add_chunks(ids=ids, texts=chunks, metadatas=metadatas)

    return DocumentResponse(**doc)


@router.get(
    "",
    response_model=list[DocumentResponse],
    summary="List documents in your tenant",
)
def list_documents(current_user: dict = Depends(get_current_user)):
    return [DocumentResponse(**d) for d in list_documents_for_tenant(current_user["tenant_id"])]


@router.get(
    "/{doc_id}",
    response_model=DocumentResponse,
    summary="Get document metadata",
)
def get_document_detail(doc_id: str, current_user: dict = Depends(get_current_user)):
    doc = get_document(doc_id)
    if not doc or doc["tenant_id"] != current_user["tenant_id"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return DocumentResponse(**doc)


@router.delete(
    "/{doc_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a document and its vectors",
)
def delete_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    doc = get_document(doc_id)
    if not doc or doc["tenant_id"] != current_user["tenant_id"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    vector_store.delete_by_document(doc_id)
    delete_document_record(doc_id)
    return {"deleted": True, "doc_id": doc_id, "filename": doc["filename"]}
