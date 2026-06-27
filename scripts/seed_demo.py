"""
Runnable, narratable demo of the whole system. Spins up the FastAPI app
in-process (no need to run a separate server), creates one tenant ("acme")
with three users in three different roles, uploads one document per role,
then runs queries that prove documents are scoped correctly -- including
one query that DELIBERATELY asks a finance user about HR data, to show the
finance user gets zero HR chunks back.

Run with:
    python scripts/seed_demo.py

Uses LLM_PROVIDER from your .env by default. If you haven't set up Gemini
or Ollama yet, run with the mock provider first to see the access-control
behavior without needing any API key:

    LLM_PROVIDER=mock python scripts/seed_demo.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

SAMPLE_DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_docs")


def line(title=""):
    print()
    print("=" * 70)
    if title:
        print(title)
        print("=" * 70)


def main():
    with TestClient(app) as client:
        line("1. REGISTER USERS  (same tenant 'acme', three different roles)")
        users = {}
        for username, role in [
            ("alice_hr", "hr"),
            ("bob_finance", "finance"),
            ("carol_eng", "engineering"),
        ]:
            r = client.post(
                "/auth/register",
                json={"username": username, "password": "demo-pass-123", "tenant_id": "acme", "role": role},
            )
            if r.status_code == 400:  # already registered from a previous run
                r = client.post("/auth/login", json={"username": username, "password": "demo-pass-123"})
            users[username] = r.json()
            print(f"  {username:14s} role={role}")

        def hdr(u):
            return {"Authorization": f"Bearer {users[u]['access_token']}"}

        line("2. UPLOAD DOCUMENTS  (each scoped to exactly one role)")
        uploads = [
            ("alice_hr", "hr_leave_policy.txt", "hr"),
            ("bob_finance", "finance_q1_summary.txt", "finance"),
            ("carol_eng", "engineering_architecture.txt", "engineering"),
        ]
        for username, filename, role in uploads:
            path = os.path.join(SAMPLE_DOCS_DIR, filename)
            with open(path, "rb") as f:
                r = client.post(
                    "/documents/upload",
                    files={"file": (filename, f, "text/plain")},
                    data={"allowed_roles": role},
                    headers=hdr(username),
                )
            d = r.json()
            print(f"  {username:14s} uploaded {d['filename']:28s} -> allowed_roles={d['allowed_roles']}")

        line("3. DOCUMENTS VISIBLE TO THE TENANT  (metadata, not content)")
        for d in client.get("/documents", headers=hdr("alice_hr")).json():
            print(f"  {d['filename']:28s} allowed_roles={d['allowed_roles']}")

        line("4. QUERY: bob (finance) asks an HR question he should NOT be able to answer")
        r = client.post(
            "/query",
            json={"question": "What are the employee salary bands and leave policy?"},
            headers=hdr("bob_finance"),
        )
        result = r.json()
        print(f"  chunks_used: {result['chunks_used']}")
        print(f"  sources:     {[s['filename'] for s in result['sources']]}")
        print("  -> notice the HR document never appears here, even though it's the")
        print("     best semantic match for this question -- bob's role excludes it")
        print("     at the retrieval step, before any text reaches the LLM.")
        print(f"\n  answer preview: {result['answer'][:200]}...")

        line("5. QUERY: alice (hr) asks the same kind of question about her own doc")
        r = client.post(
            "/query", json={"question": "What is the leave policy?"}, headers=hdr("alice_hr")
        )
        result = r.json()
        print(f"  chunks_used: {result['chunks_used']}")
        print(f"  sources:     {[s['filename'] for s in result['sources']]}")

        line("6. QUERY: carol (engineering) asks about the tech stack")
        r = client.post(
            "/query", json={"question": "What database does the platform use?"}, headers=hdr("carol_eng")
        )
        result = r.json()
        print(f"  chunks_used: {result['chunks_used']}")
        print(f"  sources:     {[s['filename'] for s in result['sources']]}")

        line("Done. Run `pytest tests/ -v` for the full automated proof of access control.")


if __name__ == "__main__":
    main()
