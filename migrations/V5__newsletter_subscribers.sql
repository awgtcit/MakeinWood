-- V5: newsletter_subscribers — stores storefront newsletter signups.
-- Additive only; safe on already-populated databases.

IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'newsletter_subscribers')
CREATE TABLE dbo.newsletter_subscribers (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    email      NVARCHAR(255) NOT NULL UNIQUE,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO
