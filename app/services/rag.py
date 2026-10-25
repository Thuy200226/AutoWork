from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings
from app.domain.schemas import BotProfile, Intent, KnowledgeIngestResponse, RetrievedChunk
from app.services.bot_registry import BotRegistryService


@dataclass(frozen=True)
class LocalChunk:
    source_id: str
    title: str
    content: str
    metadata: dict[str, str]


class RAGService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.bot_registry = BotRegistryService(settings)

    async def retrieve(
        self,
        query: str,
        intent: Intent,
        bot_profile: BotProfile | None = None,
    ) -> tuple[list[RetrievedChunk], float]:
        if self.settings.rag_provider == "qdrant":
            try:
                return await self._retrieve_qdrant(query, bot_profile=bot_profile)
            except Exception:
                return self._retrieve_local(query, intent, bot_profile=bot_profile)
        return self._retrieve_local(query, intent, bot_profile=bot_profile)

    async def ingest(self, force_rebuild: bool = False) -> KnowledgeIngestResponse:
        chunks = self._load_local_chunks(include_all_bots=True)
        if self.settings.rag_provider != "qdrant":
            return KnowledgeIngestResponse(
                provider="local",
                indexed_documents=len({chunk.metadata["path"] for chunk in chunks}),
                indexed_chunks=len(chunks),
                message="Local lexical retriever uses markdown files directly, including bot knowledge bases.",
            )

        try:
            await self._ingest_qdrant(force_rebuild=force_rebuild)
            return KnowledgeIngestResponse(
                provider="qdrant",
                indexed_documents=len({chunk.metadata["path"] for chunk in chunks}),
                indexed_chunks=len(chunks),
                message="Knowledge base indexed into Qdrant via LlamaIndex, including bot knowledge bases.",
            )
        except Exception as exc:
            return KnowledgeIngestResponse(
                provider="qdrant",
                indexed_documents=0,
                indexed_chunks=0,
                message=f"Qdrant ingestion failed: {exc}",
            )

    def _setup_llama_settings(self) -> None:
        from llama_index.core import Settings as LlamaSettings
        from llama_index.embeddings.gemini import GeminiEmbedding

        if not self.settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required for Gemini embedding in RAG service")

        # Set Gemini Embedding as the global embedding model for LlamaIndex
        LlamaSettings.embed_model = GeminiEmbedding(
            model_name="models/gemini-embedding-001",
            api_key=self.settings.gemini_api_key,
        )

    def _retrieve_local(
        self,
        query: str,
        intent: Intent,
        bot_profile: BotProfile | None = None,
    ) -> tuple[list[RetrievedChunk], float]:
        query_tokens = self._tokens(query)
        if not query_tokens:
            return [], 0.0

        query_intents = {item for item in self._infer_intents(query).split(",") if item}
        query_intents.add(intent.value)

        scored: list[RetrievedChunk] = []
        for chunk in self._load_local_chunks(bot_profile=bot_profile):
            chunk_tokens = self._tokens(f"{chunk.title} {chunk.content}")
            overlap = query_tokens & chunk_tokens
            score = len(overlap) / math.sqrt(max(len(query_tokens), 1) * max(len(chunk_tokens), 1))
            chunk_intents = set(chunk.metadata.get("intents", "").split(","))
            if query_intents & chunk_intents:
                score += 0.15
            if bot_profile and chunk.metadata.get("bot_id") == bot_profile.bot_id:
                score += 0.08
            if chunk.metadata.get("file_name") == "chatbot_flow.md":
                score -= 0.08
            if score > 0:
                scored.append(
                    RetrievedChunk(
                        source_id=chunk.source_id,
                        title=chunk.title,
                        content=chunk.content,
                        score=round(min(score, 1.0), 4),
                        metadata=chunk.metadata,
                    )
                )

        scored.sort(key=lambda item: item.score, reverse=True)
        selected = scored[: self.settings.max_retrieval_chunks]
        confidence = selected[0].score if selected else 0.0
        return selected, confidence

    async def _retrieve_qdrant(
        self,
        query: str,
        bot_profile: BotProfile | None = None,
    ) -> tuple[list[RetrievedChunk], float]:
        self._setup_llama_settings()
        from llama_index.core import VectorStoreIndex
        from llama_index.core.vector_stores import FilterOperator, MetadataFilter, MetadataFilters
        from llama_index.vector_stores.qdrant import QdrantVectorStore
        from qdrant_client import AsyncQdrantClient, QdrantClient

        client = QdrantClient(
            url=self.settings.qdrant_url,
            api_key=self.settings.qdrant_api_key,
        )
        aclient = AsyncQdrantClient(
            url=self.settings.qdrant_url,
            api_key=self.settings.qdrant_api_key,
        )
        vector_store = QdrantVectorStore(
            client=client,
            aclient=aclient,
            collection_name=self.settings.qdrant_collection,
        )
        index = VectorStoreIndex.from_vector_store(vector_store=vector_store)
        filters = None
        if bot_profile is not None:
            filters = MetadataFilters(
                filters=[
                    MetadataFilter(
                        key="bot_id",
                        operator=FilterOperator.EQ,
                        value=bot_profile.bot_id,
                    )
                ]
            )
        retriever = index.as_retriever(
            similarity_top_k=self.settings.max_retrieval_chunks,
            filters=filters,
        )
        nodes = await retriever.aretrieve(query)

        chunks = [
            RetrievedChunk(
                source_id=node.node.node_id,
                title=node.node.metadata.get("file_name", "knowledge"),
                content=node.node.get_content(),
                score=float(node.score or 0.0),
                metadata={str(k): str(v) for k, v in node.node.metadata.items()},
            )
            for node in nodes
        ]
        confidence = chunks[0].score if chunks else 0.0
        return chunks, confidence

    async def _ingest_qdrant(self, force_rebuild: bool = False) -> None:
        self._setup_llama_settings()
        from llama_index.core import Settings as LlamaSettings
        from llama_index.core import SimpleDirectoryReader, StorageContext, VectorStoreIndex
        from llama_index.vector_stores.qdrant import QdrantVectorStore
        from qdrant_client import AsyncQdrantClient, QdrantClient

        client = QdrantClient(
            url=self.settings.qdrant_url,
            api_key=self.settings.qdrant_api_key,
        )
        aclient = AsyncQdrantClient(
            url=self.settings.qdrant_url,
            api_key=self.settings.qdrant_api_key,
        )
        if force_rebuild:
            collections = client.get_collections().collections
            if any(item.name == self.settings.qdrant_collection for item in collections):
                client.delete_collection(self.settings.qdrant_collection)

        files, metadata_by_file = self._qdrant_source_files()
        documents = SimpleDirectoryReader(
            input_files=[str(path) for path in files],
            file_metadata=lambda path: metadata_by_file.get(str(path), {}),
        ).load_data()
        vector_store = QdrantVectorStore(
            client=client,
            aclient=aclient,
            collection_name=self.settings.qdrant_collection,
        )
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        LlamaSettings.chunk_size = 800
        LlamaSettings.chunk_overlap = 120
        VectorStoreIndex.from_documents(documents, storage_context=storage_context)

        # Create payload index on bot_id for metadata filtering
        from qdrant_client.models import PayloadSchemaType
        for field in ("bot_id", "metadata.bot_id"):
            try:
                client.create_payload_index(
                    collection_name=self.settings.qdrant_collection,
                    field_name=field,
                    field_schema=PayloadSchemaType.KEYWORD,
                )
            except Exception:
                pass

    def _load_local_chunks(
        self,
        bot_profile: BotProfile | None = None,
        include_all_bots: bool = False,
    ) -> list[LocalChunk]:
        dirs = self._knowledge_dirs(bot_profile, include_all_bots=include_all_bots)
        chunks: list[LocalChunk] = []

        for base_dir, bot_id in dirs:
            if not base_dir.exists():
                continue
            for path in sorted(base_dir.glob("**/*.md")):
                text = path.read_text(encoding="utf-8")
                chunks.extend(self._split_markdown(path, text, bot_id=bot_id))
        return chunks

    def _knowledge_dirs(
        self,
        bot_profile: BotProfile | None = None,
        include_all_bots: bool = False,
    ) -> list[tuple[Path, str]]:
        dirs: list[tuple[Path, str]] = [(Path(self.settings.knowledge_base_dir), "autowork")]
        if bot_profile is not None:
            for item in bot_profile.knowledge_base_dirs:
                path = Path(item)
                if path != Path(self.settings.knowledge_base_dir):
                    dirs.append((path, bot_profile.bot_id))
        if include_all_bots:
            for profile in self.bot_registry.list_profiles():
                if profile.bot_id == "autowork":
                    continue
                for item in profile.knowledge_base_dirs:
                    path = Path(item)
                    if path != Path(self.settings.knowledge_base_dir):
                        dirs.append((path, profile.bot_id))

        unique: list[tuple[Path, str]] = []
        seen: set[tuple[str, str]] = set()
        for path, bot_id in dirs:
            key = (str(path), bot_id)
            if key not in seen:
                unique.append((path, bot_id))
                seen.add(key)
        return unique

    def _qdrant_source_files(self) -> tuple[list[Path], dict[str, dict[str, str]]]:
        files: list[Path] = []
        metadata_by_file: dict[str, dict[str, str]] = {}
        for base_dir, bot_id in self._knowledge_dirs(include_all_bots=True):
            if not base_dir.exists():
                continue
            for path in sorted(base_dir.glob("**/*.md")):
                text = path.read_text(encoding="utf-8")
                metadata_by_file[str(path)] = {
                    "path": str(path),
                    "file_name": path.name,
                    "bot_id": bot_id,
                    "intents": self._infer_intents(text),
                }
                files.append(path)
        return files, metadata_by_file

    @staticmethod
    def _split_markdown(path: Path, text: str, bot_id: str = "autowork") -> list[LocalChunk]:
        sections = re.split(r"(?m)^##+\s+", text)
        chunks: list[LocalChunk] = []
        for index, section in enumerate(sections):
            section = section.strip()
            if not section:
                continue
            lines = section.splitlines()
            if len(lines) == 1 and lines[0].lstrip().startswith("#"):
                continue
            title = lines[0].strip("# ").strip() or path.stem
            content = "\n".join(lines[1:]).strip() if len(lines) > 1 else section
            if not content:
                content = section
            metadata = {
                "path": str(path),
                "file_name": path.name,
                "bot_id": bot_id,
                "intents": RAGService._infer_intents(f"{title} {content}"),
            }
            chunks.append(
                LocalChunk(
                    source_id=f"{bot_id}:{path.name}:{index}",
                    title=title,
                    content=content[:2400],
                    metadata=metadata,
                )
            )
        return chunks

    @staticmethod
    def _tokens(value: str) -> set[str]:
        return {
            token
            for token in re.findall('[\\w\xc0-\u1ef9]+', value.lower())
            if len(token) >= 2
            and token
            not in {
                "\u0074\u006f\u0069",
                "\u0062\u0061\u006e",
                "\u0063\u0068\u006f",
                "can",
                "the",
                "and",
                "with",
                "\u006d\u006f\u0074",
                "\u0063\u0061\u0063",
                "\u006e\u0068\u0075\u006e\u0067",
                "this",
                "that",
                "are",
                "have",
            }
        }

    @staticmethod
    def _infer_intents(value: str) -> str:
        lowered = value.lower()
        intents: list[str] = []
        mapping = {
            "pricing": ("\u0067\u0069\u0061", "\u0062\u0061\u006f \u0067\u0069\u0061", "\u006b\u0068\u0075\u0079\u0065\u006e \u006d\u0061\u0069", "\u0063\u0068\u0069 \u0070\u0068\u0069", "price", "discount"),
            "policy": (
                "\u0063\u0068\u0069\u006e\u0068 \u0073\u0061\u0063\u0068",
                "\u0062\u0061\u006f \u0068\u0061\u006e\u0068",
                "\u0068\u006f\u0061\u006e \u0074\u0069\u0065\u006e",
                "\u0064\u0069\u0065\u0075 \u006b\u0068\u006f\u0061\u006e",
                "privacy",
                "policy",
                "refund",
                "gdpr",
            ),
            "complaint": ("\u006b\u0068\u0069\u0065\u0075 \u006e\u0061\u0069", "\u0070\u0068\u0061\u006e \u006e\u0061\u006e", "\u0062\u0075\u0063 \u0078\u0075\u0063", "complaint", "defect"),
            "order_support": (
                "\u0064\u006f\u006e \u0068\u0061\u006e\u0067",
                "shipping",
                "ship",
                "tracking",
                "fulfillment",
                "cancel",
                "order",
                "\u0073\u0061\u006e \u0078\u0075\u0061\u0074",
                "production",
                "\u0067\u0069\u0061\u006f \u0068\u0061\u006e\u0067",
            ),
            "product_consulting": (
                "\u0074\u0075 \u0076\u0061\u006e",
                "\u0073\u0061\u006e \u0070\u0068\u0061\u006d",
                "\u0067\u006f\u0069",
                "demo",
                "catalog",
                "apparel",
                "mug",
                "poster",
            ),
            "human_request": ("\u006e\u0068\u0061\u006e \u0076\u0069\u0065\u006e", "\u006e\u0067\u0075\u006f\u0069 \u0074\u0068\u0061\u0074", "handoff", "support"),
        }
        for intent, keywords in mapping.items():
            if any(keyword in lowered for keyword in keywords):
                intents.append(intent)
        return ",".join(intents)
