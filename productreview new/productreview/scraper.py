import os
import time
from datetime import datetime
import sqlite3

try:
    from serpapi import GoogleSearch
except ImportError as e:
    raise ImportError(
        "SerpAPI client missing. Install it using:\n"
        "C:\\Users\\admin\\anaconda3\\python.exe -m pip install google-search-results"
    ) from e


class ProductScraper:
    def __init__(self, api_key=None):
        if not SERPAPI_AVAILABLE:
            raise ValueError("SerpApi package not installed. Run: pip install serpapi-python")
        
        self.api_key = api_key or os.getenv('SERPAPI_KEY')
        if not self.api_key:
            raise ValueError("SERPAPI_KEY environment variable is required")
    
    def scrape_amazon(self, product_name):
        """Scrape product data from Amazon using SerpApi"""
        try:
            print(f"Searching Amazon for: {product_name}")
            
            params = {
                "engine": "amazon",
                "q": product_name,
                "api_key": self.api_key
            }
            
            search = GoogleSearch(params)
            results = search.get_dict()
            
            products = []
            organic_results = results.get("organic_results", [])
            
            for item in organic_results[:5]:
                try:
                    product_data = {
                        'name': item.get('title', 'N/A'),
                        'description': self.clean_description(item.get('title', '')),
                        'price': self.extract_price(item.get('price', '0')),
                        'site_name': 'Amazon',
                        'product_url': item.get('link', ''),
                        'reviews_count': item.get('ratings_total', 0),
                        'rating': item.get('rating', 0),
                        'image_url': item.get('thumbnail', ''),
                        'reviews': self.get_amazon_reviews_serpapi(item)
                    }
                    
                    if product_data['name'] != 'N/A' and product_data['price'] > 0:
                        products.append(product_data)
                        
                except Exception as e:
                    print(f"Error parsing Amazon product: {e}")
                    continue
            
            print(f"Found {len(products)} valid Amazon products")
            return products
            
        except Exception as e:
            print(f"Error scraping Amazon via SerpApi: {e}")
            return []
    
    def scrape_google_shopping(self, product_name):
        """Scrape product data from multiple stores using Google Shopping"""
        try:
            print(f"Searching Google Shopping for: {product_name}")
            
            params = {
                "engine": "google_shopping",
                "q": product_name,
                "api_key": self.api_key
            }
            
            search = GoogleSearch(params)
            results = search.get_dict()
            
            products = []
            shopping_results = results.get("shopping_results", [])
            
            for item in shopping_results[:8]:
                try:
                    # Determine site name from source or link
                    source = item.get('source', '').lower()
                    link = item.get('link', '').lower()
                    site_name = 'Other'
                    
                    if 'amazon' in source or 'amazon' in link:
                        site_name = 'Amazon'
                    elif 'flipkart' in source or 'flipkart' in link:
                        site_name = 'Flipkart'
                    elif 'ebay' in source or 'ebay' in link:
                        site_name = 'eBay'
                    elif 'walmart' in source or 'walmart' in link:
                        site_name = 'Walmart'
                    elif 'bestbuy' in source or 'bestbuy' in link:
                        site_name = 'BestBuy'
                    else:
                        site_name = source.title() if source else 'Online Store'
                    
                    product_data = {
                        'name': item.get('title', 'N/A'),
                        'description': self.clean_description(item.get('title', '')),
                        'price': self.extract_price(item.get('price', '0')),
                        'site_name': site_name,
                        'product_url': item.get('link', ''),
                        'reviews_count': item.get('reviews', 0),
                        'rating': item.get('rating', 0),
                        'image_url': item.get('thumbnail', ''),
                        'reviews': []
                    }
                    
                    if product_data['name'] != 'N/A' and product_data['price'] > 0:
                        products.append(product_data)
                        
                except Exception as e:
                    print(f"Error parsing Google Shopping product: {e}")
                    continue
            
            print(f"Found {len(products)} valid products via Google Shopping")
            return products
            
        except Exception as e:
            print(f"Error scraping Google Shopping: {e}")
            return []
    
    def get_amazon_reviews_serpapi(self, product_item):
        """Get reviews from Amazon using SerpApi"""
        try:
            reviews = []
            
            # Check if reviews are available in the initial result
            if 'reviews' in product_item:
                for review in product_item.get('reviews', [])[:3]:
                    review_data = {
                        'reviewer_name': review.get('author', 'Amazon Customer'),
                        'rating': review.get('rating', 0),
                        'comment': review.get('text', 'No review text available.'),
                        'review_date': review.get('date', ''),
                        'helpful_votes': 0
                    }
                    reviews.append(review_data)
            
            return reviews
            
        except Exception as e:
            print(f"Error getting Amazon reviews via SerpApi: {e}")
            return []
    
    def extract_price(self, price_str):
        """Extract price from various string formats"""
        try:
            if not price_str:
                return 0.0
            
            import re
            # Remove currency symbols and commas, keep numbers and decimal point
            price_clean = re.sub(r'[^\d.]', '', str(price_str))
            
            if not price_clean:
                return 0.0
                
            # Handle cases where price might be in wrong format
            if price_clean.count('.') > 1:
                # Remove all dots except the last one
                parts = price_clean.split('.')
                price_clean = parts[0] + '.' + ''.join(parts[1:])
            
            price = float(price_clean)
            
            # If price seems too low for a product, it might be in wrong units
            if 0 < price < 1:
                price = price * 100  # Assume it's in dollars instead of cents
            elif price > 10000:  # Unusually high price
                price = price / 100  # Might be in cents
                
            return round(price, 2)
            
        except (ValueError, TypeError) as e:
            print(f"Price extraction error: {e} for input: {price_str}")
            return 0.0
    
    def clean_description(self, title):
        """Create a description from the product title"""
        if not title or title == 'N/A':
            return "No description available"
        
        # Simple cleaning
        description = f"{title}. Available for purchase online."
        return description[:200]
    
    def scrape_all_sites(self, product_name):
        """Scrape products from all supported sites using SerpApi"""
        if not SERPAPI_AVAILABLE:
            print("SerpApi not available. Please install the required package.")
            return []
            
        all_products = []
        
        print(f"\n=== Starting SerpApi search for: {product_name} ===")
        
        try:
            # Primary method: Google Shopping (covers multiple stores)
            google_products = self.scrape_google_shopping(product_name)
            all_products.extend(google_products)
            
            # Secondary method: Direct Amazon search for more detailed results
            time.sleep(1)  # Rate limiting
            amazon_products = self.scrape_amazon(product_name)
            
            # Add Amazon products that aren't duplicates
            for amazon_product in amazon_products:
                if not any(self.is_similar_product(amazon_product, p) for p in all_products):
                    all_products.append(amazon_product)
            
            # Remove exact duplicates
            unique_products = []
            seen = set()
            
            for product in all_products:
                identifier = (product['name'][:50], product['site_name'])
                if identifier not in seen:
                    seen.add(identifier)
                    unique_products.append(product)
            
            # Sort by price (low to high)
            unique_products.sort(key=lambda x: x['price'])
            
            total_reviews = sum(len(product.get('reviews', [])) for product in unique_products)
            print(f"=== Search completed: {len(unique_products)} products, {total_reviews} reviews ===")
            
            return unique_products
            
        except Exception as e:
            print(f"Error in scrape_all_sites: {e}")
            return []
    
    def is_similar_product(self, product1, product2):
        """Check if two products are similar"""
        name1 = product1['name'].lower()
        name2 = product2['name'].lower()
        
        # Consider products similar if they have the same site and similar names
        if product1['site_name'] != product2['site_name']:
            return False
            
        # Simple similarity check - you can make this more sophisticated
        common_words = set(name1.split()) & set(name2.split())
        return len(common_words) >= 2  # At least 2 common words