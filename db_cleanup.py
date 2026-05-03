import os
import sys
import json
from common.database import ConnectionPool
from common.transaction import TransactionManager

def cleanup_db():
    print("Initiating DB cleanup...")
    with open('instance/config.json') as f:
        config = json.load(f)
    conn_str = f"DRIVER={{{config['DB_DRIVER']}}};SERVER={config['DB_SERVER']},{config['DB_PORT']};DATABASE={config['DB_NAME']};UID={config['DB_USER']};PWD={config['DB_PASSWORD']}"
    ConnectionPool.initialize(conn_str)
    
    with TransactionManager() as txn:
        cursor = txn.cursor()
        
        # 1. Delete test products ('dgds', 'hghhg', 'as')
        print("Cleaning up dummy products...")
        cursor.execute("""
            DELETE FROM product_categories
            WHERE product_id IN (
                SELECT id FROM products WHERE name IN ('dgds', 'hghhg', 'as') AND base_price = 1
            )
        """)
        cursor.execute("""
            DELETE FROM product_images
            WHERE product_id IN (
                SELECT id FROM products WHERE name IN ('dgds', 'hghhg', 'as') AND base_price = 1
            )
        """)
        cursor.execute("""
            DELETE FROM inventory
            WHERE variant_id IN (
                SELECT id FROM product_variants WHERE product_id IN (
                    SELECT id FROM products WHERE name IN ('dgds', 'hghhg', 'as') AND base_price = 1
                )
            )
        """)
        cursor.execute("""
            DELETE FROM product_variants
            WHERE product_id IN (
                SELECT id FROM products WHERE name IN ('dgds', 'hghhg', 'as') AND base_price = 1
            )
        """)
        cursor.execute("""
            DELETE FROM products 
            WHERE name IN ('dgds', 'hghhg', 'as') AND base_price = 1
        """)
        deleted_products = cursor.rowcount
        print(f"Deleted {deleted_products} dummy products.")
        
        # 2. Fix the hero image placeholder text
        print("Fixing hero image placeholders...")
        cursor.execute("""
            UPDATE hero_images 
            SET title = 'Where Wood Meets <span style="color:#b8d4a8;">Artistry</span>',
                subtitle = 'Discover premium handcrafted wood products - furniture, decor, and bespoke CNC creations made with passion and precision.',
                button_text = 'Shop Collection',
                button_link = '/shop'
            WHERE title = 'dsfhsdgfjhg' OR title = 'dsfsdfd' OR title = 'sddsfdf'
        """)
        fixed_hero = cursor.rowcount
        print(f"Fixed {fixed_hero} hero images.")
        
        txn.commit()
    print("Cleanup complete!")

if __name__ == "__main__":
    cleanup_db()
