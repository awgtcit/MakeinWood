-- =============================================================================
-- MakeinWood — V1 Initial Schema (SQL Server)
-- 40 tables · Ordered by dependencies to avoid FK errors
-- Idempotent: skips tables that already exist
-- =============================================================================

-- =============================================================================
-- PHASE 1: Core tables (no foreign keys)
-- =============================================================================

-- Users table (MUST be first - referenced by many tables)
IF OBJECT_ID('dbo.users','U') IS NULL
CREATE TABLE dbo.users (
    id                  NVARCHAR(36)   NOT NULL PRIMARY KEY,
    email               NVARCHAR(255)  NOT NULL UNIQUE,
    password_hash       NVARCHAR(255)  NOT NULL,
    first_name          NVARCHAR(100)  NOT NULL,
    last_name           NVARCHAR(100)  NOT NULL,
    full_name           NVARCHAR(200)  NULL,
    phone               NVARCHAR(20)   NULL,
    avatar_url          NVARCHAR(500)  NULL,
    status              NVARCHAR(20)   NOT NULL DEFAULT 'active',
    email_verified      BIT            NOT NULL DEFAULT 0,
    is_active           BIT            NOT NULL DEFAULT 1,
    mfa_enabled         BIT            NOT NULL DEFAULT 0,
    preferred_language  NVARCHAR(10)   NULL DEFAULT 'en',
    preferred_currency  NVARCHAR(5)    NULL DEFAULT 'INR',
    last_login_at       DATETIME2      NULL,
    created_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    deleted_at          DATETIME2      NULL
);
GO

