-- V4: replace the FILTERED index on products.variant_group with a plain one.
-- A filtered index (WHERE ...) forces SET QUOTED_IDENTIFIER ON for ALL INSERT/
-- UPDATE/DELETE on the whole table (SQL Server Msg 1934). Any tool/connection
-- with QI OFF (e.g. sqlcmd's default) then fails to write products. The lookup
-- benefit is marginal, so use a plain nonclustered index with no such constraint.

IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_products_variant_group' AND object_id = OBJECT_ID('dbo.products'))
    DROP INDEX IX_products_variant_group ON dbo.products;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_products_variant_group_plain' AND object_id = OBJECT_ID('dbo.products'))
    CREATE NONCLUSTERED INDEX IX_products_variant_group_plain ON dbo.products (variant_group);
GO
