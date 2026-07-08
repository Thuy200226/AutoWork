# BurgerPrints API Integration

## Public catalog menu API

Public catalog menu API: `GET https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu`. AutoWork endpoint tuong ung: `GET /api/bots/burgerprints/products/categories`.

Response AutoWork:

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

Neu public API loi hoac external connector bi tat, AutoWork tra `live=false` va dung fallback trong `data/bots/burgerprints/catalog_fallback.json`.

## API key validation

Private API key validation: `GET https://api.burgerprints.com/v2/authenticated` voi header `api-key`. AutoWork endpoint tuong ung: `GET /api/bots/burgerprints/integrations/burgerprints/status`.

Response AutoWork khi chua cau hinh key:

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

Response khi co key hop le se co `configured=true`, `authenticated=true` neu BurgerPrints tra ket qua thanh cong.

## Order read API

Private order API: `GET https://api.burgerprints.com/v2/order`. AutoWork expose read-only endpoint: `GET /api/bots/burgerprints/integrations/burgerprints/orders`.

Query ho tro: `sandbox`, `reference`, `store_id`, `state`, `start_date`, `end_date`, `page`, `page_size`. `page_size` toi da 500 theo API docs cong khai.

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

Chatbot khong duoc tu cancel, refund, edit order hoac expose order data cho nguoi khong xac minh.

## Balance read API

Private balance API: `GET https://api.burgerprints.com/v2/balance`. AutoWork endpoint tuong ung: `GET /api/bots/burgerprints/integrations/burgerprints/balance`.

Response shape BurgerPrints co cac field nhu `current_balance`, `fulfillment_cost_paid`, `fulfillment_cost_pending` va `pending_deposit` khi API key du quyen.

## Webhook capability

BurgerPrints API docs cong khai co endpoint cau hinh webhook fulfillment notify: `POST https://dash.burgerprints.com/notification/api/v1/public/fulfillment/notify/webhook` voi body gom `end_point_url` va `is_active`. AutoWork chi document capability nay trong bot profile; chatbot khong tu thay doi webhook tu hoi thoai.

## Nguyen tac secret

Khong luu API key trong prompt, knowledge base, audit answer hay response cho user. Khong gui API key vao chat, inbox, comment hoac noi dung hoi thoai. Dat key qua bien moi truong `BURGERPRINTS_API_KEY` va kiem tra bang endpoint `/api/bots/burgerprints/integrations/burgerprints/status`. Neu user paste API key trong chat, bot phai chuyen support va khuyen rotate key neu can.
