from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_workflow
from app.domain.schemas import KnowledgeIngestRequest, KnowledgeIngestResponse
from app.graph.workflow import ChatWorkflow

router = APIRouter(tags=["knowledge"])


@router.post("/knowledge/reindex", response_model=KnowledgeIngestResponse)
async def reindex_knowledge(
    request: KnowledgeIngestRequest,
    workflow: ChatWorkflow = Depends(get_workflow),
) -> KnowledgeIngestResponse:
    return await workflow.reindex_knowledge(force_rebuild=request.force_rebuild)

