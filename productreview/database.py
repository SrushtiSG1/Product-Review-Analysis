import sqlite3
import os

def init_db():
    """Initialize the SQLite database"""
    conn = sqlite3.connect('products.db')
    cursor = conn.cursor()
    
    # Drop existing table to recreate with new schema
    cursor.execute('DROP TABLE IF EXISTS products')
    
    # Create products table with reviews column
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            description TEXT,
            price TEXT,
            reviews TEXT,
            latest_reviews TEXT,
            site_source TEXT,
            image_url TEXT,
            product_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect('products.db')
    conn.row_factory = sqlite3.Row
    return conn
