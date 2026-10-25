# BurgerPrints API Integration

## Public catalog menu API

Public catalog menu API: `GET https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu`. Corresponding AutoWork endpoint: `GET /api/bots/burgerprints/products/categories`.

AutoWork response:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "live": true,
  "source_url": "https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu",
  "count": 10,
  "categories": [
    {
      "category_id": "mens-clothing",
      "name": "Men's Clothing",
      "path": ["Men's Clothing"],
      "parent_id": null,
      "source": "burgerprints_catalog_api",
      "metadata": {}
    }
  ],
  "message": "Loaded categories from BurgerPrints public catalog API."
}
```

If the public API fails or external connectors are disabled, AutoWork returns `live=false` and uses `data/bots/burgerprints/catalog_fallback.json`.

## API key validation

Private API key validation: `GET https://api.burgerprints.com/v2/authenticated` with the `api-key` header. Corresponding AutoWork endpoint: `GET /api/bots/burgerprints/integrations/burgerprints/status`.

AutoWork response when no key is configured:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": false,
  "authenticated": null,
  "capabilities": [],
  "message": "BURGERPRINTS_API_KEY is not configured.",
  "raw_status": {}
}
```

Response when there is a key hop will be `configured=true`, `authenticated=true` if BurgerPrints checks the result.
A valid key produces `configured=true` and `authenticated=true` when BurgerPrints returns a successful validation result.
## Order read API

Private order API: `GET https://api.burgerprints.com/v2/order`. AutoWork expose read-only endpoint: `GET /api/bots/burgerprints/integrations/burgerprints/orders`.
Private order API: `GET https://api.burgerprints.com/v2/order`. AutoWork exposes the read-only endpoint `GET /api/bots/burgerprints/integrations/burgerprints/orders`.
Query: `sandbox`, `reference`, `store_id`, `state`, `start_date`, `end_date`, `page`, `page_size`. `page_size` is 500 according to public API docs.
Supported query parameters: `sandbox`, `reference`, `store_id`, `state`, `start_date`, `end_date`, `page`, `page_size`. Public API documentation limits `page_size` to 500.
AutoWork response:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": true,
  "message": "ok",
  "data": {
    "code": 200,
    "message": "success",
    "data": {
      "items": []
    }
  }
}
```

The chatbot must not cancel, refund or edit orders automatically, or expose order data to an unverified user.

## Balance read API

Private balance API: `GET https://api.burgerprints.com/v2/balance`. Corresponding AutoWork endpoint: `GET /api/bots/burgerprints/integrations/burgerprints/balance`.

When the API key has sufficient permissions, the BurgerPrints response includes fields such as `current_balance`, `fulfillment_cost_paid`, `fulfillment_cost_pending` and `pending_deposit`.

## Webhook capability

Public BurgerPrints API documentation lists the fulfillment notification webhook configuration endpoint `POST https://dash.burgerprints.com/notification/api/v1/public/fulfillment/notify/webhook`, with `end_point_url` and `is_active` in the body. AutoWork documents this capability in the bot profile; the chatbot does not change webhook settings from a conversation.

## Secret handling

Never store API keys in prompts, the knowledge base, audit answers or user-facing responses. Do not send keys through chat, inbox messages, comments or conversation content. Set `BURGERPRINTS_API_KEY` in the environment and verify it with `/api/bots/burgerprints/integrations/burgerprints/status`. If a user pastes a key into chat, route the case to support and recommend rotating the key when appropriate.
