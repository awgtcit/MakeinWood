"""
Quick migration script to create hero_images tables
Run this: python run_migration.py
"""
import pyodbc

try:
    # Connect to database (using your instance config settings)
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 17 for SQL Server};'
        'SERVER=172.50.35.75,1433;'
        'DATABASE=makeinwood;'
        'UID=sa;'
        'PWD=Admin@123;'
    )
    cursor = conn.cursor()
    
    # Create hero_images table
    print("Creating hero_images table...")
    cursor.execute("""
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
            )
        END
    """)
    conn.commit()
    print("✅ hero_images table created!")
    
    # Create page_sections table
    print("Creating page_sections table...")
    cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'page_sections')
        BEGIN
            CREATE TABLE page_sections (
                id VARCHAR(36) PRIMARY KEY DEFAULT NEWID(),
                page_name VARCHAR(100) NOT NULL,
                section_key VARCHAR(100) NOT NULL,
                content_type VARCHAR(50) NOT NULL,
                content_value TEXT,
                is_active BIT DEFAULT 1,
                sort_order INT DEFAULT 0,
                created_at DATETIME DEFAULT GETUTCDATE(),
                updated_at DATETIME DEFAULT GETUTCDATE(),
                UNIQUE(page_name, section_key)
            )
        END
    """)
    conn.commit()
    print("✅ page_sections table created!")
    
    # Create category_images table
    print("Creating category_images table...")
    cursor.execute("""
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
            )
        END
    """)
    conn.commit()
    print("✅ category_images table created!")
    
    # Insert default hero image
    print("Inserting default hero image...")
    cursor.execute("""
        DELETE FROM hero_images WHERE image_url = '/static/images/hero-furniture.jpg'
    """)
    cursor.execute("""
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
        )
    """)
    conn.commit()
    print("✅ Default hero image inserted!")
    
    # Verify tables
    cursor.execute("""
        SELECT name FROM sys.tables 
        WHERE name IN ('hero_images', 'page_sections', 'category_images')
        ORDER BY name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    print(f"\n✅ SUCCESS! Created tables: {', '.join(tables)}")
    
    # Check hero images count
    cursor.execute("SELECT COUNT(*) FROM hero_images")
    count = cursor.fetchone()[0]
    print(f"✅ Hero images in database: {count}")
    
    conn.close()
    print("\n🎉 Migration completed successfully!")
    print("You can now restart your Flask server and visit /admin/page-editor")
    
except pyodbc.Error as e:
    print(f"❌ Database error: {e}")
    print("\nTroubleshooting:")
    print("1. Make sure SQL Server is running")
    print("2. Check database name is 'MakeinWoodDB'")
    print("3. Verify your connection settings in config.py")
except Exception as e:
    print(f"❌ Error: {e}")
