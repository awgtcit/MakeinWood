-- ============================================
-- MakeinWood: Page Content Manager Migration
-- Admin editable content for homepage and other pages
-- ============================================

-- Hero Images Table (for slider)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'hero_images')
BEGIN
    CREATE TABLE hero_images (
        id VARCHAR(36) PRIMARY KEY DEFAULT NEWID(),
        image_url VARCHAR(500) NOT NULL,
        title VARCHAR(200),
        subtitle VARCHAR(500),
        button_text VARCHAR(100),
        button_link VARCHAR(500),
        sort_order INT DEFAULT 0,
        is_active BIT DEFAULT 1,
        created_at DATETIME DEFAULT GETUTCDATE(),
        updated_at DATETIME DEFAULT GETUTCDATE()
    );
    
    -- Insert default hero image
    INSERT INTO hero_images (id, image_url, title, subtitle, button_text, button_link, sort_order, is_active)
    VALUES (
        NEWID(),
        '/static/images/hero-furniture.jpg',
        'Where Wood Meets <span style="color:#b8d4a8;">Artistry</span>',
        'Discover premium handcrafted wood products - furniture, decor, and bespoke CNC creations made with passion and precision.',
        'Shop Collection',
        '/shop',
        1,
        1
    );
END;

-- Page Sections Table (for editable content blocks)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'page_sections')
BEGIN
    CREATE TABLE page_sections (
        id VARCHAR(36) PRIMARY KEY DEFAULT NEWID(),
        page_name VARCHAR(100) NOT NULL, -- e.g., 'home', 'shop', 'about'
        section_key VARCHAR(100) NOT NULL, -- e.g., 'hero', 'categories', 'cta'
        content_type VARCHAR(50) NOT NULL, -- 'text', 'html', 'json', 'image'
        content_value TEXT,
        is_active BIT DEFAULT 1,
        sort_order INT DEFAULT 0,
        created_at DATETIME DEFAULT GETUTCDATE(),
        updated_at DATETIME DEFAULT GETUTCDATE(),
        UNIQUE(page_name, section_key)
    );
    
    -- Insert default homepage sections
    INSERT INTO page_sections (id, page_name, section_key, content_type, content_value, sort_order)
    VALUES 
    (NEWID(), 'home', 'hero_tagline', 'text', 'HANDCRAFTED EXCELLENCE', 1),
    (NEWID(), 'home', 'hero_title', 'html', 'Where Wood Meets <span style="color:#b8d4a8;">Artistry</span>', 2),
    (NEWID(), 'home', 'hero_description', 'text', 'Discover premium handcrafted wood products — furniture, decor, and bespoke CNC creations made with passion and precision.', 3),
    (NEWID(), 'home', 'services_cta_title', 'text', 'Bring Your Vision to Life', 10),
    (NEWID(), 'home', 'services_cta_description', 'text', 'From bespoke furniture to precision CNC routing — our expert craftsmen turn your ideas into stunning wood creations.', 11);
END;

-- Category Images Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'category_images')
BEGIN
    CREATE TABLE category_images (
        id VARCHAR(36) PRIMARY KEY DEFAULT NEWID(),
        category_name VARCHAR(100) NOT NULL,
        image_url VARCHAR(500),
        icon_svg TEXT,
        background_gradient VARCHAR(200),
        created_at DATETIME DEFAULT GETUTCDATE(),
        updated_at DATETIME DEFAULT GETUTCDATE()
    );
END;

PRINT 'Page Content Manager migration completed successfully.';
