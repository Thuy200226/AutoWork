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
                "Hien toi chua co du thong tin trong knowledge base de tra loi chinh xac. "
                "Toi se chuyen yeu cau nay cho nhan vien ho tro de xu ly tiep."
            )

        excerpts = []
        for chunk in chunks[:2]:
            excerpt = " ".join(chunk.content.split())[:260]
            excerpts.append(f"{chunk.title}: {excerpt}")
        return (
            f"Dua tren thong tin hien co: {' | '.join(excerpts)}. "
            "Neu ban can bao gia rieng, xu ly don hang hoac can tu van chi tiet, "
            "toi se chuyen nhan vien phu trach ho tro tiep."
        )
