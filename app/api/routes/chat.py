from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_workflow
from app.domain.schemas import BusinessFlowStep, ChatRequest, ChatResponse
from app.graph.workflow import ChatWorkflow
from app.services.bot_registry import UnknownBotError

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, workflow: ChatWorkflow = Depends(get_workflow)) -> ChatResponse:
    try:
        return await workflow.run(request)
    except UnknownBotError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown bot_id: {exc.bot_id}") from exc


@router.get("/business-flow", response_model=list[BusinessFlowStep])
async def business_flow(workflow: ChatWorkflow = Depends(get_workflow)) -> list[BusinessFlowStep]:
    return workflow.business_flow()