-- Roles table (referenced by user_roles)
IF OBJECT_ID('dbo.roles','U') IS NULL
CREATE TABLE dbo.roles (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    name        NVARCHAR(50)   NOT NULL UNIQUE,
    description NVARCHAR(200)  NULL,
    is_system   BIT            NOT NULL DEFAULT 0,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

-- Permissions table (referenced by role_permissions)
IF OBJECT_ID('dbo.permissions','U') IS NULL
CREATE TABLE dbo.permissions (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    code        NVARCHAR(100)  NOT NULL UNIQUE,
    name        NVARCHAR(200)  NOT NULL,
    description NVARCHAR(500)  NULL
);
GO

-- =============================================================================
-- PHASE 2: Junction tables (depend on Phase 1)
-- =============================================================================

IF OBJECT_ID('dbo.user_roles','U') IS NULL
CREATE TABLE dbo.user_roles (
    user_id     NVARCHAR(36)  NOT NULL REFERENCES dbo.users(id),
    role_id     INT           NOT NULL REFERENCES dbo.roles(id),
    assigned_at DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    PRIMARY KEY (user_id, role_id)
);
GO

IF OBJECT_ID('dbo.role_permissions','U') IS NULL
CREATE TABLE dbo.role_permissions (
    role_id       INT NOT NULL REFERENCES dbo.roles(id),
    permission_id INT NOT NULL REFERENCES dbo.permissions(id),
    PRIMARY KEY (role_id, permission_id)
);
GO

IF OBJECT_ID('dbo.refresh_tokens','U') IS NULL
CREATE TABLE dbo.refresh_tokens (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id    NVARCHAR(36)  NOT NULL REFERENCES dbo.users(id),
    token_hash NVARCHAR(255) NOT NULL,
    expires_at DATETIME2     NOT NULL,
    is_revoked BIT           NOT NULL DEFAULT 0,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.addresses','U') IS NULL
CREATE TABLE dbo.addresses (
    id            NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id       NVARCHAR(36)  NOT NULL REFERENCES dbo.users(id),
    label         NVARCHAR(50)  NULL,
    full_name     NVARCHAR(200) NULL,
    first_name    NVARCHAR(100) NULL,
    last_name     NVARCHAR(100) NULL,
    phone         NVARCHAR(20)  NULL,
    address_line1 NVARCHAR(255) NOT NULL,
    address_line2 NVARCHAR(255) NULL,
    city          NVARCHAR(100) NOT NULL,
    state         NVARCHAR(100) NULL,
    postal_code   NVARCHAR(20)  NOT NULL,
    country_code  NVARCHAR(5)   NOT NULL DEFAULT 'IN',
    is_default    BIT           NOT NULL DEFAULT 0,
    created_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 3: Products & Catalog
-- =============================================================================

IF OBJECT_ID('dbo.categories','U') IS NULL
CREATE TABLE dbo.categories (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    name        NVARCHAR(100)  NOT NULL,
    slug        NVARCHAR(150)  NOT NULL UNIQUE,
    description NVARCHAR(500)  NULL,
    parent_id   INT            NULL REFERENCES dbo.categories(id),
    image_url   NVARCHAR(500)  NULL,
    sort_order  INT            NOT NULL DEFAULT 0,
    is_active   BIT            NOT NULL DEFAULT 1,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.products','U') IS NULL
CREATE TABLE dbo.products (
    id                      NVARCHAR(36)   NOT NULL PRIMARY KEY,
    name                    NVARCHAR(255)  NOT NULL,
    slug                    NVARCHAR(300)  NOT NULL UNIQUE,
    description             NVARCHAR(MAX)  NULL,
    description_html        NVARCHAR(MAX)  NULL,
    short_description       NVARCHAR(500)  NULL,
    ai_description          NVARCHAR(MAX)  NULL,
    ai_description_approved BIT            NULL DEFAULT 0,
    product_type            NVARCHAR(20)   NOT NULL DEFAULT 'physical',
    base_price              DECIMAL(12,2)  NOT NULL,
    compare_at_price        DECIMAL(12,2)  NULL,
    cost_price              DECIMAL(12,2)  NULL,
    currency                NVARCHAR(3)    NOT NULL DEFAULT 'INR',
    sku                     NVARCHAR(100)  NULL,
    barcode                 NVARCHAR(100)  NULL,
    weight                  DECIMAL(8,2)   NULL,
    weight_unit             NVARCHAR(5)    NOT NULL DEFAULT 'kg',
    dimensions              NVARCHAR(100)  NULL,
    material                NVARCHAR(200)  NULL,
    quantity                INT            NOT NULL DEFAULT 0,
    stock_quantity          INT            NOT NULL DEFAULT 0,
    requires_shipping       BIT            NOT NULL DEFAULT 1,
    track_inventory         BIT            NOT NULL DEFAULT 1,
    status                  NVARCHAR(20)   NOT NULL DEFAULT 'draft',
    is_featured             BIT            NOT NULL DEFAULT 0,
    seo_title               NVARCHAR(255)  NULL,
    seo_description         NVARCHAR(500)  NULL,
    tags                    NVARCHAR(MAX)  NULL,
    metadata                NVARCHAR(MAX)  NULL,
    created_by              NVARCHAR(36)   NULL REFERENCES dbo.users(id),
    created_at              DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at              DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.product_categories','U') IS NULL
CREATE TABLE dbo.product_categories (
    product_id  NVARCHAR(36) NOT NULL REFERENCES dbo.products(id) ON DELETE CASCADE,
    category_id INT          NOT NULL REFERENCES dbo.categories(id),
    PRIMARY KEY (product_id, category_id)
);
GO

IF OBJECT_ID('dbo.product_images','U') IS NULL
CREATE TABLE dbo.product_images (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    product_id NVARCHAR(36)  NOT NULL REFERENCES dbo.products(id) ON DELETE CASCADE,
    url        NVARCHAR(500) NOT NULL,
    image_url  NVARCHAR(500) NULL,
    alt_text   NVARCHAR(200) NULL,
    sort_order INT           NOT NULL DEFAULT 0,
    is_primary BIT           NOT NULL DEFAULT 0,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.product_variants','U') IS NULL
CREATE TABLE dbo.product_variants (
    id               NVARCHAR(36)  NOT NULL PRIMARY KEY,
    product_id       NVARCHAR(36)  NOT NULL REFERENCES dbo.products(id) ON DELETE CASCADE,
    name             NVARCHAR(200) NOT NULL,
    sku              NVARCHAR(100) NULL,
    barcode          NVARCHAR(100) NULL,
    price            DECIMAL(12,2) NOT NULL DEFAULT 0,
    compare_at_price DECIMAL(12,2) NULL,
    cost_price       DECIMAL(12,2) NULL,
    weight           DECIMAL(8,2)  NULL,
    quantity         INT           NOT NULL DEFAULT 0,
    option_values    NVARCHAR(MAX) NULL,
    is_active        BIT           NOT NULL DEFAULT 1,
    sort_order       INT           NOT NULL DEFAULT 0,
    created_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.inventory','U') IS NULL
CREATE TABLE dbo.inventory (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY DEFAULT NEWID(),
    variant_id NVARCHAR(36)  NOT NULL REFERENCES dbo.product_variants(id),
    quantity   INT           NOT NULL DEFAULT 0,
    reserved   INT           NOT NULL DEFAULT 0,
    updated_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.wishlists','U') IS NULL
CREATE TABLE dbo.wishlists (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id    NVARCHAR(36)  NOT NULL REFERENCES dbo.users(id),
    product_id NVARCHAR(36)  NOT NULL REFERENCES dbo.products(id),
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    UNIQUE (user_id, product_id)
);
GO

-- =============================================================================
-- PHASE 4: Orders
-- =============================================================================

IF OBJECT_ID('dbo.orders','U') IS NULL
CREATE TABLE dbo.orders (
    id                  NVARCHAR(36)   NOT NULL PRIMARY KEY,
    order_number        NVARCHAR(50)   NOT NULL UNIQUE,
    customer_id         NVARCHAR(36)   NOT NULL REFERENCES dbo.users(id),
    status              NVARCHAR(30)   NOT NULL DEFAULT 'pending',
    channel             NVARCHAR(20)   NOT NULL DEFAULT 'web',
    source_channel      NVARCHAR(20)   NULL,
    subtotal            DECIMAL(12,2)  NOT NULL DEFAULT 0,
    discount_amount     DECIMAL(12,2)  NOT NULL DEFAULT 0,
    discount_total      DECIMAL(12,2)  NOT NULL DEFAULT 0,
    shipping_amount     DECIMAL(12,2)  NOT NULL DEFAULT 0,
    shipping_total      DECIMAL(12,2)  NOT NULL DEFAULT 0,
    tax_amount          DECIMAL(12,2)  NOT NULL DEFAULT 0,
    tax_total           DECIMAL(12,2)  NOT NULL DEFAULT 0,
    total_amount        DECIMAL(12,2)  NOT NULL DEFAULT 0,
    total               DECIMAL(12,2)  NOT NULL DEFAULT 0,
    currency            NVARCHAR(3)    NOT NULL DEFAULT 'INR',
    currency_code       NVARCHAR(3)    NULL,
    payment_status      NVARCHAR(20)   NOT NULL DEFAULT 'unpaid',
    payment_method      NVARCHAR(30)   NULL,
    payment_gateway     NVARCHAR(30)   NULL,
    fulfillment_status  NVARCHAR(20)   NULL DEFAULT 'unfulfilled',
    discount_code       NVARCHAR(50)   NULL,
    shipping_address_id NVARCHAR(36)   NULL REFERENCES dbo.addresses(id),
    shipping_address    NVARCHAR(MAX)  NULL,
    billing_address_id  NVARCHAR(36)   NULL REFERENCES dbo.addresses(id),
    tracking_number     NVARCHAR(100)  NULL,
    carrier             NVARCHAR(100)  NULL,
    notes               NVARCHAR(MAX)  NULL,
    is_draft            BIT            NOT NULL DEFAULT 0,
    idempotency_key     NVARCHAR(100)  NULL,
    placed_at           DATETIME2      NULL,
    shipped_at          DATETIME2      NULL,
    delivered_at        DATETIME2      NULL,
    cancelled_at        DATETIME2      NULL,
    cancelled_reason    NVARCHAR(500)  NULL,
    created_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.order_items','U') IS NULL
CREATE TABLE dbo.order_items (
    id            NVARCHAR(36)  NOT NULL PRIMARY KEY,
    order_id      NVARCHAR(36)  NOT NULL REFERENCES dbo.orders(id) ON DELETE CASCADE,
    product_id    NVARCHAR(36)  NOT NULL REFERENCES dbo.products(id),
    variant_id    NVARCHAR(36)  NULL,
    product_name  NVARCHAR(255) NULL,
    variant_name  NVARCHAR(200) NULL,
    variant_info  NVARCHAR(500) NULL,
    name          NVARCHAR(255) NULL,
    sku           NVARCHAR(100) NULL,
    quantity      INT           NOT NULL DEFAULT 1,
    unit_price    DECIMAL(12,2) NOT NULL,
    discount      DECIMAL(12,2) NOT NULL DEFAULT 0,
    tax           DECIMAL(12,2) NOT NULL DEFAULT 0,
    total_price   DECIMAL(12,2) NULL,
    total         DECIMAL(12,2) NULL,
    line_total    DECIMAL(12,2) NULL,
    subtotal      DECIMAL(12,2) NULL,
    created_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 5: Payments
-- =============================================================================

IF OBJECT_ID('dbo.payments','U') IS NULL
CREATE TABLE dbo.payments (
    id                 NVARCHAR(36)  NOT NULL PRIMARY KEY,
    order_id           NVARCHAR(36)  NOT NULL REFERENCES dbo.orders(id),
    gateway            NVARCHAR(30)  NOT NULL,
    gateway_payment_id NVARCHAR(255) NULL,
    method             NVARCHAR(30)  NULL,
    amount             DECIMAL(12,2) NOT NULL,
    currency           NVARCHAR(3)   NOT NULL DEFAULT 'INR',
    status             NVARCHAR(30)  NOT NULL DEFAULT 'pending',
    error_code         NVARCHAR(100) NULL,
    error_message      NVARCHAR(500) NULL,
    idempotency_key    NVARCHAR(100) NULL,
    captured_at        DATETIME2     NULL,
    created_at         DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.payment_events','U') IS NULL
CREATE TABLE dbo.payment_events (
    id          BIGINT         IDENTITY(1,1) PRIMARY KEY,
    payment_id  NVARCHAR(36)   NOT NULL REFERENCES dbo.payments(id),
    event_type  NVARCHAR(80)   NOT NULL,
    gateway_ref NVARCHAR(255)  NULL,
    amount      DECIMAL(12,2)  NULL,
    raw_payload NVARCHAR(MAX)  NULL,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.refunds','U') IS NULL
CREATE TABLE dbo.refunds (
    id                NVARCHAR(36)  NOT NULL PRIMARY KEY,
    payment_id        NVARCHAR(36)  NOT NULL REFERENCES dbo.payments(id),
    order_id          NVARCHAR(36)  NOT NULL REFERENCES dbo.orders(id),
    amount            DECIMAL(12,2) NOT NULL,
    currency          NVARCHAR(3)   NULL DEFAULT 'INR',
    reason            NVARCHAR(500) NULL,
    status            NVARCHAR(30)  NOT NULL DEFAULT 'pending',
    gateway_refund_id NVARCHAR(255) NULL,
    approved_by       NVARCHAR(36)  NULL,
    initiated_by      NVARCHAR(36)  NULL REFERENCES dbo.users(id),
    created_at        DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    processed_at      DATETIME2     NULL
);
GO

IF OBJECT_ID('dbo.webhook_events','U') IS NULL
CREATE TABLE dbo.webhook_events (
    id           BIGINT         IDENTITY(1,1) PRIMARY KEY,
    gateway      NVARCHAR(30)   NOT NULL,
    event_id     NVARCHAR(255)  NOT NULL,
    event_type   NVARCHAR(100)  NULL,
    payload_hash NVARCHAR(64)   NULL,
    status       NVARCHAR(20)   NOT NULL DEFAULT 'processed',
    processed_at DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    UNIQUE (gateway, event_id)
);
GO

IF OBJECT_ID('dbo.payment_gateway_configs','U') IS NULL
CREATE TABLE dbo.payment_gateway_configs (
    id                   INT           IDENTITY(1,1) PRIMARY KEY,
    gateway              NVARCHAR(30)  NOT NULL UNIQUE,
    display_name         NVARCHAR(100) NOT NULL,
    is_active            BIT           NOT NULL DEFAULT 0,
    is_test_mode         BIT           NOT NULL DEFAULT 1,
    config_json          NVARCHAR(MAX) NOT NULL,
    supported_currencies NVARCHAR(500) NOT NULL DEFAULT 'INR',
    webhook_secret       NVARCHAR(255) NULL,
    created_at           DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at           DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 6: Conversations (Social Agent)
-- =============================================================================

IF OBJECT_ID('dbo.conversation_sessions','U') IS NULL
CREATE TABLE dbo.conversation_sessions (
    id            NVARCHAR(36)  NOT NULL PRIMARY KEY,
    customer_id   NVARCHAR(36)  NULL REFERENCES dbo.users(id),
    channel       NVARCHAR(20)  NOT NULL DEFAULT 'web',
    state         NVARCHAR(50)  NOT NULL DEFAULT 'GREETING',
    country_code  NVARCHAR(5)   NULL,
    abuse_strikes INT           NOT NULL DEFAULT 0,
    context_json  NVARCHAR(MAX) NULL,
    started_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    last_active   DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    closed_at     DATETIME2     NULL
);
GO

IF OBJECT_ID('dbo.conversation_messages','U') IS NULL
CREATE TABLE dbo.conversation_messages (
    id                  BIGINT         IDENTITY(1,1) PRIMARY KEY,
    session_id          NVARCHAR(36)   NOT NULL REFERENCES dbo.conversation_sessions(id),
    customer_id         NVARCHAR(36)   NULL,
    channel             NVARCHAR(20)   NULL,
    role                NVARCHAR(20)   NULL,
    content             NVARCHAR(MAX)  NULL,
    customer_message    NVARCHAR(MAX)  NULL,
    agent_response      NVARCHAR(MAX)  NULL,
    conversation_state  NVARCHAR(50)   NULL,
    tool_calls          NVARCHAR(MAX)  NULL,
    token_count         INT            NULL,
    created_at          DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 7: Bookings & Services
-- =============================================================================

IF OBJECT_ID('dbo.services','U') IS NULL
CREATE TABLE dbo.services (
    id               INT            IDENTITY(1,1) PRIMARY KEY,
    name             NVARCHAR(200)  NOT NULL,
    slug             NVARCHAR(250)  NOT NULL UNIQUE,
    description      NVARCHAR(MAX)  NULL,
    price            DECIMAL(10,2)  NULL,
    duration_minutes INT            NOT NULL DEFAULT 60,
    image_url        NVARCHAR(500)  NULL,
    is_active        BIT            NOT NULL DEFAULT 1,
    max_daily_slots  INT            NOT NULL DEFAULT 4,
    created_at       DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.bookings','U') IS NULL
CREATE TABLE dbo.bookings (
    id               NVARCHAR(36)  NOT NULL PRIMARY KEY,
    customer_id      NVARCHAR(36)  NOT NULL REFERENCES dbo.users(id),
    service_id       INT           NOT NULL REFERENCES dbo.services(id),
    booking_date     DATE          NOT NULL,
    booking_time     NVARCHAR(20)  NOT NULL,
    start_time       TIME          NULL,
    end_time         TIME          NULL,
    duration_minutes INT           NULL,
    status           NVARCHAR(20)  NOT NULL DEFAULT 'pending',
    notes            NVARCHAR(500) NULL,
    customer_notes   NVARCHAR(500) NULL,
    admin_notes      NVARCHAR(500) NULL,
    created_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 8: CMS
-- =============================================================================

IF OBJECT_ID('dbo.cms_pages','U') IS NULL
CREATE TABLE dbo.cms_pages (
    id               NVARCHAR(36)  NOT NULL PRIMARY KEY,
    title            NVARCHAR(255) NOT NULL,
    slug             NVARCHAR(300) NOT NULL UNIQUE,
    content          NVARCHAR(MAX) NULL,
    meta_title       NVARCHAR(255) NULL,
    meta_description NVARCHAR(500) NULL,
    status           NVARCHAR(20)  NOT NULL DEFAULT 'draft',
    created_by       NVARCHAR(36)  NULL REFERENCES dbo.users(id),
    created_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at       DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.banners','U') IS NULL
CREATE TABLE dbo.banners (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    title      NVARCHAR(200) NOT NULL,
    subtitle   NVARCHAR(300) NULL,
    image_url  NVARCHAR(500) NOT NULL,
    link_url   NVARCHAR(500) NULL,
    sort_order INT           NOT NULL DEFAULT 0,
    is_active  BIT           NOT NULL DEFAULT 1,
    start_date DATE          NULL,
    end_date   DATE          NULL,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.faqs','U') IS NULL
CREATE TABLE dbo.faqs (
    id         INT            IDENTITY(1,1) PRIMARY KEY,
    question   NVARCHAR(500)  NOT NULL,
    answer     NVARCHAR(MAX)  NOT NULL,
    category   NVARCHAR(100)  NULL,
    sort_order INT            NOT NULL DEFAULT 0,
    is_active  BIT            NOT NULL DEFAULT 1,
    created_at DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 9: Business Rules & Discounts
-- =============================================================================

IF OBJECT_ID('dbo.business_rules','U') IS NULL
CREATE TABLE dbo.business_rules (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    name        NVARCHAR(200)  NOT NULL,
    description NVARCHAR(500)  NULL,
    conditions  NVARCHAR(MAX)  NOT NULL,
    actions     NVARCHAR(MAX)  NOT NULL,
    priority    INT            NOT NULL DEFAULT 100,
    category    NVARCHAR(50)   NULL,
    is_active   BIT            NOT NULL DEFAULT 1,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.discount_codes','U') IS NULL
CREATE TABLE dbo.discount_codes (
    id               INT            IDENTITY(1,1) PRIMARY KEY,
    code             NVARCHAR(50)   NOT NULL UNIQUE,
    description      NVARCHAR(300)  NULL,
    discount_type    NVARCHAR(20)   NOT NULL DEFAULT 'percentage',
    discount_value   DECIMAL(12,2)  NOT NULL,
    min_order_amount DECIMAL(12,2)  NULL DEFAULT 0,
    max_uses         INT            NULL,
    use_count        INT            NOT NULL DEFAULT 0,
    scope            NVARCHAR(50)   NULL,
    is_active        BIT            NOT NULL DEFAULT 1,
    starts_at        DATETIME2      NULL,
    ends_at          DATETIME2      NULL,
    created_at       DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 10: Shipping
-- =============================================================================

IF OBJECT_ID('dbo.shipping_zones','U') IS NULL
CREATE TABLE dbo.shipping_zones (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    name        NVARCHAR(100)  NOT NULL,
    countries   NVARCHAR(500)  NOT NULL DEFAULT 'IN',
    is_active   BIT            NOT NULL DEFAULT 1,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.shipping_rates','U') IS NULL
CREATE TABLE dbo.shipping_rates (
    id               INT            IDENTITY(1,1) PRIMARY KEY,
    zone_id          INT            NOT NULL REFERENCES dbo.shipping_zones(id),
    name             NVARCHAR(100)  NOT NULL,
    min_weight       DECIMAL(8,2)   NULL DEFAULT 0,
    max_weight       DECIMAL(8,2)   NULL,
    min_order_amount DECIMAL(12,2)  NULL DEFAULT 0,
    rate             DECIMAL(12,2)  NOT NULL DEFAULT 0,
    estimated_days   INT            NULL,
    is_active        BIT            NOT NULL DEFAULT 1,
    created_at       DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 11: Notifications
-- =============================================================================

IF OBJECT_ID('dbo.notifications','U') IS NULL
CREATE TABLE dbo.notifications (
    id          NVARCHAR(36)  NOT NULL PRIMARY KEY,
    user_id     NVARCHAR(36)  NOT NULL REFERENCES dbo.users(id),
    type        NVARCHAR(50)  NOT NULL,
    title       NVARCHAR(200) NOT NULL,
    message     NVARCHAR(MAX) NULL,
    channel     NVARCHAR(20)  NOT NULL DEFAULT 'in_app',
    is_read     BIT           NOT NULL DEFAULT 0,
    metadata    NVARCHAR(MAX) NULL,
    created_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 12: Themes & Media
-- =============================================================================

IF OBJECT_ID('dbo.themes','U') IS NULL
CREATE TABLE dbo.themes (
    id                 NVARCHAR(36)  NOT NULL PRIMARY KEY,
    name               NVARCHAR(100) NOT NULL,
    extracted_colors   NVARCHAR(MAX) NULL,
    design_tokens_json NVARCHAR(MAX) NULL,
    css_variables      NVARCHAR(MAX) NULL,
    is_active          BIT           NOT NULL DEFAULT 0,
    created_by         NVARCHAR(36)  NULL REFERENCES dbo.users(id),
    created_at         DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at         DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.media_library','U') IS NULL
CREATE TABLE dbo.media_library (
    id          NVARCHAR(36)  NOT NULL PRIMARY KEY,
    filename    NVARCHAR(255) NOT NULL,
    url         NVARCHAR(500) NOT NULL,
    mime_type   NVARCHAR(50)  NULL,
    file_size   BIGINT        NULL,
    alt_text    NVARCHAR(200) NULL,
    folder      NVARCHAR(200) NULL DEFAULT '/',
    uploaded_by NVARCHAR(36)  NULL REFERENCES dbo.users(id),
    created_at  DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

-- =============================================================================
-- PHASE 13: Settings, Audit, Analytics
-- =============================================================================

IF OBJECT_ID('dbo.store_settings','U') IS NULL
CREATE TABLE dbo.store_settings (
    setting_key   NVARCHAR(100) NOT NULL PRIMARY KEY,
    setting_value NVARCHAR(MAX) NULL,
    category      NVARCHAR(50)  NULL,
    description   NVARCHAR(300) NULL,
    created_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    updated_at    DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.feature_flags','U') IS NULL
CREATE TABLE dbo.feature_flags (
    id          INT            IDENTITY(1,1) PRIMARY KEY,
    flag_key    NVARCHAR(100)  NOT NULL UNIQUE,
    description NVARCHAR(300)  NULL,
    is_enabled  BIT            NOT NULL DEFAULT 0,
    updated_by  NVARCHAR(36)   NULL,
    created_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    updated_at  DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.audit_logs','U') IS NULL
CREATE TABLE dbo.audit_logs (
    id            BIGINT        IDENTITY(1,1) PRIMARY KEY,
    timestamp     DATETIME2     NOT NULL DEFAULT GETUTCDATE(),
    actor_id      NVARCHAR(36)  NULL,
    actor_type    NVARCHAR(30)  NULL,
    action        NVARCHAR(100) NOT NULL,
    resource_type NVARCHAR(50)  NULL,
    resource_id   NVARCHAR(36)  NULL,
    details       NVARCHAR(MAX) NULL,
    ip_address    NVARCHAR(45)  NULL,
    user_agent    NVARCHAR(500) NULL,
    request_id    NVARCHAR(36)  NULL,
    performed_at  DATETIME2     NULL
);
GO

IF OBJECT_ID('dbo.analytics_events','U') IS NULL
CREATE TABLE dbo.analytics_events (
    id         BIGINT        IDENTITY(1,1) PRIMARY KEY,
    event_type NVARCHAR(50)  NOT NULL,
    user_id    NVARCHAR(36)  NULL,
    session_id NVARCHAR(36)  NULL,
    page_url   NVARCHAR(500) NULL,
    referrer   NVARCHAR(500) NULL,
    properties NVARCHAR(MAX) NULL,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO

IF OBJECT_ID('dbo.idempotency_keys','U') IS NULL
CREATE TABLE dbo.idempotency_keys (
    idempotency_key NVARCHAR(100)  NOT NULL PRIMARY KEY,
    resource_type   NVARCHAR(50)   NOT NULL,
    resource_id     NVARCHAR(36)   NOT NULL,
    status_code     INT            NULL,
    response_body   NVARCHAR(MAX)  NULL,
    created_at      DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    expires_at      DATETIME2      NOT NULL
);
GO

-- =============================================================================
-- SEED DATA — System Roles, Permissions & Feature Flags
-- =============================================================================

IF NOT EXISTS (SELECT 1 FROM dbo.roles WHERE name = 'super_admin')
    INSERT INTO dbo.roles (name, description, is_system) VALUES ('super_admin', 'Full system access', 1);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.roles WHERE name = 'admin')
    INSERT INTO dbo.roles (name, description, is_system) VALUES ('admin', 'Store administration', 1);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.roles WHERE name = 'store_manager')
    INSERT INTO dbo.roles (name, description, is_system) VALUES ('store_manager', 'Product and order management', 1);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.roles WHERE name = 'customer')
    INSERT INTO dbo.roles (name, description, is_system) VALUES ('customer', 'Registered customer', 1);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.feature_flags WHERE flag_key = 'social_agent_enabled')
    INSERT INTO dbo.feature_flags (flag_key, description, is_enabled) VALUES ('social_agent_enabled', 'Enable AI social agent chat widget', 1);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.feature_flags WHERE flag_key = 'bookings_enabled')
    INSERT INTO dbo.feature_flags (flag_key, description, is_enabled) VALUES ('bookings_enabled', 'Enable booking / appointment system', 1);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.feature_flags WHERE flag_key = 'reviews_enabled')
    INSERT INTO dbo.feature_flags (flag_key, description, is_enabled) VALUES ('reviews_enabled', 'Enable product reviews', 0);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.feature_flags WHERE flag_key = 'wishlists_enabled')
    INSERT INTO dbo.feature_flags (flag_key, description, is_enabled) VALUES ('wishlists_enabled', 'Enable customer wishlists', 1);
GO
IF NOT EXISTS (SELECT 1 FROM dbo.feature_flags WHERE flag_key = 'multi_currency_enabled')
    INSERT INTO dbo.feature_flags (flag_key, description, is_enabled) VALUES ('multi_currency_enabled', 'Enable multi-currency support', 0);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.permissions WHERE code = 'products.read')
BEGIN
    INSERT INTO dbo.permissions (code, name) VALUES
        ('products.read',     'View products'),
        ('products.write',    'Create / edit products'),
        ('products.delete',   'Delete products'),
        ('orders.read',       'View orders'),
        ('orders.write',      'Update orders'),
        ('orders.refund',     'Process refunds'),
        ('customers.read',    'View customers'),
        ('customers.write',   'Edit customers'),
        ('bookings.read',     'View bookings'),
        ('bookings.write',    'Manage bookings'),
        ('cms.read',          'View CMS pages'),
        ('cms.write',         'Edit CMS pages'),
        ('analytics.read',    'View analytics'),
        ('settings.read',     'View settings'),
        ('settings.write',    'Edit settings'),
        ('staff.read',        'View staff'),
        ('staff.write',       'Manage staff'),
        ('roles.read',        'View roles'),
        ('roles.write',       'Manage roles'),
        ('audit.read',        'View audit logs'),
        ('themes.read',       'View themes'),
        ('themes.write',      'Manage themes'),
        ('rules.read',        'View business rules'),
        ('rules.write',       'Manage business rules'),
        ('ai.execute',        'Execute AI operations'),
        ('payments.read',     'View payments'),
        ('payments.write',    'Manage payments');
END
GO

IF NOT EXISTS (SELECT 1 FROM dbo.role_permissions WHERE role_id = (SELECT id FROM dbo.roles WHERE name = 'super_admin'))
BEGIN
    INSERT INTO dbo.role_permissions (role_id, permission_id)
    SELECT r.id, p.id
    FROM dbo.roles r CROSS JOIN dbo.permissions p
    WHERE r.name = 'super_admin';
END
GO

PRINT 'MakeinWood schema v1 applied successfully — 40 tables created.';
GO
