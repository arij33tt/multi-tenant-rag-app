"""
Core RAG pipeline. This module owns both layers of access control.

Layer 1 — tenant isolation:
    vector_store.query(..., tenant_id=tenant_id) issues a ChromaDB
    `where` filter. The database itself enforces this; application code
    cannot receive a chunk from a different tenant regardless of what
    happens above this layer.

Layer 2 — role-based document access:
    After the tenant-scoped fetch, each chunk's `allowed_roles` metadata
    is checked against the requesting user's role. Chunks the user is
    not permitted to see are dropped before the prompt is assembled.
    This is the document-level access control the project is named for.

The LLM is only ever called after both filters have been applied. There
is no code path in which a chunk reaches the prompt without passing both
checks.
"""
from .config import settings
from .llm import get_llm
from .vector_store import vector_store

_SYSTEM_PROMPT = (
    "You are a helpful document assistant. "
    "Answer the user's question using ONLY the context passages provided below. "
    "Each passage is labeled with its source document. "
    "If the answer is not present in the context, respond with: "
    "'I don't have access to information that answers this question.' "
    "Do not make up information. Be concise and precise."
)


def _role_permitted(allowed_roles: str, user_role: str) -> bool:
    """
    allowed_roles is a comma-separated string stored in chunk metadata,
    e.g. "hr,finance" or "*" (everyone in the tenant).
    """
    if not allowed_roles or allowed_roles.strip() == "*":
        return True
    permitted = {r.strip().lower() for r in allowed_roles.split(",") if r.strip()}
    return user_role.lower() in permitted


def retrieve(
    query: str,
    tenant_id: str,
    user_role: str,
    top_k: int | None = None,
) -> list[dict]:
    """
    Returns at most `top_k` chunks the requesting user is permitted to see.
    Over-fetches from ChromaDB (4× top_k) so the role filter still leaves
    enough context after dropping inaccessible chunks.
    """
    k = top_k or settings.TOP_K
    raw = vector_store.query(query, tenant_id=tenant_id, n_candidates=k * 4)

    documents = raw["documents"][0] if raw["documents"] else []
    metadatas = raw["metadatas"][0] if raw["metadatas"] else []
    distances = raw["distances"][0] if raw["distances"] else [None] * len(documents)

    accessible = []
    for text, meta, dist in zip(documents, metadatas, distances):
        # Belt-and-suspenders: re-validate tenant even though ChromaDB already
        # enforced it — a future refactor of vector_store cannot silently
        # widen this boundary.
        if meta.get("tenant_id") != tenant_id:
            continue
        if _role_permitted(meta.get("allowed_roles", ""), user_role):
            accessible.append(
                {
                    "text": text,
                    "doc_id": meta.get("doc_id"),
                    "filename": meta.get("filename"),
                    "chunk_index": meta.get("chunk_index"),
                    "allowed_roles": meta.get("allowed_roles"),
                    "distance": dist,
                }
            )

    return accessible[:k]


def answer(
    query: str,
    tenant_id: str,
    user_role: str,
    top_k: int | None = None,
) -> dict:
    chunks = retrieve(query, tenant_id, user_role, top_k)

    if not chunks:
        return {
            "answer": (
                "I don't have access to any documents that answer your question. "
                "This may be because no relevant documents exist, or because your "
                "role does not have access to them."
            ),
            "sources": [],
            "chunks_used": 0,
        }

    context_block = "\n\n---\n\n".join(
        f"[Document: {c['filename']} | Chunk {c['chunk_index']}]\n{c['text']}"
        for c in chunks
    )
    user_prompt = f"Context:\n\n{context_block}\n\nQuestion: {query}"

    llm = get_llm()
    answer_text = llm.generate(system_prompt=_SYSTEM_PROMPT, user_prompt=user_prompt)

    # Deduplicate sources by doc_id
    seen = set()
    sources = []
    for c in chunks:
        if c["doc_id"] not in seen:
            seen.add(c["doc_id"])
            sources.append({"doc_id": c["doc_id"], "filename": c["filename"]})

    return {
        "answer": answer_text,
        "sources": sources,
        "chunks_used": len(chunks),
    }
