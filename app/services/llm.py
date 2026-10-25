from __future__ import annotations

from app.core.config import Settings
from app.domain.schemas import ChatRequest, RetrievedChunk


class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def generate(
        self,
        prompt: str,
        request: ChatRequest,
        chunks: list[RetrievedChunk],
        confidence: float,
    ) -> str:
        if self.settings.llm_provider == "openai":
            return await self._generate_openai(prompt)
        elif self.settings.llm_provider == "gemini":
            return await self._generate_gemini(prompt)
        return self._generate_mock(request=request, chunks=chunks, confidence=confidence)

    async def _generate_openai(self, prompt: str) -> str:
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        if not self.settings.openai_model:
            raise RuntimeError("OPENAI_MODEL is required when LLM_PROVIDER=openai")

        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
            temperature=self.settings.llm_temperature,
        )
        response = await llm.ainvoke(
            [
                ("system", "You are a safe enterprise customer support AI."),
                ("user", prompt),
            ]
        )
        return str(response.content)

    async def _generate_gemini(self, prompt: str) -> str:
        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")
        if not self.settings.gemini_model:
            raise RuntimeError("GEMINI_MODEL is required when LLM_PROVIDER=gemini")

        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            google_api_key=self.settings.gemini_api_key,
            model=self.settings.gemini_model,
            temperature=self.settings.llm_temperature,
        )
        response = await llm.ainvoke(
            [
                ("system", "You are a safe enterprise customer support AI."),
                ("user", prompt),
            ]
        )
        return str(response.content)

    @staticmethod
    def _generate_mock(
        request: ChatRequest,
        chunks: list[RetrievedChunk],
        confidence: float,
    ) -> str:
        if not chunks or confidence <= 0:
            return (
                "\u0048\u0069\u0065\u006e \u0074\u006f\u0069 \u0063\u0068\u0075\u0061 \u0063\u006f \u0064\u0075 \u0074\u0068\u006f\u006e\u0067 \u0074\u0069\u006e \u0074\u0072\u006f\u006e\u0067 \u006b\u006e\u006f\u0077\u006c\u0065\u0064\u0067\u0065 \u0062\u0061\u0073\u0065 \u0064\u0065 \u0074\u0072\u0061 \u006c\u006f\u0069 \u0063\u0068\u0069\u006e\u0068 \u0078\u0061\u0063. "
                "\u0054\u006f\u0069 \u0073\u0065 \u0063\u0068\u0075\u0079\u0065\u006e \u0079\u0065\u0075 \u0063\u0061\u0075 \u006e\u0061\u0079 \u0063\u0068\u006f \u006e\u0068\u0061\u006e \u0076\u0069\u0065\u006e \u0068\u006f \u0074\u0072\u006f \u0064\u0065 \u0078\u0075 \u006c\u0079 \u0074\u0069\u0065\u0070."
            )

        excerpts = []
        for chunk in chunks[:2]:
            excerpt = " ".join(chunk.content.split())[:260]
            excerpts.append(f"{chunk.title}: {excerpt}")
        return (
            f"\u0044\u0075\u0061 \u0074\u0072\u0065\u006e \u0074\u0068\u006f\u006e\u0067 \u0074\u0069\u006e \u0068\u0069\u0065\u006e \u0063\u006f: {' | '.join(excerpts)}. "
            "\u004e\u0065\u0075 \u0062\u0061\u006e \u0063\u0061\u006e \u0062\u0061\u006f \u0067\u0069\u0061 \u0072\u0069\u0065\u006e\u0067, \u0078\u0075 \u006c\u0079 \u0064\u006f\u006e \u0068\u0061\u006e\u0067 \u0068\u006f\u0061\u0063 \u0063\u0061\u006e \u0074\u0075 \u0076\u0061\u006e \u0063\u0068\u0069 \u0074\u0069\u0065\u0074, "
            "\u0074\u006f\u0069 \u0073\u0065 \u0063\u0068\u0075\u0079\u0065\u006e \u006e\u0068\u0061\u006e \u0076\u0069\u0065\u006e \u0070\u0068\u0075 \u0074\u0072\u0061\u0063\u0068 \u0068\u006f \u0074\u0072\u006f \u0074\u0069\u0065\u0070."
        )
