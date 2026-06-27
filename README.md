# Multi-Tenant RAG

This project is a small multi-tenant retrieval system built with FastAPI. It lets different tenants use the same application while keeping document access scoped by both tenant and role before any text is sent to the language model.

The main goal is to make retrieval safe and practical for shared environments. Users can upload documents, store them in a vector database, and ask questions against only the content they are allowed to see.

## What it does

The application supports:

- user registration and login
- tenant-based document isolation
- role-based document access control
- PDF and text document ingestion
- semantic search over stored content
- secure query responses that respect tenant and role boundaries

## Tech stack

- FastAPI for the API layer
- ChromaDB for vector storage
- SQLite for application metadata
- sentence-transformers for local embeddings
- PyMuPDF for extracting text from PDF files
- JWT-based authentication with bcrypt password hashing

## Getting started

1. Create and activate a Python environment.
2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a .env file with
   LLM_PROVIDER=groq
   GROQ_API_KEY
   CHUNK_SIZE=512
   CHUNK_OVERLAP=64
   TOP_K=5
   JWT_SECRET
   JWT_EXPIRE_MINUTES=120 or your call
   GROQ_MODEL=llama-3.3-70b-versatile

   ```bash
   copy .env.example .env
   ```

5. Start the app:

   ```bash
   uvicorn app.main:app --reload
   ```

The API documentation will be available at:

```text
http://localhost:8000/docs
```

## Environment setup

The application reads settings from the `.env` file. You will need to provide values for the model and authentication settings that you want to use.

If you plan to use Gemini for the language model or embeddings, make sure the relevant API key is present in the environment file.

If you want to use Ollama locally instead, configure the Ollama settings in `.env` and run the model server locally.

## Main API routes

The core routes include:

- `/auth/register` for creating accounts
- `/auth/login` for signing in
- `/documents/upload` for uploading files
- `/documents` for listing tenant documents
- `/query` for asking questions over accessible documents
- `/admin/users` for listing tenant users
- `/admin/info` for checking app information



## Notes

This project is intended as a practical example of multi-tenant RAG with access control built in. It is not a full production platform out of the box, but it provides a solid starting point for building a more complete system.


Made with love and hard-work <3 
