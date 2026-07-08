from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.services.rag import RAGService  # noqa: E402


async def main() -> None:
    settings = get_settings()
    result = await RAGService(settings).ingest(force_rebuild=True)
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
