import sqlite3
import os

def init_db():
    """Initialize the SQLite database"""
    conn = sqlite3.connect('products.db')
    cursor = conn.cursor()
    
    # Drop existing table to recreate with new schema
    cursor.execute('DROP TABLE IF EXISTS products')
    
    # Create products table with reviews column and ML features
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
            sentiment_score REAL DEFAULT 0.0,
            sentiment_label TEXT DEFAULT 'Neutral',
            aspect_sentiments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create user interactions table for recommendations and ranking
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            product_id INTEGER,
            interaction_type TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    # Create user preferences table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT UNIQUE,
            preferred_categories TEXT,
            price_range_min REAL,
            price_range_max REAL,
            preferred_sites TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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
