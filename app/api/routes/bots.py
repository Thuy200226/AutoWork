from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_workflow
from app.core.config import Settings, get_settings
from app.domain.schemas import (
    BotIntegrationStatus,
    BotProfile,
    BotSource,
    ProductCatalogResponse,
    UserContextResponse,
)
from app.graph.workflow import ChatWorkflow
from app.services.bot_registry import UnknownBotError
from app.services.burgerprints import BurgerPrintsCatalogConnector, BurgerPrintsPrivateApiClient

router = APIRouter(tags=["bots"])


@router.get("/bots", response_model=list[BotProfile])
async def list_bots(workflow: ChatWorkflow = Depends(get_workflow)) -> list[BotProfile]:
    return workflow.list_bots()


@router.get("/bots/{bot_id}", response_model=BotProfile)
async def get_bot(bot_id: str, workflow: ChatWorkflow = Depends(get_workflow)) -> BotProfile:
    return _profile_or_404(workflow, bot_id)


@router.get("/bots/{bot_id}/sources", response_model=list[BotSource])
async def bot_sources(bot_id: str, workflow: ChatWorkflow = Depends(get_workflow)) -> list[BotSource]:
    return _profile_or_404(workflow, bot_id).sources


@router.get("/bots/{bot_id}/products/categories", response_model=ProductCatalogResponse)
async def bot_product_categories(
    bot_id: str,
    workflow: ChatWorkflow = Depends(get_workflow),
    settings: Settings = Depends(get_settings),
) -> ProductCatalogResponse:
    profile = _profile_or_404(workflow, bot_id)
    _require_burgerprints(profile)
    return await BurgerPrintsCatalogConnector(settings).fetch_categories(profile)


@router.get(
    "/bots/{bot_id}/integrations/burgerprints/status",
    response_model=BotIntegrationStatus,
)
async def burgerprints_status(
    bot_id: str,
    workflow: ChatWorkflow = Depends(get_workflow),
    settings: Settings = Depends(get_settings),
) -> BotIntegrationStatus:
    profile = _profile_or_404(workflow, bot_id)
    _require_burgerprints(profile)
    return await BurgerPrintsPrivateApiClient(settings).authentication_status(profile)


@router.get("/bots/{bot_id}/integrations/burgerprints/orders")
async def burgerprints_orders(
    bot_id: str,
    sandbox: bool = Query(True),
    reference: str | None = None,
    store_id: str | None = None,
    state: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    workflow: ChatWorkflow = Depends(get_workflow),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    profile = _profile_or_404(workflow, bot_id)
    _require_burgerprints(profile)
    params = {
        "sandbox": sandbox,
        "reference": reference,
        "store_id": store_id,
        "state": state,
        "start_date": start_date,
        "end_date": end_date,
        "page": page,
        "page_size": page_size,
    }
    cleaned = {key: value for key, value in params.items() if value is not None}
    result = await BurgerPrintsPrivateApiClient(settings).list_orders(**cleaned)
    return {"bot_id": profile.bot_id, "provider": "burgerprints", **result}


@router.get("/bots/{bot_id}/integrations/burgerprints/balance")
async def burgerprints_balance(
    bot_id: str,
    workflow: ChatWorkflow = Depends(get_workflow),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    profile = _profile_or_404(workflow, bot_id)
    _require_burgerprints(profile)
    result = await BurgerPrintsPrivateApiClient(settings).balance()
    return {"bot_id": profile.bot_id, "provider": "burgerprints", **result}


@router.get("/bots/{bot_id}/users/{user_id}/context", response_model=UserContextResponse)
async def user_context(
    bot_id: str,
    user_id: str,
    workflow: ChatWorkflow = Depends(get_workflow),
) -> UserContextResponse:
    profile = _profile_or_404(workflow, bot_id)
    return await workflow.memory.load_user_context(profile.bot_id, user_id)


def _profile_or_404(workflow: ChatWorkflow, bot_id: str) -> BotProfile:
    try:
        return workflow.get_bot_profile(bot_id)
    except UnknownBotError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown bot_id: {exc.bot_id}") from exc


def _require_burgerprints(profile: BotProfile) -> None:
    provider = str(profile.metadata.get("provider", ""))
    if profile.bot_id != "burgerprints" and provider != "burgerprints":
        raise HTTPException(
            status_code=404,
            detail=f"Bot {profile.bot_id} does not have a BurgerPrints connector.",
        )
