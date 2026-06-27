import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from .config import settings


@contextmanager
def get_conn():
    conn = sqlite3.connect(settings.SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id          TEXT PRIMARY KEY,
                username    TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                tenant_id   TEXT NOT NULL,
                role        TEXT NOT NULL,
                created_at  TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id            TEXT PRIMARY KEY,
                filename      TEXT NOT NULL,
                tenant_id     TEXT NOT NULL,
                allowed_roles TEXT NOT NULL,
                uploaded_by   TEXT NOT NULL,
                num_chunks    INTEGER NOT NULL,
                file_size_kb  REAL NOT NULL,
                created_at    TEXT NOT NULL
            )
        """)


# User helpers

def create_user(username: str, password_hash: str, tenant_id: str, role: str) -> dict:
    user = {
        "id": str(uuid.uuid4()),
        "username": username,
        "password_hash": password_hash,
        "tenant_id": tenant_id,
        "role": role,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, tenant_id, role, created_at) "
            "VALUES (:id, :username, :password_hash, :tenant_id, :role, :created_at)",
            user,
        )
    return {k: v for k, v in user.items() if k != "password_hash"}


def get_user_by_username(username: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None


def list_users_for_tenant(tenant_id: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, username, tenant_id, role, created_at FROM users WHERE tenant_id = ?",
            (tenant_id,),
        ).fetchall()
        return [dict(r) for r in rows]


# Document helpers

def create_document(
    filename: str,
    tenant_id: str,
    allowed_roles: str,
    uploaded_by: str,
    num_chunks: int,
    file_size_kb: float,
) -> dict:
    doc = {
        "id": str(uuid.uuid4()),
        "filename": filename,
        "tenant_id": tenant_id,
        "allowed_roles": allowed_roles,
        "uploaded_by": uploaded_by,
        "num_chunks": num_chunks,
        "file_size_kb": round(file_size_kb, 2),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO documents "
            "(id, filename, tenant_id, allowed_roles, uploaded_by, num_chunks, file_size_kb, created_at) "
            "VALUES (:id, :filename, :tenant_id, :allowed_roles, :uploaded_by, :num_chunks, :file_size_kb, :created_at)",
            doc,
        )
    return doc


def list_documents_for_tenant(tenant_id: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM documents WHERE tenant_id = ? ORDER BY created_at DESC",
            (tenant_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_document(doc_id: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
        return dict(row) if row else None


def delete_document_record(doc_id: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
