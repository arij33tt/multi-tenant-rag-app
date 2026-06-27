"""
Embedding providers used by the application.

Local embeddings use sentence-transformers and run offline after the initial model download.
Gemini embeddings use the Google API and require a Gemini API key.
"""
from .config import settings


class SentenceTransformerEmbeddingFunction:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self._model = SentenceTransformer(model_name)

    def __call__(self, input: list[str]) -> list[list[float]]:  # noqa: A002
        embeddings = self._model.encode(input, normalize_embeddings=True)
        return embeddings.tolist()

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def name(self) -> str:
        return f"sentence-transformers/{settings.EMBEDDING_MODEL}"


class GeminiEmbeddingFunction:
    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("EMBEDDING_PROVIDER=gemini but GEMINI_API_KEY is not set.")
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._genai = genai

    def __call__(self, input: list[str]) -> list[list[float]]:  # noqa: A002
        result = self._genai.embed_content(
            model="models/text-embedding-004",
            content=input,
            task_type="RETRIEVAL_DOCUMENT",
        )
        embeddings = result["embedding"]
        # Normalize the returned structure into a list of embedding vectors.
        if embeddings and isinstance(embeddings[0], float):
            return [embeddings]
        return embeddings

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def name(self) -> str:
        return "gemini/text-embedding-004"


def get_embedding_function():
    if settings.EMBEDDING_PROVIDER == "gemini":
        return GeminiEmbeddingFunction()
    return SentenceTransformerEmbeddingFunction(settings.EMBEDDING_MODEL)
