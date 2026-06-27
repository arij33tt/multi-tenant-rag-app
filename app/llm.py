
from .config import settings


class BaseLLM:
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


"""  for future purpose if i use gemini model"""

class GeminiLLM(BaseLLM):
    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise RuntimeError(
                "LLM_PROVIDER=gemini but GEMINI_API_KEY is not set. "
                "Get a free key at https://aistudio.google.com/apikey"
            )
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        self._model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=(
                "You are a precise document assistant. Answer only from the "
                "context provided. If the answer is not in the context, say "
                "you don't have access to that information — do not guess."
            ),
        )

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        # system_instruction is already set at the model level.
        full_prompt = f"{system_prompt}\n\n{user_prompt}" if system_prompt else user_prompt
        response = self._model.generate_content(full_prompt)
        return response.text.strip()

#  currently used model 
class GroqLLM(BaseLLM):
    def __init__(self):
        from groq import Groq
        self._client = Groq(api_key=settings.GROQ_API_KEY)

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})
        response = self._client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.2,
        )
        return response.choices[0].message.content.strip()

#  tried mode l
class OllamaLLM(BaseLLM):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        import requests

        payload = {
            "model": settings.OLLAMA_MODEL,
            "prompt": user_prompt,
            "system": system_prompt,
            "stream": False,
        }
        try:
            resp = requests.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=120,
            )
            resp.raise_for_status()
        except requests.exceptions.ConnectionError as exc:
            raise RuntimeError(
                f"Cannot reach Ollama at {settings.OLLAMA_BASE_URL}. "
                f"Run `ollama serve` and ensure `ollama pull {settings.OLLAMA_MODEL}` has been done."
            ) from exc
        return resp.json()["response"].strip()


def get_llm() -> BaseLLM:
    if settings.LLM_PROVIDER == "groq":
        return GroqLLM()
    if settings.LLM_PROVIDER == "gemini":
        return GeminiLLM()
    if settings.LLM_PROVIDER == "ollama":
        return OllamaLLM()
    raise ValueError(
        f"Unknown LLM_PROVIDER '{settings.LLM_PROVIDER}'. Valid values: gemini, ollama"
    )
