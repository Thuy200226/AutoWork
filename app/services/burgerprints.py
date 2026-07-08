from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from app.core.config import Settings
from app.domain.schemas import (
    BotApiCapability,
    BotIntegrationStatus,
    BotProfile,
    ProductCatalogResponse,
    ProductCategory,
)


class BurgerPrintsCatalogConnector:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def fetch_categories(self, profile: BotProfile) -> ProductCatalogResponse:
        fallback = self._fallback_categories(profile)
        if not self.settings.enable_external_connectors:
            return ProductCatalogResponse(
                bot_id=profile.bot_id,
                provider="burgerprints",
                live=False,
                source_url=self.settings.burgerprints_catalog_menu_url,
                count=len(fallback),
                categories=fallback,
                message="External connectors are disabled; using local BurgerPrints catalog fallback.",
            )

        try:
            async with httpx.AsyncClient(timeout=self.settings.external_http_timeout) as client:
                response = await client.get(self.settings.burgerprints_catalog_menu_url)
                response.raise_for_status()
            payload = response.json()
            categories = self._parse_menu_payload(payload)
            if not categories:
                categories = fallback
                live = False
                message = "BurgerPrints catalog API returned no categories; using local fallback."
            else:
                live = True
                message = "Loaded categories from BurgerPrints public catalog API."
        except Exception as exc:
            categories = fallback
            live = False
            message = f"BurgerPrints catalog API unavailable; using local fallback. Detail: {exc}"

        return ProductCatalogResponse(
            bot_id=profile.bot_id,
            provider="burgerprints",
            live=live,
            source_url=self.settings.burgerprints_catalog_menu_url,
            count=len(categories),
            categories=categories,
            message=message,
        )

    def _fallback_categories(self, profile: BotProfile) -> list[ProductCategory]:
        path_value = profile.metadata.get(
            "catalog_fallback_path",
            "data/bots/burgerprints/catalog_fallback.json",
        )
        path = Path(str(path_value))
        if not path.exists():
            return []
        payload = json.loads(path.read_text(encoding="utf-8"))
        categories = payload.get("categories", [])
        return [ProductCategory.model_validate(item) for item in categories]

    def _parse_menu_payload(self, payload: dict[str, Any]) -> list[ProductCategory]:
        data = payload.get("data", payload)
        if isinstance(data, dict):
            nodes = data.get("items") or data.get("menus") or data.get("categories") or []
        elif isinstance(data, list):
            nodes = data
        else:
            nodes = []

        categories: list[ProductCategory] = []
        self._parse_nodes(nodes, categories=categories, parent_id=None, parents=[])
        return categories

    def _parse_nodes(
        self,
        nodes: list[Any],
        categories: list[ProductCategory],
        parent_id: str | None,
        parents: list[str],
    ) -> None:
        for index, node in enumerate(nodes):
            if not isinstance(node, dict):
                continue

            name = self._first_text(node, ("name", "title", "label", "text"))
            category_id = self._first_text(node, ("id", "_id", "slug", "handle", "key"))
            if not name:
                continue
            if not category_id:
                category_id = self._slugify(name) or f"category-{index}"

            current_path = [*parents, name]
            categories.append(
                ProductCategory(
                    category_id=category_id,
                    name=name,
                    path=current_path,
                    parent_id=parent_id,
                    source="burgerprints_catalog_api",
                    metadata={
                        "slug": self._first_text(node, ("slug", "handle")),
                        "url": self._first_text(node, ("url", "href", "link")),
                    },
                )
            )

            child_nodes: list[Any] = []
            for child_key in ("children", "childs", "items", "menus", "submenus", "categories"):
                value = node.get(child_key)
                if isinstance(value, list):
                    child_nodes.extend(value)
            if child_nodes:
                self._parse_nodes(
                    child_nodes,
                    categories=categories,
                    parent_id=category_id,
                    parents=current_path,
                )

    @staticmethod
    def _first_text(node: dict[str, Any], keys: tuple[str, ...]) -> str | None:
        for key in keys:
            value = node.get(key)
            if value is None:
                continue
            text = str(value).strip()
            if text:
                return text
        return None

    @staticmethod
    def _slugify(value: str) -> str:
        return "-".join(part for part in value.lower().replace("&", "and").split() if part)


class BurgerPrintsPrivateApiClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def authentication_status(self, profile: BotProfile) -> BotIntegrationStatus:
        capabilities = self._capabilities(profile)
        if not self.settings.burgerprints_api_key:
            return BotIntegrationStatus(
                bot_id=profile.bot_id,
                provider="burgerprints",
                configured=False,
                authenticated=None,
                capabilities=capabilities,
                message="BURGERPRINTS_API_KEY is not configured.",
            )

        try:
            payload = await self._get("authenticated")
            data = payload.get("data", {}) if isinstance(payload, dict) else {}
            authenticated = bool(data.get("is_success")) or payload.get("code") == 200
            message = data.get("message") or payload.get("message") or "Authentication checked."
            return BotIntegrationStatus(
                bot_id=profile.bot_id,
                provider="burgerprints",
                configured=True,
                authenticated=authenticated,
                capabilities=capabilities,
                message=str(message),
                raw_status=self._safe_status(payload),
            )
        except Exception as exc:
            return BotIntegrationStatus(
                bot_id=profile.bot_id,
                provider="burgerprints",
                configured=True,
                authenticated=False,
                capabilities=capabilities,
                message=f"BurgerPrints authentication check failed: {exc}",
            )

    async def list_orders(self, **params: Any) -> dict[str, Any]:
        return await self._private_get("order", params=params)

    async def balance(self) -> dict[str, Any]:
        return await self._private_get("balance", params={})

    async def _private_get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        if not self.settings.burgerprints_api_key:
            return {
                "configured": False,
                "message": "BURGERPRINTS_API_KEY is not configured.",
                "data": None,
            }
        try:
            payload = await self._get(path, params=params)
            return {"configured": True, "message": "ok", "data": payload}
        except Exception as exc:
            return {
                "configured": True,
                "message": f"BurgerPrints private API request failed: {exc}",
                "data": None,
            }

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        base = self.settings.burgerprints_api_base_url.rstrip("/")
        url = f"{base}/{path.lstrip('/')}"
        headers = {"api-key": self.settings.burgerprints_api_key or ""}
        async with httpx.AsyncClient(timeout=self.settings.external_http_timeout) as client:
            response = await client.get(url, headers=headers, params=params or {})
            response.raise_for_status()
        payload = response.json()
        if isinstance(payload, dict):
            return payload
        return {"raw": payload}

    @staticmethod
    def _safe_status(payload: dict[str, Any]) -> dict[str, Any]:
        safe = dict(payload)
        if isinstance(safe.get("data"), dict):
            data = dict(safe["data"])
            for key in ("api_key", "api-key", "token", "secret"):
                data.pop(key, None)
            safe["data"] = data
        return safe

    @staticmethod
    def _capabilities(profile: BotProfile) -> list[BotApiCapability]:
        return profile.api_capabilities
