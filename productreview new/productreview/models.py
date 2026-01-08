from database import get_db_connection

class Product:
    def __init__(self, product_name, description, price, reviews, latest_reviews, site_source, 
                 image_url=None, product_url=None, sentiment_score=0.0, sentiment_label='Neutral', 
                 aspect_sentiments='{}'):
        self.product_name = product_name
        self.description = description
        self.price = price
        self.reviews = reviews
        self.latest_reviews = latest_reviews
        self.site_source = site_source
        self.image_url = image_url
        self.product_url = product_url
        self.sentiment_score = sentiment_score
        self.sentiment_label = sentiment_label
        self.aspect_sentiments = aspect_sentiments
    
    def save(self):
        """Save product to database"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO products (product_name, description, price, reviews, latest_reviews, site_source, 
                                    image_url, product_url, sentiment_score, sentiment_label, aspect_sentiments)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                self.product_name, 
                self.description, 
                self.price, 
                self.reviews, 
                self.latest_reviews,
                self.site_source, 
                self.image_url,
                self.product_url,
                self.sentiment_score,
                self.sentiment_label,
                self.aspect_sentiments
            ))
            
            conn.commit()
            print(f"✅ Saved product to database: {self.product_name}")
        except Exception as e:
            print(f"❌ Error saving product to database: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    @staticmethod
    def get_all():
        """Get all products from database"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
        products = cursor.fetchall()
        
        conn.close()
        return products
    
    @staticmethod
    def search_by_name(product_name):
        """Search products by name"""
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM products 
            WHERE product_name LIKE ? 
            ORDER BY created_at DESC
        ''', (f'%{product_name}%',))
        
        products = cursor.fetchall()
        conn.close()
        return products
