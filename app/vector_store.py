"""
ChromaDB wrapper.

Every query is hard-filtered by tenant_id at the database level — this is
layer 1 of access control and cannot be bypassed by application code.
Layer 2 (role filtering) happens in rag.py after retrieval.
"""
import chromadb
from chromadb import Settings as ChromaSettings

from .config import settings
from .embeddings import get_embedding_function

_COLLECTION_NAME = "rag_documents"


class VectorStore:
    def __init__(self):
        self._embedding_fn = get_embedding_function()
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self._embedding_fn,
        )

    def add_chunks(
        self,
        ids: list[str],
        texts: list[str],
        metadatas: list[dict],
    ) -> None:
        self.collection.add(ids=ids, documents=texts, metadatas=metadatas)

    def query(
        self,
        query_text: str,
        tenant_id: str,
        n_candidates: int = 20,
    ) -> dict:
        """
        Returns candidate chunks for a single tenant only.
        n_candidates is intentionally larger than the final top_k so that
        the role filter in rag.py still has enough results to work with
        after dropping inaccessible chunks.
        """
        total = self.collection.count()
        if total == 0:
            return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        return self.collection.query(
            query_texts=[query_text],
            n_results=min(n_candidates, total),
            where={"tenant_id": tenant_id},
        )

    def delete_by_document(self, doc_id: str) -> None:
        self.collection.delete(where={"doc_id": doc_id})

    def count(self) -> int:
        return self.collection.count()

    @property
    def embedding_model_name(self) -> str:
        return self._embedding_fn.name()


vector_store = VectorStore()
