# MakeinWood — API Specification & DDL Reference

> **Version:** 1.0.0  
> **Base URL:** `https://api.makeinwood.com/api/v1`  
> **Auth:** Bearer JWT in `Authorization` header  
> **Content-Type:** `application/json` (except webhooks: raw body)  
> **Date generated:** 2025-06

---

## Table of Contents

1. [Response Envelope](#1-response-envelope)
2. [Error Codes](#2-error-codes)
3. [REST Endpoints by Module](#3-rest-endpoints-by-module)
4. [Critical Endpoint Examples (5)](#4-critical-endpoint-examples)
5. [SQL Server DDL — Core Tables](#5-sql-server-ddl--core-tables)
6. [Idempotency & Webhook Safety](#6-idempotency--webhook-safety)

---

## 1. Response Envelope

Every response follows a strict envelope. Clients should parse `success` first.

### Success

```json
{
  "success": true,
  "data": { },
  "message": "Human-readable message or null",
  "meta": {
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": "2025-06-01T12:00:00.000000+00:00"
  }
}
```

### Paginated

```json
{
  "success": true,
  "data": [ ],
  "message": null,
  "meta": {
    "request_id": "...",
    "timestamp": "...",
    "pagination": {
      "total": 142,
      "page": 1,
      "limit": 20,
      "total_pages": 8,
      "has_next": true,
      "has_prev": false
    }
  }
}
```

### Error

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input.",
    "details": { },
    "errors": { "email": "Already registered." }
  },
  "meta": {
    "request_id": "...",
    "timestamp": "..."
  }
}
```

---

## 2. Error Codes

| HTTP | Error Code               | Exception Class        | Default Message                         |
|------|--------------------------|------------------------|-----------------------------------------|
| 400  | `VALIDATION_ERROR`       | `ValidationError`      | Invalid input.                          |
| 401  | `AUTHENTICATION_ERROR`   | `AuthenticationError`  | Authentication required.                |
| 402  | `PAYMENT_ERROR`          | `PaymentError`         | Payment processing failed.              |
| 403  | `AUTHORIZATION_ERROR`    | `AuthorizationError`   | You do not have permission…             |
| 404  | `NOT_FOUND`              | `NotFoundError`        | Resource not found.                     |
| 409  | `CONFLICT`               | `ConflictError`        | Resource conflict.                      |
| 409  | `IDEMPOTENCY_CONFLICT`   | `IdempotencyConflict`  | This request has already been processed.|
| 422  | `BUSINESS_RULE_VIOLATION`| `BusinessRuleViolation`| *(dynamic)*                             |
| 429  | `RATE_LIMIT_EXCEEDED`    | `RateLimitExceeded`    | Too many requests.                      |
| 500  | `INTERNAL_ERROR`         | `MakeInWoodError`      | An internal error occurred.             |
| 502  | `EXTERNAL_SERVICE_ERROR` | `ExternalServiceError` | External service unavailable.           |

---

## 3. REST Endpoints by Module

### 3.1 Auth — `/api/v1/auth`

| # | Method | Path                      | Auth      | Description                      |
|---|--------|---------------------------|-----------|----------------------------------|
| 1 | POST   | `/auth/register`          | None      | Register a customer account      |
| 2 | POST   | `/auth/login`             | None      | Authenticate, get JWT + refresh  |
| 3 | POST   | `/auth/refresh`           | None      | Refresh access token             |
| 4 | POST   | `/auth/logout`            | None      | Logout (token discard)           |

---

### 3.2 Products — `/api/v1/products`

| # | Method | Path                          | Auth                | Description                |
|---|--------|-------------------------------|---------------------|----------------------------|
| 5 | GET    | `/products`                   | `@optional_auth`    | List active products       |
| 6 | GET    | `/products/<slug>`            | `@optional_auth`    | Get product by slug        |

**Query params for list:** `page` (int, default 1), `limit` (int 1–100, default 20), `category` (int), `search` (str), `sort` (str, default `created_at`), `order` (`asc`|`desc`, default `desc`)

---

### 3.3 Admin Products — `/api/v1/admin/products`

| #  | Method | Path                                | Auth              | Description            |
|----|--------|-------------------------------------|-------------------|------------------------|
| 7  | GET    | `/admin/products`                   | `products.view`   | List all products      |
| 8  | POST   | `/admin/products`                   | `products.create` | Create product         |
| 9  | GET    | `/admin/products/<product_id>`      | `products.view`   | Get product            |
| 10 | PUT    | `/admin/products/<product_id>`      | `products.edit`   | Update product         |
| 11 | DELETE | `/admin/products/<product_id>`      | `products.delete` | Archive product        |

---

### 3.4 Orders — `/api/v1/orders`

| #  | Method | Path                      | Auth            | Description              |
|----|--------|---------------------------|-----------------|--------------------------|
| 12 | GET    | `/orders/me`              | `@require_auth` | My orders (customer)     |
| 13 | GET    | `/orders/<order_id>`      | `@require_auth` | Get order (owner check)  |

---

### 3.5 Admin Orders — `/api/v1/admin/orders`

| #  | Method | Path                                  | Auth           | Description              |
|----|--------|---------------------------------------|----------------|--------------------------|
| 14 | GET    | `/admin/orders`                       | `orders.view`  | List all orders          |
| 15 | GET    | `/admin/orders/<order_id>`            | `orders.view`  | Get order details        |
| 16 | PATCH  | `/admin/orders/<order_id>/status`     | `orders.edit`  | Update order status      |
| 17 | POST   | `/admin/orders/<order_id>/fulfill`    | `orders.edit`  | Fulfill / ship order     |

---

### 3.6 Bookings — `/api/v1/bookings`

| #  | Method | Path                                | Auth            | Description               |
|----|--------|-------------------------------------|-----------------|---------------------------|
| 18 | GET    | `/bookings/slots`                   | None            | Get available time slots  |
| 19 | POST   | `/bookings`                         | `@require_auth` | Create a booking          |
| 20 | GET    | `/bookings/me`                      | `@require_auth` | My bookings               |

---

### 3.7 Admin Bookings — `/api/v1/admin/bookings`

| #  | Method | Path                                     | Auth             | Description              |
|----|--------|------------------------------------------|------------------|--------------------------|
| 21 | GET    | `/admin/bookings`                        | `bookings.view`  | List all bookings        |
| 22 | GET    | `/admin/bookings/<booking_id>`           | `bookings.view`  | Get booking details      |
| 23 | PATCH  | `/admin/bookings/<booking_id>/status`    | `bookings.update`| Update booking status    |

---

### 3.8 Customers — `/api/v1/customers`

| #  | Method | Path                                     | Auth            | Description              |
|----|--------|------------------------------------------|-----------------|--------------------------|
| 24 | GET    | `/customers/me`                          | `@require_auth` | Get my profile           |
| 25 | PUT    | `/customers/me`                          | `@require_auth` | Update my profile        |
| 26 | GET    | `/customers/me/addresses`                | `@require_auth` | List my addresses        |
| 27 | POST   | `/customers/me/addresses`                | `@require_auth` | Add address              |
| 28 | PUT    | `/customers/me/addresses/<addr_id>`      | `@require_auth` | Update address           |
| 29 | GET    | `/customers/me/wishlist`                 | `@require_auth` | Get wishlist             |
| 30 | POST   | `/customers/me/wishlist/<product_id>`    | `@require_auth` | Add to wishlist          |

---

### 3.9 Admin Customers — `/api/v1/admin/customers`

| #  | Method | Path                                 | Auth              | Description              |
|----|--------|--------------------------------------|-------------------|--------------------------|
| 31 | GET    | `/admin/customers`                   | `customers.view`  | List customers           |
| 32 | GET    | `/admin/customers/<customer_id>`     | `customers.view`  | Get customer profile     |

---

### 3.10 Notifications — `/api/v1/notifications`

| #  | Method | Path                                     | Auth            | Description              |
|----|--------|------------------------------------------|-----------------|--------------------------|
| 33 | GET    | `/notifications`                         | `@require_auth` | List my notifications    |
| 34 | POST   | `/notifications/<notif_id>/read`         | `@require_auth` | Mark notification read   |

---

### 3.11 CMS (Public) — `/api/v1/cms`

| #  | Method | Path                       | Auth  | Description              |
|----|--------|----------------------------|-------|--------------------------|
| 35 | GET    | `/cms/pages`               | None  | List published pages     |
| 36 | GET    | `/cms/banners`             | None  | Active banners           |
| 37 | GET    | `/cms/faqs`                | None  | Published FAQs           |

---

### 3.12 CMS (Admin) — `/api/v1/admin/cms`

| #  | Method | Path                                | Auth              | Description              |
|----|--------|-------------------------------------|-------------------|--------------------------|
| 38 | GET    | `/admin/cms/pages`                  | `content.view`    | List all pages           |
| 39 | POST   | `/admin/cms/pages`                  | `content.create`  | Create page              |
| 40 | PUT    | `/admin/cms/pages/<page_id>`        | `content.update`  | Update page              |
| 41 | DELETE | `/admin/cms/pages/<page_id>`        | `content.update`  | Delete page              |
| 42 | GET    | `/admin/cms/banners`                | `content.view`    | List banners             |

---

### 3.13 Analytics — `/api/v1/admin/analytics`

| #  | Method | Path                                | Auth              | Description              |
|----|--------|-------------------------------------|-------------------|--------------------------|
| 43 | GET    | `/admin/analytics/dashboard`        | `analytics.view`  | Dashboard summary        |
| 44 | GET    | `/admin/analytics/revenue`          | `analytics.view`  | Revenue over time        |
| 45 | GET    | `/admin/analytics/top-products`     | `analytics.view`  | Best-selling products    |
| 46 | GET    | `/admin/analytics/channels`         | `analytics.view`  | Sales by channel         |
| 47 | GET    | `/admin/analytics/social-agent`     | `analytics.view`  | Social agent metrics     |

---

### 3.14 Settings — `/api/v1/admin/settings`

| #  | Method | Path                       | Auth               | Description              |
|----|--------|----------------------------|---------------------|--------------------------|
| 48 | GET    | `/admin/settings`          | `settings.view`    | Get store settings       |
| 49 | PUT    | `/admin/settings`          | `settings.update`  | Update store settings    |

---

### 3.15 Feature Flags — `/api/v1/admin/feature-flags`

| #  | Method | Path                                     | Auth               | Description              |
|----|--------|------------------------------------------|---------------------|--------------------------|
| 50 | GET    | `/admin/feature-flags`                   | `settings.view`    | List feature flags       |
| 51 | PATCH  | `/admin/feature-flags/<flag_key>`        | `settings.update`  | Toggle flag              |

---

### 3.16 Roles & Permissions — `/api/v1/admin/roles`

| #  | Method | Path                                     | Auth             | Description              |
|----|--------|------------------------------------------|------------------|--------------------------|
| 52 | GET    | `/admin/roles`                           | `staff.view`     | List roles               |
| 53 | GET    | `/admin/roles/<role_id>/permissions`     | `staff.view`     | Get role's permissions   |
| 54 | PUT    | `/admin/roles/<role_id>/permissions`     | `staff.update`   | Set role's permissions   |

---

### 3.17 Staff — `/api/v1/admin/staff`

| #  | Method | Path                                     | Auth             | Description              |
|----|--------|------------------------------------------|------------------|--------------------------|
| 55 | GET    | `/admin/staff`                           | `staff.view`     | List staff members       |
| 56 | POST   | `/admin/staff/<user_id>/roles`           | `staff.update`   | Assign roles to user     |
| 57 | POST   | `/admin/staff/<user_id>/deactivate`      | `staff.update`   | Deactivate staff         |

---

### 3.18 Audit Logs — `/api/v1/admin/audit-logs`

| #  | Method | Path                        | Auth           | Description              |
|----|--------|-----------------------------|----------------|--------------------------|
| 58 | GET    | `/admin/audit-logs`         | `audit.view`   | List audit entries       |

---

### 3.19 Business Rules — `/api/v1/admin/rules`

| #  | Method | Path                        | Auth                | Description              |
|----|--------|-----------------------------|---------------------|--------------------------|
| 59 | GET    | `/admin/rules`              | `settings.view`    | List rules               |
| 60 | POST   | `/admin/rules`              | `settings.create`  | Create rule              |
| 61 | POST   | `/admin/rules/test`         | `settings.view`    | Test rule evaluation     |

---

### 3.20 Themes — `/api/v1/admin/themes`

| #  | Method | Path                                  | Auth                | Description              |
|----|--------|---------------------------------------|---------------------|--------------------------|
| 62 | POST   | `/admin/themes/generate`              | `settings.create`  | Generate theme           |
| 63 | GET    | `/admin/themes`                       | `settings.view`    | List themes              |
| 64 | GET    | `/admin/themes/active`                | `settings.view`    | Get active theme         |
| 65 | POST   | `/admin/themes/<theme_id>/activate`   | `settings.update`  | Activate theme           |

---

### 3.21 Social Commerce Agent — `/api/v1/social`

| #  | Method | Path                                    | Auth             | Description              |
|----|--------|-----------------------------------------|------------------|--------------------------|
| 66 | GET    | `/social/whatsapp/webhook`              | None (hub token) | WhatsApp verify          |
| 67 | POST   | `/social/whatsapp/webhook`              | None             | WhatsApp incoming msg    |
| 68 | POST   | `/social/webchat/message`               | None             | Web chat message         |
| 69 | GET    | `/social/sessions/<session_id>`         | `orders.view`    | Inspect session (admin)  |

---

### 3.22 Payment Webhooks — `/api/v1/webhooks`

| #  | Method | Path                             | Auth              | Description              |
|----|--------|----------------------------------|-------------------|--------------------------|
| 70 | POST   | `/webhooks/payment/stripe`       | Signature header  | Stripe events            |
| 71 | POST   | `/webhooks/payment/razorpay`     | Signature header  | Razorpay events          |

---

### 3.23 AI Tools — `/api/v1/admin/ai`

| #  | Method | Path                                | Auth                | Description              |
|----|--------|-------------------------------------|---------------------|--------------------------|
| 72 | POST   | `/admin/ai/enrich-product`          | `products.edit`    | AI product enrichment    |
| 73 | GET    | `/admin/ai/insights`                | `analytics.view`   | AI business insights     |
| 74 | POST   | `/admin/ai/support-assist`          | `orders.view`      | AI support assistance    |
| 75 | POST   | `/admin/ai/blog-outline`            | `content.create`   | AI blog outline          |

---

### 3.24 Storefront Pages (HTML)

| #  | Method | Path                | Description            |
|----|--------|---------------------|------------------------|
| 76 | GET    | `/`                 | Home page              |
| 77 | GET    | `/shop`             | Product listing        |
| 78 | GET    | `/product/<slug>`   | Product detail         |
| 79 | GET    | `/cart`             | Cart                   |
| 80 | GET    | `/services`         | Services page          |
| 81 | GET    | `/contact`          | Contact page           |
| 82 | GET    | `/account`          | User account           |
| 83 | GET    | `/page/<slug>`      | CMS page               |
| 84 | GET    | `/about`            | About page             |
| 85 | GET    | `/admin`            | Admin dashboard        |
| 86 | GET    | `/admin/orders`     | Admin orders           |
| 87 | GET    | `/admin/products`   | Admin products         |
| 88 | GET    | `/admin/customers`  | Admin customers        |
| 89 | GET    | `/admin/bookings`   | Admin bookings         |
| 90 | GET    | `/admin/analytics`  | Admin analytics        |
| 91 | GET    | `/admin/settings`   | Admin settings         |

### 3.25 Health

| #  | Method | Path       | Description     |
|----|--------|------------|-----------------|
| 92 | GET    | `/health`  | Health check    |

---

## 4. Critical Endpoint Examples

### 4.1 POST `/api/v1/auth/register` — Customer Registration

**Request:**

```http
POST /api/v1/auth/register HTTP/1.1
Host: api.makeinwood.com
Content-Type: application/json
```

```json
{
  "email": "nizar@example.com",
  "password": "Cedar2025!",
  "first_name": "Nizar",
  "last_name": "Hamad",
  "phone": "+971501234567"
}
```

**Validation rules:**  
- `email` — valid email, required  
- `password` — 8-128 chars, must contain uppercase + lowercase + digit, required  
- `first_name` — 1-100 chars, required  
- `last_name` — 1-100 chars, required  
- `phone` — ≤20 chars, optional  

**201 Created:**

```json
{
  "success": true,
  "data": {
    "user": {
      "id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "email": "nizar@example.com",
      "first_name": "Nizar",
      "last_name": "Hamad",
      "phone": "+971501234567",
      "role": "customer",
      "created_at": "2025-06-01T12:00:00+00:00"
    },
    "tokens": {
      "access_token": "eyJhbGciOiJIUzI1NiIs...",
      "refresh_token": "dGhpcyBpcyBhIHJlZnJl...",
      "token_type": "Bearer",
      "expires_in": 3600
    }
  },
  "message": "Account created successfully.",
  "meta": {
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": "2025-06-01T12:00:00.000000+00:00"
  }
}
```

**400 Validation Error:**

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input.",
    "details": {
      "errors": {
        "email": "Not a valid email address.",
        "password": "Must contain at least one uppercase letter, one lowercase letter, and one digit."
      }
    },
    "errors": {
      "email": "Not a valid email address.",
      "password": "Must contain at least one uppercase letter, one lowercase letter, and one digit."
    }
  },
  "meta": {
    "request_id": "661e8400-e29b-41d4-a716-446655440001",
    "timestamp": "2025-06-01T12:00:01.000000+00:00"
  }
}
```

**409 Conflict (duplicate email):**

```json
{
  "success": false,
  "error": {
    "code": "CONFLICT",
    "message": "An account with this email already exists.",
    "details": null,
    "errors": null
  },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

---

### 4.2 POST `/api/v1/admin/products` — Create Product

**Request:**

```http
POST /api/v1/admin/products HTTP/1.1
Host: api.makeinwood.com
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json
```

```json
{
  "name": "Walnut Serving Board — Large",
  "description": "Hand-finished black walnut serving board, food-safe mineral oil finish. 45×25 cm.",
  "product_type": "physical",
  "base_price": 3200.00,
  "compare_at_price": 3800.00,
  "cost_price": 1400.00,
  "currency": "INR",
  "sku": "WLN-SRV-LG-001",
  "barcode": "8901234567890",
  "weight": 1.8,
  "weight_unit": "kg",
  "requires_shipping": true,
  "track_inventory": true,
  "status": "active",
  "category_ids": [3, 7],
  "tags": ["walnut", "serving", "kitchen", "gift"],
  "seo_title": "Walnut Serving Board — Handcrafted | MakeinWood",
  "seo_description": "Artisan walnut serving board, food-safe finish. Perfect for cheese & charcuterie."
}
```

**Validation rules:**  
- `name` — 1-255 chars, required  
- `base_price` — Decimal > 0, required  
- `product_type` — `physical` | `digital` | `booking`, default `physical`  
- `currency` — exactly 3 chars, default `USD`  
- `sku` — ≤100 chars  
- `status` — `draft` | `active` | `archived`, default `draft`  
- `category_ids` — list of integers  
- `tags` — list of strings  

**201 Created:**

```json
{
  "success": true,
  "data": {
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "name": "Walnut Serving Board — Large",
    "slug": "walnut-serving-board-large",
    "description": "Hand-finished black walnut serving board, food-safe mineral oil finish. 45×25 cm.",
    "product_type": "physical",
    "base_price": "3200.00",
    "compare_at_price": "3800.00",
    "cost_price": "1400.00",
    "currency": "INR",
    "sku": "WLN-SRV-LG-001",
    "barcode": "8901234567890",
    "weight": "1.80",
    "weight_unit": "kg",
    "requires_shipping": true,
    "track_inventory": true,
    "quantity": 0,
    "status": "active",
    "is_featured": false,
    "categories": [
      { "id": 3, "name": "Serving Boards" },
      { "id": 7, "name": "Kitchen" }
    ],
    "images": [],
    "variants": [],
    "tags": ["walnut", "serving", "kitchen", "gift"],
    "seo_title": "Walnut Serving Board — Handcrafted | MakeinWood",
    "seo_description": "Artisan walnut serving board, food-safe finish. Perfect for cheese & charcuterie.",
    "created_by": "admin-user-uuid",
    "created_at": "2025-06-01T14:30:00+00:00",
    "updated_at": "2025-06-01T14:30:00+00:00"
  },
  "message": "Product created.",
  "meta": {
    "request_id": "772e8400-e29b-41d4-a716-446655440002",
    "timestamp": "2025-06-01T14:30:00.000000+00:00"
  }
}
```

**403 Forbidden (missing `products.create` permission):**

```json
{
  "success": false,
  "error": {
    "code": "AUTHORIZATION_ERROR",
    "message": "You do not have permission to perform this action.",
    "details": null,
    "errors": null
  },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

---

### 4.3 PATCH `/api/v1/admin/orders/{order_id}/status` — Update Order Status

**Request:**

```http
PATCH /api/v1/admin/orders/ORD-20250601-A1B2C3/status HTTP/1.1
Host: api.makeinwood.com
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json
```

```json
{
  "status": "confirmed"
}
```

**Validation rules:**  
- `status` — required string, validated manually (not schema-based)  
- Valid transitions enforced in service layer: `pending` → `confirmed` → `processing` → `shipped` → `delivered`  
- Also: `pending` → `cancelled`, any status → `refunded` (via refund flow)  

**200 OK:**

```json
{
  "success": true,
  "data": {
    "id": "ORD-20250601-A1B2C3",
    "order_number": "MIW-20250601-0042",
    "status": "confirmed",
    "previous_status": "pending",
    "customer_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
    "channel": "web",
    "subtotal": "6400.00",
    "shipping_amount": "0.00",
    "tax_amount": "1152.00",
    "discount_amount": "0.00",
    "total_amount": "7552.00",
    "currency": "INR",
    "payment_status": "paid",
    "items": [
      {
        "id": "item-uuid-1",
        "product_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "product_name": "Walnut Serving Board — Large",
        "variant_id": null,
        "variant_name": null,
        "quantity": 2,
        "unit_price": "3200.00",
        "total_price": "6400.00"
      }
    ],
    "shipping_address": {
      "line1": "Villa 42, Al Raha Gardens",
      "line2": null,
      "city": "Abu Dhabi",
      "state": "Abu Dhabi",
      "postal_code": "00000",
      "country": "AE"
    },
    "tracking_number": null,
    "carrier": null,
    "notes": null,
    "created_at": "2025-06-01T10:00:00+00:00",
    "updated_at": "2025-06-01T14:45:00+00:00"
  },
  "message": "Order status updated to 'confirmed'.",
  "meta": {
    "request_id": "883e8400-e29b-41d4-a716-446655440003",
    "timestamp": "2025-06-01T14:45:00.000000+00:00"
  }
}
```

**422 Business Rule Violation (invalid transition):**

```json
{
  "success": false,
  "error": {
    "code": "BUSINESS_RULE_VIOLATION",
    "message": "Cannot transition from 'delivered' to 'confirmed'.",
    "details": { "rule": "order_status_transition" },
    "errors": null
  },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

---

### 4.4 POST `/api/v1/webhooks/payment/stripe` — Stripe Webhook

**Request:**

```http
POST /api/v1/webhooks/payment/stripe HTTP/1.1
Host: api.makeinwood.com
Content-Type: application/json
Stripe-Signature: t=1685620000,v1=5257a869...
```

```json
{
  "id": "evt_1NQ6a2CZ6qsJgndJtB6mP4qz",
  "object": "event",
  "type": "payment_intent.succeeded",
  "data": {
    "object": {
      "id": "pi_3NQ6a2CZ6qsJgndJ0H7KdPzB",
      "amount": 755200,
      "currency": "inr",
      "status": "succeeded",
      "metadata": {
        "order_id": "ORD-20250601-A1B2C3"
      }
    }
  },
  "created": 1685620000,
  "livemode": true
}
```

**Processing pipeline (internal):**  
1. Verify `Stripe-Signature` against webhook secret  
2. Check `_is_event_processed(event_id)` → if true, return `200 "Already processed"`  
3. Parse `event.type` → dispatch to handler  
4. `_handle_payment_succeeded`: UPDATE `payments SET status='captured'`, UPDATE `orders` payment_status → `paid`, status → `confirmed`  
5. `_mark_event_processed(event_id)` → INSERT into `webhook_events`  
6. `audit_log("payment.succeeded", ...)` with `actor_type="webhook"`  

**200 OK (processed):**

```json
{
  "success": true,
  "data": null,
  "message": "Processed",
  "meta": {
    "request_id": "994e8400-e29b-41d4-a716-446655440004",
    "timestamp": "2025-06-01T14:50:00.000000+00:00"
  }
}
```

**200 OK (duplicate — idempotent):**

```json
{
  "success": true,
  "data": null,
  "message": "Already processed",
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

**400 Bad Request (invalid signature):**

```json
{
  "success": false,
  "error": {
    "code": "ERROR",
    "message": "Invalid signature",
    "details": null,
    "errors": null
  },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

**Handled event types:**

| Stripe Event                    | Handler                       | Effect                                   |
|---------------------------------|-------------------------------|------------------------------------------|
| `payment_intent.succeeded`      | `_handle_payment_succeeded`   | Payment → `captured`, Order → `confirmed`|
| `payment_intent.payment_failed` | `_handle_payment_failed`      | Payment → `failed`, error stored         |
| `charge.refunded`               | `_handle_refund_processed`    | Audit log entry                          |
| `charge.dispute.created`        | `_handle_dispute_created`     | Audit log entry (warning)                |

---

### 4.5 POST `/api/v1/social/webchat/message` — Social Commerce Chat

**Request:**

```http
POST /api/v1/social/webchat/message HTTP/1.1
Host: api.makeinwood.com
Content-Type: application/json
```

```json
{
  "message": "Do you have walnut cutting boards under 3000?",
  "session_id": "web_a1b2c3d4e5f6",
  "customer_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479"
}
```

**Validation rules:**  
- `message` — non-empty after trim, required  
- `session_id` — optional; auto-generated as `web_{uuid12}` if absent  
- `customer_id` — optional; links conversation to customer profile  

**200 OK:**

```json
{
  "success": true,
  "data": {
    "session_id": "web_a1b2c3d4e5f6",
    "reply": "Yes! We have the Walnut Cutting Board (Medium) at ₹2,800 and the Mini Walnut Board at ₹1,500. Both are food-safe finished. Would you like to see details or add one to your cart?",
    "state": "PRODUCT_SEARCH",
    "suggested_products": [
      {
        "id": "prod-uuid-1",
        "name": "Walnut Cutting Board — Medium",
        "price": "2800.00",
        "slug": "walnut-cutting-board-medium"
      },
      {
        "id": "prod-uuid-2",
        "name": "Mini Walnut Board",
        "price": "1500.00",
        "slug": "mini-walnut-board"
      }
    ],
    "quick_replies": [
      "Show me the medium board",
      "Add medium to cart",
      "Show me something bigger"
    ]
  },
  "message": null,
  "meta": {
    "request_id": "aa5e8400-e29b-41d4-a716-446655440005",
    "timestamp": "2025-06-01T15:00:00.000000+00:00"
  }
}
```

**400 Validation Error (empty message):**

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Message is required.",
    "details": null,
    "errors": null
  },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

---

## 5. SQL Server DDL — Core Tables

> Dialect: **Microsoft SQL Server 2019+** (T-SQL)  
> Collation: database default (`Latin1_General_CI_AS`)  
> All timestamps: `DATETIME2` in UTC via `GETUTCDATE()`  
> UUIDs: `NVARCHAR(36)` — generated application-side (`uuid4`)  
> JSON columns: `NVARCHAR(MAX)` — validated application-side  

```sql
-- ============================================================
-- MakeinWood — Core DDL (SQL Server)
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 1. USERS / AUTH
-- ────────────────────────────────────────────────────────────

CREATE TABLE users (
    id              NVARCHAR(36)   NOT NULL PRIMARY KEY,
    email           NVARCHAR(255)  NOT NULL UNIQUE,
    password_hash   NVARCHAR(255)  NOT NULL,
    first_name      NVARCHAR(100)  NOT NULL,
    last_name       NVARCHAR(100)  NOT NULL,
    phone           NVARCHAR(20)   NULL,
    avatar_url      NVARCHAR(500)  NULL,
    email_verified  BIT            NOT NULL DEFAULT 0,
    is_active       BIT            NOT NULL DEFAULT 1,
    last_login_at   DATETIME2      NULL,
    created_at      DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at      DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    deleted_at      DATETIME2      NULL                          -- soft delete
);

CREATE TABLE roles (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    name        NVARCHAR(50)   NOT NULL UNIQUE,
    description NVARCHAR(200)  NULL,
    is_system   BIT            NOT NULL DEFAULT 0,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE permissions (
    id   INT            IDENTITY(1,1) PRIMARY KEY,
    code NVARCHAR(100)  NOT NULL UNIQUE,                       -- e.g. 'products.create'
    name NVARCHAR(200)  NOT NULL
);

CREATE TABLE user_roles (
    user_id  NVARCHAR(36)  NOT NULL REFERENCES users(id),
    role_id  INT           NOT NULL REFERENCES roles(id),
    PRIMARY KEY (user_id, role_id)
);

CREATE TABLE role_permissions (
    role_id       INT NOT NULL REFERENCES roles(id),
    permission_id INT NOT NULL REFERENCES permissions(id),
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE refresh_tokens (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id    NVARCHAR(36)  NOT NULL REFERENCES users(id),
    token_hash NVARCHAR(255) NOT NULL,
    expires_at DATETIME2     NOT NULL,
    is_revoked BIT           NOT NULL DEFAULT 0,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE addresses (
    id          NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id     NVARCHAR(36)  NOT NULL REFERENCES users(id),
    label       NVARCHAR(50)  NULL,                              -- 'home', 'office'
    first_name  NVARCHAR(100) NOT NULL,
    last_name   NVARCHAR(100) NOT NULL,
    phone       NVARCHAR(20)  NULL,
    line1       NVARCHAR(255) NOT NULL,
    line2       NVARCHAR(255) NULL,
    city        NVARCHAR(100) NOT NULL,
    state       NVARCHAR(100) NULL,
    postal_code NVARCHAR(20)  NOT NULL,
    country     NVARCHAR(2)   NOT NULL DEFAULT 'IN',             -- ISO 3166-1 alpha-2
    is_default  BIT           NOT NULL DEFAULT 0,
    created_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_addresses_user ON addresses(user_id);


-- ────────────────────────────────────────────────────────────
-- 2. PRODUCTS / CATALOG
-- ────────────────────────────────────────────────────────────

CREATE TABLE categories (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    name        NVARCHAR(100)  NOT NULL,
    slug        NVARCHAR(150)  NOT NULL UNIQUE,
    description NVARCHAR(500)  NULL,
    parent_id   INT            NULL REFERENCES categories(id),   -- self-ref tree
    image_url   NVARCHAR(500)  NULL,
    sort_order  INT            NOT NULL DEFAULT 0,
    is_active   BIT            NOT NULL DEFAULT 1,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE products (
    id                NVARCHAR(36)   NOT NULL PRIMARY KEY,
    name              NVARCHAR(255)  NOT NULL,
    slug              NVARCHAR(300)  NOT NULL UNIQUE,
    description       NVARCHAR(MAX)  NULL,
    product_type      NVARCHAR(20)   NOT NULL DEFAULT 'physical',  -- physical|digital|booking
    base_price        DECIMAL(12,2)  NOT NULL,
    compare_at_price  DECIMAL(12,2)  NULL,
    cost_price        DECIMAL(12,2)  NULL,
    currency          NVARCHAR(3)    NOT NULL DEFAULT 'INR',
    sku               NVARCHAR(100)  NULL,
    barcode           NVARCHAR(100)  NULL,
    weight            DECIMAL(8,2)   NULL,
    weight_unit       NVARCHAR(5)    NOT NULL DEFAULT 'kg',        -- kg|g|lb|oz
    quantity          INT            NOT NULL DEFAULT 0,
    requires_shipping BIT            NOT NULL DEFAULT 1,
    track_inventory   BIT            NOT NULL DEFAULT 1,
    status            NVARCHAR(20)   NOT NULL DEFAULT 'draft',     -- draft|active|archived
    is_featured       BIT            NOT NULL DEFAULT 0,
    seo_title         NVARCHAR(255)  NULL,
    seo_description   NVARCHAR(500)  NULL,
    tags              NVARCHAR(MAX)  NULL,                         -- JSON array
    created_by        NVARCHAR(36)   NULL REFERENCES users(id),
    created_at        DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at        DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_products_status   ON products(status);
CREATE INDEX idx_products_slug     ON products(slug);
CREATE INDEX idx_products_featured ON products(is_featured) WHERE is_featured = 1;

CREATE TABLE product_categories (
    product_id  NVARCHAR(36) NOT NULL REFERENCES products(id),
    category_id INT          NOT NULL REFERENCES categories(id),
    PRIMARY KEY (product_id, category_id)
);

CREATE TABLE product_images (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    product_id NVARCHAR(36)  NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    url        NVARCHAR(500) NOT NULL,
    alt_text   NVARCHAR(200) NULL,
    sort_order INT           NOT NULL DEFAULT 0,
    is_primary BIT           NOT NULL DEFAULT 0,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_product_images_product ON product_images(product_id);

CREATE TABLE product_variants (
    id          NVARCHAR(36)  NOT NULL PRIMARY KEY,
    product_id  NVARCHAR(36)  NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    name        NVARCHAR(200) NOT NULL,                          -- e.g. 'Teak / Large'
    sku         NVARCHAR(100) NULL,
    price       DECIMAL(12,2) NOT NULL,
    quantity    INT           NOT NULL DEFAULT 0,
    sort_order  INT           NOT NULL DEFAULT 0,
    created_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE wishlists (
    id         INT           IDENTITY(1,1) PRIMARY KEY,
    user_id    NVARCHAR(36)  NOT NULL REFERENCES users(id),
    product_id NVARCHAR(36)  NOT NULL REFERENCES products(id),
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    UNIQUE (user_id, product_id)
);


-- ────────────────────────────────────────────────────────────
-- 3. ORDERS / ORDER ITEMS
-- ────────────────────────────────────────────────────────────

CREATE TABLE orders (
    id                  NVARCHAR(36)   NOT NULL PRIMARY KEY,
    order_number        NVARCHAR(50)   NOT NULL UNIQUE,
    customer_id         NVARCHAR(36)   NOT NULL REFERENCES users(id),
    status              NVARCHAR(30)   NOT NULL DEFAULT 'pending',
    -- pending → confirmed → processing → shipped → delivered
    -- pending → cancelled;  any → refunded (via refund flow)
    channel             NVARCHAR(20)   NOT NULL DEFAULT 'web',     -- web|whatsapp|instagram
    subtotal            DECIMAL(12,2)  NOT NULL DEFAULT 0,
    shipping_amount     DECIMAL(12,2)  NOT NULL DEFAULT 0,
    tax_amount          DECIMAL(12,2)  NOT NULL DEFAULT 0,
    discount_amount     DECIMAL(12,2)  NOT NULL DEFAULT 0,
    total_amount        DECIMAL(12,2)  NOT NULL DEFAULT 0,
    currency            NVARCHAR(3)    NOT NULL DEFAULT 'INR',
    payment_status      NVARCHAR(20)   NOT NULL DEFAULT 'unpaid',  -- unpaid|paid|refunded|partial_refund
    payment_method      NVARCHAR(30)   NULL,                       -- stripe|razorpay|cod
    discount_code       NVARCHAR(50)   NULL,
    shipping_address_id NVARCHAR(36)   NULL REFERENCES addresses(id),
    billing_address_id  NVARCHAR(36)   NULL REFERENCES addresses(id),
    tracking_number     NVARCHAR(100)  NULL,
    carrier             NVARCHAR(100)  NULL,
    notes               NVARCHAR(MAX)  NULL,
    shipped_at          DATETIME2      NULL,
    delivered_at        DATETIME2      NULL,
    cancelled_at        DATETIME2      NULL,
    created_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_status   ON orders(status);
CREATE INDEX idx_orders_number   ON orders(order_number);
CREATE INDEX idx_orders_created  ON orders(created_at DESC);

CREATE TABLE order_items (
    id           NVARCHAR(36)  NOT NULL PRIMARY KEY,
    order_id     NVARCHAR(36)  NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id   NVARCHAR(36)  NOT NULL REFERENCES products(id),
    variant_id   NVARCHAR(36)  NULL     REFERENCES product_variants(id),
    product_name NVARCHAR(255) NOT NULL,                         -- snapshot at order time
    variant_name NVARCHAR(200) NULL,
    quantity     INT           NOT NULL DEFAULT 1,
    unit_price   DECIMAL(12,2) NOT NULL,
    total_price  DECIMAL(12,2) NOT NULL                          -- unit_price × quantity
);


-- ────────────────────────────────────────────────────────────
-- 4. PAYMENTS / PAYMENT EVENTS
-- ────────────────────────────────────────────────────────────

CREATE TABLE payments (
    id                 NVARCHAR(36)  NOT NULL PRIMARY KEY,
    order_id           NVARCHAR(36)  NOT NULL REFERENCES orders(id),
    gateway            NVARCHAR(30)  NOT NULL,                    -- stripe|razorpay|cod
    gateway_payment_id NVARCHAR(255) NULL,                        -- pi_xxx / pay_xxx
    amount             DECIMAL(12,2) NOT NULL,
    currency           NVARCHAR(3)   NOT NULL DEFAULT 'INR',
    status             NVARCHAR(30)  NOT NULL DEFAULT 'pending',  -- pending|captured|failed|refunded
    error_code         NVARCHAR(100) NULL,
    error_message      NVARCHAR(500) NULL,
    captured_at        DATETIME2     NULL,
    created_at         DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_payments_order   ON payments(order_id);
CREATE INDEX idx_payments_gateway ON payments(gateway_payment_id);

CREATE TABLE payment_events (
    id          BIGINT         IDENTITY(1,1) PRIMARY KEY,
    payment_id  NVARCHAR(36)   NOT NULL REFERENCES payments(id),
    event_type  NVARCHAR(80)   NOT NULL,                          -- created|authorized|captured|failed|refunded|disputed
    gateway_ref NVARCHAR(255)  NULL,                              -- gateway event id
    amount      DECIMAL(12,2)  NULL,
    raw_payload NVARCHAR(MAX)  NULL,                              -- full gateway response JSON
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_payment_events_payment ON payment_events(payment_id);

CREATE TABLE refunds (
    id            NVARCHAR(36)  NOT NULL PRIMARY KEY,
    payment_id    NVARCHAR(36)  NOT NULL REFERENCES payments(id),
    order_id      NVARCHAR(36)  NOT NULL REFERENCES orders(id),
    amount        DECIMAL(12,2) NOT NULL,
    reason        NVARCHAR(500) NULL,
    status        NVARCHAR(30)  NOT NULL DEFAULT 'pending',       -- pending|processed|failed
    gateway_refund_id NVARCHAR(255) NULL,
    initiated_by  NVARCHAR(36)  NULL REFERENCES users(id),
    created_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    processed_at  DATETIME2     NULL
);

CREATE TABLE webhook_events (
    id           BIGINT         IDENTITY(1,1) PRIMARY KEY,
    gateway      NVARCHAR(30)   NOT NULL,
    event_id     NVARCHAR(255)  NOT NULL,                         -- gateway-provided event id
    event_type   NVARCHAR(100)  NULL,
    payload_hash NVARCHAR(64)   NULL,                             -- SHA-256 for tamper detect
    status       NVARCHAR(20)   NOT NULL DEFAULT 'processed',
    processed_at DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    UNIQUE (gateway, event_id)                                    -- idempotency constraint
);

CREATE TABLE payment_gateway_configs (
    id             INT           IDENTITY(1,1) PRIMARY KEY,
    gateway        NVARCHAR(30)  NOT NULL UNIQUE,
    display_name   NVARCHAR(100) NOT NULL,
    is_active      BIT           NOT NULL DEFAULT 0,
    is_test_mode   BIT           NOT NULL DEFAULT 1,
    config_json    NVARCHAR(MAX) NOT NULL,                        -- encrypted at rest
    supported_currencies NVARCHAR(500) NOT NULL DEFAULT 'INR',
    webhook_secret NVARCHAR(255) NULL,
    created_at     DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at     DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);


-- ────────────────────────────────────────────────────────────
-- 5. CONVERSATIONS / MESSAGES
-- ────────────────────────────────────────────────────────────

CREATE TABLE conversation_sessions (
    id           NVARCHAR(36)  NOT NULL PRIMARY KEY,              -- e.g. 'wa_+971501234567'
    customer_id  NVARCHAR(36)  NULL REFERENCES users(id),
    channel      NVARCHAR(20)  NOT NULL DEFAULT 'web',            -- web|whatsapp|instagram
    state        NVARCHAR(50)  NOT NULL DEFAULT 'GREETING',
    country_code NVARCHAR(5)   NULL,
    abuse_strikes INT          NOT NULL DEFAULT 0,
    context_json NVARCHAR(MAX) NULL,                              -- agent memory / cart state
    started_at   DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    last_active  DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    closed_at    DATETIME2     NULL
);

CREATE TABLE conversation_messages (
    id           BIGINT        IDENTITY(1,1) PRIMARY KEY,
    session_id   NVARCHAR(36)  NOT NULL REFERENCES conversation_sessions(id),
    role         NVARCHAR(20)  NOT NULL,                          -- customer|agent|system|tool
    content      NVARCHAR(MAX) NOT NULL,
    tool_calls   NVARCHAR(MAX) NULL,                              -- JSON: tool invocations
    token_count  INT           NULL,
    created_at   DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_conversations_session ON conversation_messages(session_id);
CREATE INDEX idx_conversations_created ON conversation_messages(created_at DESC);


-- ────────────────────────────────────────────────────────────
-- 6. BOOKINGS / SERVICES
-- ────────────────────────────────────────────────────────────

CREATE TABLE services (
    id               INT           IDENTITY(1,1) PRIMARY KEY,
    name             NVARCHAR(200) NOT NULL,
    slug             NVARCHAR(250) NOT NULL UNIQUE,
    description      NVARCHAR(MAX) NULL,
    price            DECIMAL(10,2) NOT NULL,
    duration_minutes INT           NOT NULL,
    is_active        BIT           NOT NULL DEFAULT 1,
    max_daily_slots  INT           NOT NULL DEFAULT 4,
    created_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE bookings (
    id              NVARCHAR(36)  NOT NULL PRIMARY KEY,
    customer_id     NVARCHAR(36)  NOT NULL REFERENCES users(id),
    service_id      INT           NOT NULL REFERENCES services(id),
    booking_date    DATE          NOT NULL,
    start_time      TIME          NOT NULL,
    end_time        TIME          NOT NULL,
    status          NVARCHAR(20)  NOT NULL DEFAULT 'pending',     -- pending|confirmed|completed|cancelled
    customer_notes  NVARCHAR(500) NULL,
    admin_notes     NVARCHAR(500) NULL,
    created_at      DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at      DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_bookings_customer ON bookings(customer_id);
CREATE INDEX idx_bookings_date     ON bookings(booking_date);


-- ────────────────────────────────────────────────────────────
-- 7. CMS
-- ────────────────────────────────────────────────────────────

CREATE TABLE cms_pages (
    id               NVARCHAR(36)  NOT NULL PRIMARY KEY,
    title            NVARCHAR(300) NOT NULL,
    slug             NVARCHAR(350) NOT NULL UNIQUE,
    content          NVARCHAR(MAX) NULL,
    meta_title       NVARCHAR(200) NULL,
    meta_description NVARCHAR(500) NULL,
    status           NVARCHAR(20)  NOT NULL DEFAULT 'draft',      -- draft|published
    created_by       NVARCHAR(36)  NULL REFERENCES users(id),
    created_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE banners (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    title      NVARCHAR(200) NOT NULL,
    subtitle   NVARCHAR(300) NULL,
    image_url  NVARCHAR(500) NOT NULL,
    link_url   NVARCHAR(500) NULL,
    sort_order INT           NOT NULL DEFAULT 0,
    is_active  BIT           NOT NULL DEFAULT 1,
    start_date DATETIME2     NULL,
    end_date   DATETIME2     NULL,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE faqs (
    id         INT           IDENTITY(1,1) PRIMARY KEY,
    question   NVARCHAR(500) NOT NULL,
    answer     NVARCHAR(MAX) NOT NULL,
    category   NVARCHAR(100) NULL,
    sort_order INT           NOT NULL DEFAULT 0,
    is_active  BIT           NOT NULL DEFAULT 1,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);


-- ────────────────────────────────────────────────────────────
-- 8. BUSINESS RULES / DISCOUNTS
-- ────────────────────────────────────────────────────────────

CREATE TABLE business_rules (
    id          INT           IDENTITY(1,1) PRIMARY KEY,
    category    NVARCHAR(50)  NOT NULL,                           -- payment|cod|refund|pricing|shipping|fraud
    name        NVARCHAR(200) NOT NULL,
    description NVARCHAR(500) NULL,
    conditions  NVARCHAR(MAX) NOT NULL,                           -- JSON DSL
    actions     NVARCHAR(MAX) NOT NULL,                           -- JSON
    priority    INT           NOT NULL DEFAULT 100,
    is_active   BIT           NOT NULL DEFAULT 1,
    created_by  NVARCHAR(36)  NULL REFERENCES users(id),
    created_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_rules_category ON business_rules(category, is_active);

CREATE TABLE discount_codes (
    id              NVARCHAR(36)  NOT NULL PRIMARY KEY,
    code            NVARCHAR(50)  NOT NULL UNIQUE,
    description     NVARCHAR(300) NULL,
    discount_type   NVARCHAR(20)  NOT NULL DEFAULT 'percentage',  -- percentage|fixed
    discount_value  DECIMAL(10,2) NOT NULL,
    min_order_value DECIMAL(10,2) NULL,
    max_uses        INT           NULL,
    current_uses    INT           NOT NULL DEFAULT 0,
    starts_at       DATETIME2     NULL,
    expires_at      DATETIME2     NULL,
    is_active       BIT           NOT NULL DEFAULT 1,
    created_at      DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);


-- ────────────────────────────────────────────────────────────
-- 9. SHIPPING
-- ────────────────────────────────────────────────────────────

CREATE TABLE shipping_zones (
    id   INT           IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(100) NOT NULL,
    countries NVARCHAR(MAX) NOT NULL DEFAULT '["IN"]'             -- JSON array of ISO codes
);

CREATE TABLE shipping_rates (
    id              INT           IDENTITY(1,1) PRIMARY KEY,
    zone_id         INT           NOT NULL REFERENCES shipping_zones(id),
    name            NVARCHAR(100) NOT NULL,
    min_weight      DECIMAL(8,2)  NULL,
    max_weight      DECIMAL(8,2)  NULL,
    min_order_value DECIMAL(12,2) NULL,
    rate            DECIMAL(10,2) NOT NULL,
    is_active       BIT           NOT NULL DEFAULT 1
);


-- ────────────────────────────────────────────────────────────
-- 10. NOTIFICATIONS
-- ────────────────────────────────────────────────────────────

CREATE TABLE notifications (
    id           NVARCHAR(36)  NOT NULL PRIMARY KEY,
    recipient    NVARCHAR(255) NOT NULL,                          -- email or phone
    channel      NVARCHAR(20)  NOT NULL,                          -- email|sms|push
    subject      NVARCHAR(300) NULL,
    template     NVARCHAR(100) NOT NULL,
    context_json NVARCHAR(MAX) NULL,
    status       NVARCHAR(20)  NOT NULL DEFAULT 'pending',        -- pending|sent|failed
    created_at   DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE in_app_notifications (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id    NVARCHAR(36)  NOT NULL REFERENCES users(id),
    event_type NVARCHAR(100) NOT NULL,
    title      NVARCHAR(300) NOT NULL,
    message    NVARCHAR(MAX) NULL,
    is_read    BIT           NOT NULL DEFAULT 0,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_in_app_notif_user ON in_app_notifications(user_id, is_read);

CREATE TABLE notification_preferences (
    user_id          NVARCHAR(36)  NOT NULL PRIMARY KEY REFERENCES users(id),
    preferences_json NVARCHAR(MAX) NOT NULL DEFAULT '{"email":true,"sms":false,"push":false}',
    updated_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);


-- ────────────────────────────────────────────────────────────
-- 11. THEMES
-- ────────────────────────────────────────────────────────────

CREATE TABLE themes (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    name       NVARCHAR(100) NOT NULL,
    tokens     NVARCHAR(MAX) NOT NULL,                            -- full design-tokens JSON
    css        NVARCHAR(MAX) NULL,                                -- generated CSS
    is_active  BIT           NOT NULL DEFAULT 0,
    preview    NVARCHAR(MAX) NULL,                                -- preview screenshot URL / data
    created_by NVARCHAR(36)  NULL REFERENCES users(id),
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);


-- ────────────────────────────────────────────────────────────
-- 12. ADMIN / SETTINGS / AUDIT
-- ────────────────────────────────────────────────────────────

CREATE TABLE store_settings (
    setting_key   NVARCHAR(100) NOT NULL PRIMARY KEY,
    setting_value NVARCHAR(MAX) NOT NULL,
    category      NVARCHAR(50)  NULL DEFAULT 'general',
    description   NVARCHAR(300) NULL,
    created_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE feature_flags (
    flag_key    NVARCHAR(100) NOT NULL PRIMARY KEY,
    description NVARCHAR(300) NULL,
    is_enabled  BIT           NOT NULL DEFAULT 0,
    updated_by  NVARCHAR(36)  NULL REFERENCES users(id),
    created_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE audit_log (
    id            BIGINT        IDENTITY(1,1) PRIMARY KEY,
    action        NVARCHAR(200) NOT NULL,                         -- e.g. 'product.created'
    actor_id      NVARCHAR(36)  NULL,
    actor_email   NVARCHAR(255) NULL,
    actor_type    NVARCHAR(20)  NULL DEFAULT 'user',              -- user|webhook|system|agent
    resource_type NVARCHAR(50)  NULL,
    resource_id   NVARCHAR(36)  NULL,
    details_json  NVARCHAR(MAX) NULL,                             -- PII-masked
    ip_address    NVARCHAR(45)  NULL,                             -- IPv4 or IPv6
    user_agent    NVARCHAR(500) NULL,
    request_id    NVARCHAR(36)  NULL,
    performed_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
CREATE INDEX idx_audit_action   ON audit_log(action);
CREATE INDEX idx_audit_actor    ON audit_log(actor_id);
CREATE INDEX idx_audit_resource ON audit_log(resource_type, resource_id);
CREATE INDEX idx_audit_time     ON audit_log(performed_at DESC);


-- ============================================================
-- SEED DATA
-- ============================================================

-- Roles
SET IDENTITY_INSERT roles ON;
INSERT INTO roles (id, name, description, is_system) VALUES
    (1, 'super_admin', 'Full system access',       1),
    (2, 'admin',       'Store administrator',       1),
    (3, 'manager',     'Operations manager',        1),
    (4, 'support',     'Customer support agent',    1),
    (5, 'customer',    'Regular customer',           1);
SET IDENTITY_INSERT roles OFF;

-- Permissions (21 rows)
SET IDENTITY_INSERT permissions ON;
INSERT INTO permissions (id, code, name) VALUES
    ( 1, 'products.view',   'View products'),
    ( 2, 'products.create', 'Create products'),
    ( 3, 'products.update', 'Update products'),
    ( 4, 'products.delete', 'Delete products'),
    ( 5, 'orders.view',     'View orders'),
    ( 6, 'orders.update',   'Update orders'),
    ( 7, 'orders.refund',   'Process refunds'),
    ( 8, 'customers.view',  'View customers'),
    ( 9, 'customers.update','Update customers'),
    (10, 'bookings.view',   'View bookings'),
    (11, 'bookings.update', 'Update bookings'),
    (12, 'content.view',    'View CMS content'),
    (13, 'content.create',  'Create CMS content'),
    (14, 'content.update',  'Update CMS content'),
    (15, 'analytics.view',  'View analytics'),
    (16, 'settings.view',   'View settings'),
    (17, 'settings.create', 'Create settings'),
    (18, 'settings.update', 'Update settings'),
    (19, 'staff.view',      'View staff'),
    (20, 'staff.update',    'Update staff'),
    (21, 'audit.view',      'View audit logs');
SET IDENTITY_INSERT permissions OFF;

-- super_admin gets ALL permissions
INSERT INTO role_permissions (role_id, permission_id)
SELECT 1, id FROM permissions;

-- admin gets all EXCEPT audit.view
INSERT INTO role_permissions (role_id, permission_id)
SELECT 2, id FROM permissions WHERE code != 'audit.view';

-- Feature flags
INSERT INTO feature_flags (flag_key, description, is_enabled) VALUES
    ('social_agent_enabled',    'Social commerce AI agent',         1),
    ('theme_engine_enabled',    'Dynamic theme engine',             1),
    ('cod_enabled',             'Cash-on-delivery payments',        1),
    ('international_shipping',  'International shipping support',   0),
    ('booking_system',          'Service booking system',           1),
    ('ai_product_enrichment',   'AI product description enrichment',1),
    ('multi_currency',          'Multi-currency support',           0),
    ('reviews_enabled',         'Customer reviews & ratings',       0);

-- Store settings
INSERT INTO store_settings (setting_key, setting_value, category, description) VALUES
    ('store_name',              'MakeinWood',           'general',   'Store display name'),
    ('store_email',             'hello@makeinwood.com',  'general',  'Primary contact email'),
    ('store_phone',             '+91-9876543210',        'general',  'Primary phone number'),
    ('store_currency',          'INR',                   'general',  'Default currency'),
    ('store_country',           'IN',                    'general',  'Store country (ISO)'),
    ('tax_rate',                '18',                    'tax',      'Tax rate percentage'),
    ('free_shipping_threshold', '2000',                  'shipping', 'Min order for free shipping'),
    ('default_shipping_rate',   '150',                   'shipping', 'Default shipping cost'),
    ('return_window_days',      '7',                     'policy',   'Return window in days'),
    ('exchange_window_days',    '15',                    'policy',   'Exchange window in days');

-- Services
INSERT INTO services (name, slug, price, duration_minutes, max_daily_slots) VALUES
    ('CNC Routing Service',       'cnc-routing',             2500.00, 120, 4),
    ('Custom Furniture Design',   'custom-furniture',        1500.00,  90, 4),
    ('Wood Restoration',          'wood-restoration',        3000.00, 180, 2),
    ('Carpentry Consultation',    'carpentry-consultation',   500.00,  60, 6);

-- Business rules
INSERT INTO business_rules (category, name, description, conditions, actions, priority) VALUES
    ('cod',      'COD Order Limit',
     'Deny COD for orders over ₹5,000',
     '{"operator":"AND","rules":[{"field":"payment_method","op":"eq","value":"cod"},{"field":"total_amount","op":"gt","value":5000}]}',
     '{"action":"deny","message":"COD is not available for orders above ₹5,000."}',
     10),
    ('shipping', 'Free Shipping Rule',
     'Free shipping for orders ≥ ₹2,000',
     '{"operator":"AND","rules":[{"field":"subtotal","op":"gte","value":2000}]}',
     '{"action":"set_shipping","value":0}',
     10),
    ('refund',   'Refund Window Check',
     'Auto-approve refunds within 7 days of delivery',
     '{"operator":"AND","rules":[{"field":"days_since_delivery","op":"lte","value":7}]}',
     '{"action":"auto_approve"}',
     10);
```

---

## 6. Idempotency & Webhook Safety

### 6.1 Idempotency Strategy

#### Client-Facing Idempotency

For mutation endpoints that risk duplicate submission (order creation, payment initiation), clients **SHOULD** send an `Idempotency-Key` header:

```http
POST /api/v1/orders HTTP/1.1
Idempotency-Key: idem_a1b2c3d4e5f6789012345678
```

**Server behavior:**

1. On first request: process normally, cache `(idempotency_key, response_body, status_code)` for 24 hours
2. On duplicate key: return the cached response without re-processing
3. If the original request is still in-flight: return `409 IDEMPOTENCY_CONFLICT`

```json
{
  "success": false,
  "error": {
    "code": "IDEMPOTENCY_CONFLICT",
    "message": "This request has already been processed.",
    "details": null,
    "errors": null
  },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

**Key format:** Clients generate a UUID v4. Keys are scoped to the authenticated user — the same key from different users are treated as different requests.

**Storage:** Idempotency keys may be stored in Redis (preferred for TTL) or a SQL table:

```sql
CREATE TABLE idempotency_keys (
    idempotency_key  NVARCHAR(64)  NOT NULL PRIMARY KEY,
    user_id          NVARCHAR(36)  NOT NULL,
    endpoint         NVARCHAR(200) NOT NULL,
    response_code    INT           NOT NULL,
    response_body    NVARCHAR(MAX) NOT NULL,
    created_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    expires_at       DATETIME2     NOT NULL
);
CREATE INDEX idx_idem_expires ON idempotency_keys(expires_at);
-- Purge job: DELETE FROM idempotency_keys WHERE expires_at < GETUTCDATE();
```

#### Webhook Idempotency

The `webhook_events` table with `UNIQUE(gateway, event_id)` serves as the idempotency store for incoming webhooks.

**Flow:**

```
  Stripe/Razorpay               MakeinWood
       │                            │
       │── POST /webhooks/stripe ──▶│
       │                            ├─ 1. Verify signature
       │                            ├─ 2. SELECT 1 FROM webhook_events
       │                            │      WHERE event_id = ?
       │                            ├─ 3. If found → 200 "Already processed"
       │                            ├─ 4. Process event (DB writes in txn)
       │                            ├─ 5. INSERT webhook_events
       │                            ├─ 6. audit_log(actor_type='webhook')
       │◀── 200 "Processed" ───────┤
```

If step 5 hits a UNIQUE violation (race from parallel delivery), the row already exists — the transaction rolls back, and the endpoint returns `200 "Already processed"`. No data corruption occurs.

### 6.2 Webhook Safety Checklist

| # | Concern                        | Implementation                                                         |
|---|-------------------------------|------------------------------------------------------------------------|
| 1 | **Signature verification**     | Every webhook verifies the gateway signature BEFORE parsing the body. Stripe uses `Stripe-Signature` (HMAC-SHA256 with timestamp). Razorpay uses `X-Razorpay-Signature` (HMAC-SHA256). Invalid signatures return `400` immediately. |
| 2 | **Idempotent processing**      | `_is_event_processed(event_id)` checks `webhook_events` table. `_mark_event_processed(event_id)` inserts after successful processing. UNIQUE constraint prevents duplicates. |
| 3 | **Atomic state transitions**   | Payment status updates + order status updates happen inside a single `TransactionManager` block. If any step fails, all changes roll back. |
| 4 | **Respond quickly (< 5s)**     | Webhook handlers execute synchronous DB writes only (no external API calls). Heavy work (email notifications, inventory sync) should be deferred to a task queue. |
| 5 | **Retry tolerance**            | Gateways retry failed webhook deliveries (Stripe: up to 3 days). Because of idempotency, retries are safe. Always return `200` for successfully processed OR already-processed events. |
| 6 | **Payload logging**            | `webhook_events.payload_hash` stores SHA-256 of the raw body for forensic comparison without storing sensitive card data. |
| 7 | **No secrets in URLs**         | Webhook URLs contain no API keys or tokens. Authentication is solely via signature headers. |
| 8 | **IP allowlisting (optional)** | For defense-in-depth, restrict webhook endpoints to gateway IP ranges at the load balancer / WAF level. |
| 9 | **Error isolation**            | Webhook processing errors are caught, logged via structlog, and return `500`. The `audit_log` call uses its own connection and `NEVER` raises — a failed audit write does not break payment processing. |
| 10| **Event type filtering**       | Only known event types are dispatched to handlers. Unknown events are silently acknowledged with `200` to prevent gateway retries. |

### 6.3 Transaction Safety Summary

| Operation            | Pattern                          | Commit required? | Rollback behavior              |
|----------------------|----------------------------------|-------------------|---------------------------------|
| Read queries         | `ReadOnlyConnection`             | No (autocommit)   | N/A                             |
| Single write         | `TransactionManager`             | Yes (explicit)    | Auto-rollback on exception      |
| Multi-table write    | `TransactionManager` (one block) | Yes (explicit)    | Auto-rollback, all-or-nothing   |
| Audit log            | Own autocommit connection        | No                | Never raises; failure is logged |
| Webhook processing   | `TransactionManager` wrapping payment + order updates, then `_mark_event_processed` in separate call | Yes | Payment+order atomic; event mark is separate (safe due to UNIQUE) |

### 6.4 Recommended Retry-Safe Patterns

```python
# ── Idempotent order creation (service layer) ──
def create_order(self, data: dict, customer_id: str, idempotency_key: str = None):
    if idempotency_key:
        existing = self._get_cached_response(idempotency_key, customer_id)
        if existing:
            return existing  # Return cached response
    
    with TransactionManager() as txn:
        order = self._build_order(data, customer_id, txn)
        self._reserve_inventory(order["items"], txn)
        self._apply_business_rules(order, txn)
        txn.commit()
    
    if idempotency_key:
        self._cache_response(idempotency_key, customer_id, order, ttl=86400)
    
    audit_log("order.created", resource_type="order",
              resource_id=order["id"], details={"channel": data.get("channel", "web")})
    
    return order
```

```python
# ── Safe webhook handler pattern ──
def handle_webhook(gateway: str, payload: bytes, signature: str):
    # 1. Verify FIRST — reject unsigned payloads at the gate
    if not verify_signature(gateway, payload, signature):
        return error_response("Invalid signature", status_code=400)
    
    event = parse_payload(payload)
    event_id = extract_event_id(event, gateway)
    
    # 2. Idempotency check
    if _is_event_processed(event_id):
        return success_response(message="Already processed")
    
    # 3. Process inside transaction
    try:
        dispatch_event(event, gateway)       # all DB writes here
        _mark_event_processed(event_id)      # separate insert (UNIQUE guard)
    except Exception as e:
        logger.error("webhook_failed", error=str(e))
        return error_response("Processing failed", status_code=500)
    
    # 4. Always 200 for processed events
    return success_response(message="Processed")
```

---

## Appendix A — Permission Matrix

| Permission         | super_admin | admin | manager | support | customer |
|--------------------|:-----------:|:-----:|:-------:|:-------:|:--------:|
| products.view      | ✓           | ✓     | ✓       | ✓       |          |
| products.create    | ✓           | ✓     | ✓       |         |          |
| products.update    | ✓           | ✓     | ✓       |         |          |
| products.delete    | ✓           | ✓     |         |         |          |
| orders.view        | ✓           | ✓     | ✓       | ✓       |          |
| orders.update      | ✓           | ✓     | ✓       |         |          |
| orders.refund      | ✓           | ✓     |         |         |          |
| customers.view     | ✓           | ✓     | ✓       | ✓       |          |
| customers.update   | ✓           | ✓     |         |         |          |
| bookings.view      | ✓           | ✓     | ✓       | ✓       |          |
| bookings.update    | ✓           | ✓     | ✓       |         |          |
| content.view       | ✓           | ✓     | ✓       |         |          |
| content.create     | ✓           | ✓     |         |         |          |
| content.update     | ✓           | ✓     |         |         |          |
| analytics.view     | ✓           | ✓     | ✓       |         |          |
| settings.view      | ✓           | ✓     |         |         |          |
| settings.create    | ✓           | ✓     |         |         |          |
| settings.update    | ✓           | ✓     |         |         |          |
| staff.view         | ✓           | ✓     |         |         |          |
| staff.update       | ✓           | ✓     |         |         |          |
| audit.view         | ✓           |       |         |         |          |

---

## Appendix B — Table Summary

| #  | Table                      | PK Type       | Row Estimate | Key Relationships              |
|----|----------------------------|---------------|-------------|-------------------------------|
| 1  | users                      | NVARCHAR(36)  | ~10K        | Root entity                    |
| 2  | roles                      | INT IDENTITY  | 5 (seeded)  | System roles                   |
| 3  | permissions                | INT IDENTITY  | 21 (seeded) | RBAC codes                     |
| 4  | user_roles                 | Composite     | ~10K        | users ↔ roles                  |
| 5  | role_permissions           | Composite     | ~100        | roles ↔ permissions            |
| 6  | refresh_tokens             | NVARCHAR(36)  | ~20K        | users (1:N)                    |
| 7  | addresses                  | NVARCHAR(36)  | ~15K        | users (1:N)                    |
| 8  | categories                 | INT IDENTITY  | ~50         | Self-referencing tree          |
| 9  | products                   | NVARCHAR(36)  | ~500        | categories (M:N), users        |
| 10 | product_categories         | Composite     | ~800        | products ↔ categories          |
| 11 | product_images             | NVARCHAR(36)  | ~2K         | products (CASCADE)             |
| 12 | product_variants           | NVARCHAR(36)  | ~1K         | products (CASCADE)             |
| 13 | wishlists                  | INT IDENTITY  | ~5K         | users ↔ products (UNIQUE)      |
| 14 | orders                     | NVARCHAR(36)  | ~50K        | users, addresses               |
| 15 | order_items                | NVARCHAR(36)  | ~120K       | orders (CASCADE), products     |
| 16 | payments                   | NVARCHAR(36)  | ~50K        | orders                          |
| 17 | payment_events             | BIGINT IDENT  | ~200K       | payments                        |
| 18 | refunds                    | NVARCHAR(36)  | ~2K         | payments, orders, users         |
| 19 | webhook_events             | BIGINT IDENT  | ~100K       | Idempotency store              |
| 20 | payment_gateway_configs    | INT IDENTITY  | 3           | Gateway settings               |
| 21 | conversation_sessions      | NVARCHAR(36)  | ~30K        | users (optional)               |
| 22 | conversation_messages      | BIGINT IDENT  | ~300K       | conversation_sessions          |
| 23 | services                   | INT IDENTITY  | 4 (seeded)  | Booking catalog                |
| 24 | bookings                   | NVARCHAR(36)  | ~5K         | users, services                |
| 25 | cms_pages                  | NVARCHAR(36)  | ~50         | users                          |
| 26 | banners                    | NVARCHAR(36)  | ~10         | Standalone                     |
| 27 | faqs                       | INT IDENTITY  | ~30         | Standalone                     |
| 28 | business_rules             | INT IDENTITY  | ~20         | users                          |
| 29 | discount_codes             | NVARCHAR(36)  | ~100        | Standalone                     |
| 30 | shipping_zones             | INT IDENTITY  | ~5          | Standalone                     |
| 31 | shipping_rates             | INT IDENTITY  | ~20         | shipping_zones                 |
| 32 | notifications              | NVARCHAR(36)  | ~100K       | Standalone                     |
| 33 | in_app_notifications       | NVARCHAR(36)  | ~50K        | users                          |
| 34 | notification_preferences   | NVARCHAR(36)  | ~10K        | users (1:1)                    |
| 35 | themes                     | NVARCHAR(36)  | ~10         | users                          |
| 36 | store_settings             | NVARCHAR(100) | 10 (seeded) | Key-value config               |
| 37 | feature_flags              | NVARCHAR(100) | 8 (seeded)  | users                          |
| 38 | audit_log                  | BIGINT IDENT  | ~1M+        | Append-only, immutable         |
| 39 | idempotency_keys           | NVARCHAR(64)  | Ephemeral   | TTL-purged                     |

**Total: 39 tables, 24 indexes, 38 FK relationships**

---

*End of specification.*
