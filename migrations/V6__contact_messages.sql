-- V6: contact_messages — stores storefront contact form submissions so no
-- enquiry is lost even if the notification email bounces. Additive only.

IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'contact_messages')
CREATE TABLE dbo.contact_messages (
    id         NVARCHAR(36)  NOT NULL PRIMARY KEY,
    name       NVARCHAR(120) NOT NULL,
    email      NVARCHAR(255) NOT NULL,
    phone      NVARCHAR(40)  NULL,
    subject    NVARCHAR(40)  NULL,
    message    NVARCHAR(MAX) NOT NULL,
    created_at DATETIME2     NOT NULL DEFAULT GETUTCDATE()
);
GO
