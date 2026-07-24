-- V3: per-variant images + product variant groups (linked "same kind" products)
-- Additive only: nullable columns + a filtered index. Safe to re-run (guarded).

-- Per-variant image (shown as a swatch, switches the main gallery image).
IF COL_LENGTH('dbo.product_variants', 'image_url') IS NULL
    ALTER TABLE dbo.product_variants ADD image_url NVARCHAR(500) NULL;
GO

-- Shared group label: products with the same variant_group cross-link on the storefront.
IF COL_LENGTH('dbo.products', 'variant_group') IS NULL
    ALTER TABLE dbo.products ADD variant_group NVARCHAR(200) NULL;
GO

-- Speeds up "other products in this group" lookups.
IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = 'IX_products_variant_group' AND object_id = OBJECT_ID('dbo.products')
)
    CREATE NONCLUSTERED INDEX IX_products_variant_group
        ON dbo.products (variant_group)
        WHERE variant_group IS NOT NULL;
GO
