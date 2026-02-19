-- =============================================================================
-- Cleanup Script - Drop all MakeinWood tables
-- Use this if you need to start fresh after a failed migration
-- =============================================================================

-- Drop tables in reverse dependency order (opposite of creation order)
-- This prevents FK constraint violations during cleanup

-- Phase 13: Settings, Audit, Analytics
IF OBJECT_ID('dbo.idempotency_keys', 'U') IS NOT NULL DROP TABLE dbo.idempotency_keys;
IF OBJECT_ID('dbo.analytics_events', 'U') IS NOT NULL DROP TABLE dbo.analytics_events;
IF OBJECT_ID('dbo.audit_logs', 'U') IS NOT NULL DROP TABLE dbo.audit_logs;
IF OBJECT_ID('dbo.feature_flags', 'U') IS NOT NULL DROP TABLE dbo.feature_flags;
IF OBJECT_ID('dbo.store_settings', 'U') IS NOT NULL DROP TABLE dbo.store_settings;

-- Phase 12: Themes & Media
IF OBJECT_ID('dbo.media_library', 'U') IS NOT NULL DROP TABLE dbo.media_library;
IF OBJECT_ID('dbo.themes', 'U') IS NOT NULL DROP TABLE dbo.themes;

-- Phase 11: Notifications
IF OBJECT_ID('dbo.notifications', 'U') IS NOT NULL DROP TABLE dbo.notifications;

-- Phase 10: Shipping
IF OBJECT_ID('dbo.shipping_rates', 'U') IS NOT NULL DROP TABLE dbo.shipping_rates;
IF OBJECT_ID('dbo.shipping_zones', 'U') IS NOT NULL DROP TABLE dbo.shipping_zones;

-- Phase 9: Business Rules & Discounts
IF OBJECT_ID('dbo.discount_codes', 'U') IS NOT NULL DROP TABLE dbo.discount_codes;
IF OBJECT_ID('dbo.business_rules', 'U') IS NOT NULL DROP TABLE dbo.business_rules;

-- Phase 8: CMS
IF OBJECT_ID('dbo.faqs', 'U') IS NOT NULL DROP TABLE dbo.faqs;
IF OBJECT_ID('dbo.banners', 'U') IS NOT NULL DROP TABLE dbo.banners;
IF OBJECT_ID('dbo.cms_pages', 'U') IS NOT NULL DROP TABLE dbo.cms_pages;

-- Phase 7: Bookings & Services
IF OBJECT_ID('dbo.bookings', 'U') IS NOT NULL DROP TABLE dbo.bookings;
IF OBJECT_ID('dbo.services', 'U') IS NOT NULL DROP TABLE dbo.services;

-- Phase 6: Conversations
IF OBJECT_ID('dbo.conversation_messages', 'U') IS NOT NULL DROP TABLE dbo.conversation_messages;
IF OBJECT_ID('dbo.conversation_sessions', 'U') IS NOT NULL DROP TABLE dbo.conversation_sessions;

-- Phase 5: Payments
IF OBJECT_ID('dbo.payment_gateway_configs', 'U') IS NOT NULL DROP TABLE dbo.payment_gateway_configs;
IF OBJECT_ID('dbo.webhook_events', 'U') IS NOT NULL DROP TABLE dbo.webhook_events;
IF OBJECT_ID('dbo.refunds', 'U') IS NOT NULL DROP TABLE dbo.refunds;
IF OBJECT_ID('dbo.payment_events', 'U') IS NOT NULL DROP TABLE dbo.payment_events;
IF OBJECT_ID('dbo.payments', 'U') IS NOT NULL DROP TABLE dbo.payments;

-- Phase 4: Orders
IF OBJECT_ID('dbo.order_items', 'U') IS NOT NULL DROP TABLE dbo.order_items;
IF OBJECT_ID('dbo.orders', 'U') IS NOT NULL DROP TABLE dbo.orders;

-- Phase 3: Products & Catalog
IF OBJECT_ID('dbo.wishlists', 'U') IS NOT NULL DROP TABLE dbo.wishlists;
IF OBJECT_ID('dbo.inventory', 'U') IS NOT NULL DROP TABLE dbo.inventory;
IF OBJECT_ID('dbo.product_variants', 'U') IS NOT NULL DROP TABLE dbo.product_variants;
IF OBJECT_ID('dbo.product_images', 'U') IS NOT NULL DROP TABLE dbo.product_images;
IF OBJECT_ID('dbo.product_categories', 'U') IS NOT NULL DROP TABLE dbo.product_categories;
IF OBJECT_ID('dbo.products', 'U') IS NOT NULL DROP TABLE dbo.products;
IF OBJECT_ID('dbo.categories', 'U') IS NOT NULL DROP TABLE dbo.categories;

-- Phase 2: Junction tables
IF OBJECT_ID('dbo.addresses', 'U') IS NOT NULL DROP TABLE dbo.addresses;
IF OBJECT_ID('dbo.refresh_tokens', 'U') IS NOT NULL DROP TABLE dbo.refresh_tokens;
IF OBJECT_ID('dbo.role_permissions', 'U') IS NOT NULL DROP TABLE dbo.role_permissions;
IF OBJECT_ID('dbo.user_roles', 'U') IS NOT NULL DROP TABLE dbo.user_roles;

-- Phase 1: Core tables
IF OBJECT_ID('dbo.permissions', 'U') IS NOT NULL DROP TABLE dbo.permissions;
IF OBJECT_ID('dbo.roles', 'U') IS NOT NULL DROP TABLE dbo.roles;
IF OBJECT_ID('dbo.users', 'U') IS NOT NULL DROP TABLE dbo.users;

PRINT 'All MakeinWood tables dropped successfully!';
