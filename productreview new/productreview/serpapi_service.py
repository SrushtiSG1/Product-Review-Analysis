import requests
import json
from models import Product
from sentiment_analyzer import SentimentAnalyzer, analyze_product_sentiment

class SerpApiService:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://serpapi.com/search"
        self.sentiment_analyzer = SentimentAnalyzer()
    
    def search_products(self, query, site=None):
        """
        Search for products using SerpAPI with reviews extraction
        """
        # Store original query for strict matching
        original_query = query
        
        # Clean and normalize the query
        query = self._normalize_query(query)
        
        params = {
            'engine': 'google_shopping',
            'q': query,
            'api_key': self.api_key,
            'hl': 'en',
            'gl': 'in',
            'currency': 'INR'
        }
        
        # Add site filter if specified
        if site:
            params['q'] = f'{query} site:{site}'
        
        print(f"🔍 Searching with params: { {k: v for k, v in params.items() if k != 'api_key'} }")
        
        try:
            response = requests.get(self.base_url, params=params, timeout=30)
            
            # Check for rate limiting
            if response.status_code == 429:
                print("⚠️ SerpAPI rate limit reached. Free tier allows limited searches per month.")
                print("💡 Options: 1) Wait and retry later, 2) Upgrade SerpAPI plan, 3) Use different API key")
                return []
            
            response.raise_for_status()
            
            data = response.json()
            print(f"📊 Raw API response keys: {data.keys()}")
            
            # Check for errors in response
            if 'error' in data:
                error_msg = data.get('error', 'Unknown API error')
                print(f"❌ SerpAPI Error: {error_msg}")
                return []
            
            products = self._parse_products(data)
            
            # Apply strict matching filter
            products = self._strict_match_filter(products, original_query)
            
            return products
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching data from SerpAPI: {e}")
            return []
        except json.JSONDecodeError as e:
            print(f"❌ Error parsing JSON response: {e}")
            return []
    
    def _parse_products(self, data):
        """
        Parse SerpAPI response and extract product information with reviews
        """
        products = []
        
        print(f"🔑 Available keys in response: {list(data.keys())}")
        
        # Check for error first
        if 'error' in data:
            error_msg = data.get('error', 'Unknown error')
            print(f"❌ API returned error: {error_msg}")
            return products
        
        # Try different result keys that SerpAPI might use
        result_keys = ['shopping_results', 'products', 'results', 'items']
        
        for key in result_keys:
            if key in data and data[key]:
                print(f"✅ Found results in key: {key}, count: {len(data[key])}")
                for item in data[key]:
                    product = self._create_product_from_item(item)
                    if product and self._is_valid_product(product):
                        products.append(product)
                break
        
        # If no results found in standard keys, try to find any array in response
        if not products:
            for key, value in data.items():
                if isinstance(value, list) and value:
                    print(f"🔍 Trying key: {key} with {len(value)} items")
                    for item in value:
                        if isinstance(item, dict) and any(k in item for k in ['title', 'name', 'price']):
                            product = self._create_product_from_item(item)
                            if product and self._is_valid_product(product):
                                products.append(product)
                    if products:
                        break
        
        print(f"📦 Parsed {len(products)} valid products")
        return products
    
    def _create_product_from_item(self, item):
        """Create Product object from item data with reviews extraction"""
        try:
            # Extract product name from various possible keys
            product_name = (
                item.get('title') or 
                item.get('name') or 
                item.get('product') or 
                item.get('offer', {}).get('title') or
                'Unknown Product'
            )
            
            # Extract description from various possible keys
            description = (
                item.get('description') or 
                item.get('snippet') or 
                item.get('summary') or 
                item.get('offer', {}).get('snippet') or
                item.get('extensions') or  # Sometimes has product details
                ''
            )
            
            # If no description found, use product name as description
            if not description or description == '':
                description = f"High-quality {product_name}"
            
            # Extract price from various possible keys
            price_raw = (
                item.get('price') or 
                item.get('price_with_shipping') or 
                item.get('current_price') or 
                item.get('extracted_price') or
                item.get('offer', {}).get('price') or
                item.get('prices') or
                'Price not available'
            )
            
            # Format price
            price = self._format_price(price_raw)
            
            # Extract and format reviews summary
            reviews_summary = self._format_reviews_summary(item)
            
            # Extract latest reviews
            latest_reviews = self._extract_latest_reviews(item)
            
            # Extract source from various possible keys
            site_source = (
                item.get('source') or 
                item.get('seller') or 
                item.get('store') or 
                item.get('merchant', {}).get('name') or
                self._extract_domain_from_link(item.get('link', '')) or
                'Unknown'
            )
            
            # Extract image URL from various possible keys
            image_url = self._extract_image_url(item)
            
            # Extract product URL - Use product_link from SerpAPI (it redirects to actual product)
            product_url = (
                item.get('product_link') or  # Direct product link (Google Shopping redirects to actual product)
                item.get('link') or          # General link
                item.get('url') or           # URL field
                item.get('product', {}).get('link') or  # Nested product link
                ''
            )
            
            # Debug: Print URL extraction
            print(f"🔗 URL extracted for {str(product_name)[:30]}: {product_url[:80] if product_url else 'NO URL'}")
            
            # Perform sentiment analysis on reviews
            sentiment_data = analyze_product_sentiment(reviews_summary, latest_reviews)
            
            return Product(
                product_name=str(product_name)[:500],
                description=str(description)[:1000],
                price=str(price)[:100],
                reviews=reviews_summary[:500],
                latest_reviews=latest_reviews[:2000],
                site_source=str(site_source)[:100],
                image_url=image_url,
                product_url=product_url[:500] if product_url else '',
                sentiment_score=sentiment_data['sentiment_score'],
                sentiment_label=sentiment_data['sentiment_label'],
                aspect_sentiments=json.dumps(sentiment_data['aspect_sentiments'])
            )
            
        except Exception as e:
            print(f"❌ Error creating product from item: {e}")
            return None
    
    def _extract_latest_reviews(self, item):
        """
        Extract latest reviews from product item
        Returns formatted string with latest 10 reviews
        """
        try:
            reviews_list = []
            
            # Try to get reviews from different possible keys
            reviews_data = (
                item.get('reviews') or
                item.get('user_reviews') or
                item.get('latest_reviews') or
                item.get('review_data') or
                []
            )
            
            # If reviews_data is a list, process it
            if isinstance(reviews_data, list):
                # Take up to 10 latest reviews
                for i, review in enumerate(reviews_data[:10]):
                    if isinstance(review, dict):
                        review_text = review.get('snippet') or review.get('text') or review.get('review')
                        rating = review.get('rating') or review.get('stars')
                        author = review.get('author') or review.get('user') or 'Anonymous'
                        
                        if review_text:
                            review_str = f"⭐ {rating}/5" if rating else "⭐ Review"
                            review_str += f" by {author}: {review_text[:150]}"
                            if len(review_text) > 150:
                                review_str += "..."
                            reviews_list.append(review_str)
                    elif isinstance(review, str):
                        reviews_list.append(f"⭐ {review[:200]}")
            
            # If no structured reviews found, try to extract from other fields
            if not reviews_list:
                # Check if there are any review-like fields
                for key, value in item.items():
                    if 'review' in key.lower() and isinstance(value, str) and len(value) > 10:
                        reviews_list.append(f"⭐ {value[:200]}")
            
            # Format the reviews
            if reviews_list:
                return "Latest Reviews:\n" + "\n".join([f"{i+1}. {review}" for i, review in enumerate(reviews_list)])
            else:
                return "No detailed reviews available"
                
        except Exception as e:
            print(f"❌ Error extracting reviews: {e}")
            return "Error extracting reviews"
    
    def _format_reviews_summary(self, item):
        """Format reviews summary information"""
        reviews_info = []
        
        # Rating
        rating = item.get('rating')
        if rating:
            reviews_info.append(f"Rating: {rating}/5")
        
        # Number of reviews
        reviews_count = item.get('reviews') or item.get('review_count') or item.get('total_reviews') or item.get('reviews_count')
        
        if reviews_count:
            # Handle both numeric and string formats
            if isinstance(reviews_count, (int, float)):
                reviews_info.append(f"Total Reviews: {int(reviews_count)}")
            elif isinstance(reviews_count, str):
                # Try to extract number from string like "1.2K reviews"
                import re
                match = re.search(r'([0-9,.]+[KMk]?)', str(reviews_count))
                if match:
                    reviews_info.append(f"Total Reviews: {match.group(1)}")
        
        return ' | '.join(reviews_info) if reviews_info else 'No reviews summary available'
    
    def _extract_image_url(self, item):
        """
        Extract image URL from product item
        """
        # Try different image keys that SerpAPI might use
        image_keys = [
            'thumbnail',
            'image',
            'product_image',
            'image_url',
            'thumbnail_image',
            'images',
            'media',
            'offer',
        ]
        
        for key in image_keys:
            if key in item:
                image_data = item[key]
                
                # Handle different image data structures
                if isinstance(image_data, str):
                    # Direct URL string
                    if image_data.startswith('http'):
                        return image_data
                
                elif isinstance(image_data, dict):
                    # Image data in dictionary format
                    url_keys = ['url', 'src', 'link', 'source']
                    for url_key in url_keys:
                        if url_key in image_data and image_data[url_key]:
                            url = image_data[url_key]
                            if isinstance(url, str) and url.startswith('http'):
                                return url
                
                elif isinstance(image_data, list) and image_data:
                    # Multiple images - take the first one
                    first_image = image_data[0]
                    if isinstance(first_image, str) and first_image.startswith('http'):
                        return first_image
                    elif isinstance(first_image, dict):
                        url_keys = ['url', 'src', 'link', 'source']
                        for url_key in url_keys:
                            if url_key in first_image and first_image[url_key]:
                                url = first_image[url_key]
                                if isinstance(url, str) and url.startswith('http'):
                                    return url
        
        # If no image found, try to extract from other nested structures
        if 'product' in item and isinstance(item['product'], dict):
            return self._extract_image_url(item['product'])
        
        if 'offer' in item and isinstance(item['offer'], dict):
            return self._extract_image_url(item['offer'])
        
        return None
    
    def _format_price(self, price_raw):
        """Format price from various input types"""
        if not price_raw or price_raw == 'Price not available':
            return 'Price not available'
        
        try:
            if isinstance(price_raw, (int, float)):
                return f"₹{price_raw:.2f}"
            elif isinstance(price_raw, str):
                # Clean the price string
                price_clean = price_raw.replace('$', '').replace('₹', '').replace(',', '').strip()
                if price_clean.replace('.', '').isdigit():
                    return f"₹{float(price_clean):.2f}"
                else:
                    return price_raw
            else:
                return str(price_raw)
        except:
            return str(price_raw)
    
    def search_multiple_sites(self, query, sites=None):
        """
        Search for products across multiple sites
        """
        if sites is None:
            sites = ['amazon.com', 'walmart.com', 'ebay.com', 'bestbuy.com', 'flipkart.com']
        
        all_products = []
        
        # First, try a general search without site filtering
        print("🌐 Trying general search without site filter...")
        general_products = self.search_products(query)
        
        if not general_products:
            print("⚠️ API quota exhausted. Free tier: 100 searches/month")
            print("💡 Solutions: 1) Wait for monthly reset, 2) Get new API key from serpapi.com, 3) Upgrade plan")
            return all_products
        
        all_products.extend(general_products)
        
        # Save general products to database
        for product in general_products:
            try:
                product.save()
            except Exception as e:
                print(f"❌ Error saving product to database: {e}")
        
        # Then try individual sites
        for site in sites:
            print(f"🛒 Searching {site} for: {query}")
            try:
                site_products = self.search_products(query, site)
                print(f"✅ Found {len(site_products)} products from {site}")
                
                # Save products to database
                for product in site_products:
                    try:
                        product.save()
                    except Exception as e:
                        print(f"❌ Error saving product to database: {e}")
                
                all_products.extend(site_products)
                
            except Exception as e:
                print(f"❌ Error searching {site}: {e}")
                continue
        
        # Remove duplicates based on product name and source
        unique_products = []
        seen = set()
        for product in all_products:
            identifier = f"{product.product_name}_{product.site_source}"
            if identifier not in seen:
                seen.add(identifier)
                unique_products.append(product)
        
        # Sort by relevance and price
        unique_products = self._rank_products(unique_products)
        
        print(f"🎯 Total unique products found: {len(unique_products)}")
        return unique_products
    
    def _rank_products(self, products):
        """Rank products by exact match, rating, and price"""
        import re
        
        if not products:
            return products
        
        def calculate_rank_score(product):
            score = 0
            
            # Extract rating
            rating = 0
            if product.reviews and 'Rating:' in product.reviews:
                rating_match = re.search(r'Rating: ([0-9.]+)', product.reviews)
                if rating_match:
                    rating = float(rating_match.group(1))
            
            # Extract price
            price = 999999  # Default high price
            if product.price and product.price != 'Price not available':
                price_match = re.search(r'\d+\.?\d*', product.price.replace(',', ''))
                if price_match:
                    price = float(price_match.group())
            
            # Ranking formula
            score += rating * 20  # Rating weight (max 100)
            score += max(0, 100 - (price / 100))  # Price weight (lower is better)
            
            return score
        
        # Sort by score descending
        ranked = sorted(products, key=calculate_rank_score, reverse=True)
        return ranked
    
    def test_api_connection(self):
        """Test SerpAPI connection with detailed debugging"""
        test_params = {
            'engine': 'google_shopping',
            'q': 'iphone',
            'api_key': self.api_key,
            'hl': 'en',
            'gl': 'in'
        }
        
        try:
            response = requests.get(self.base_url, params=test_params, timeout=30)
            data = response.json()
            
            print("=" * 60)
            print("🔧 API Connection Test Results:")
            print("=" * 60)
            print(f"📡 Status Code: {response.status_code}")
            print(f"🔑 Response Keys: {list(data.keys())}")
            
            if 'error' in data:
                error_msg = data.get('error', 'Unknown error')
                print(f"❌ API Error: {error_msg}")
                return False
                
            if 'shopping_results' in data and data['shopping_results']:
                count = len(data['shopping_results'])
                print(f"✅ Success! Found {count} products")
                
                # Show first product details
                first_product = data['shopping_results'][0]
                print(f"📱 Sample product: {first_product.get('title', 'No title')}")
                print(f"💰 Price: {first_product.get('price', 'No price')}")
                
                # Test reviews extraction
                reviews_summary = self._format_reviews_summary(first_product)
                latest_reviews = self._extract_latest_reviews(first_product)
                print(f"⭐ Reviews Summary: {reviews_summary}")
                print(f"📝 Latest Reviews Preview: {latest_reviews[:100]}...")
                
                # Test image extraction
                image_url = self._extract_image_url(first_product)
                if image_url:
                    print(f"🖼️ Image found: {image_url[:80]}...")
                else:
                    print("❌ No image found")
                    print("🔍 Available keys in product:", list(first_product.keys()))
                
                return True
            else:
                print("❌ No shopping_results found in response")
                print("🔍 Full response structure:")
                for key, value in data.items():
                    print(f"   {key}: {type(value)}")
                return False
                
        except Exception as e:
            print(f"❌ API Test Failed: {e}")
            return False
    
    def _normalize_query(self, query):
        """Normalize and optimize search query"""
        import re
        
        # Strip whitespace
        query = query.strip()
        
        # Convert to lowercase for processing
        query_lower = query.lower()
        
        # Remove common stopwords that don't add value to product search
        stopwords = ['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for']
        words = query_lower.split()
        filtered_words = [w for w in words if w not in stopwords or len(words) <= 2]
        
        # If stopword removal resulted in empty query, use original
        if not filtered_words:
            return query
        
        # Reconstruct query maintaining original case for brand names
        result = ' '.join(filtered_words)
        
        # Remove excessive whitespace
        result = re.sub(r'\s+', ' ', result).strip()
        
        return result if result else query
    
    def _extract_domain_from_link(self, link):
        """Extract clean domain name from product link"""
        if not link:
            return None
        
        try:
            from urllib.parse import urlparse
            parsed = urlparse(link)
            domain = parsed.netloc or parsed.path
            
            # Remove www. prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            
            # Extract main domain (remove subdomains for common sites)
            parts = domain.split('.')
            if len(parts) >= 2:
                # For common patterns like shop.example.com, return example.com
                domain = '.'.join(parts[-2:])
            
            # Capitalize first letter
            if domain:
                return domain.split('.')[0].capitalize()
            
            return None
        except:
            return None
    
    def _is_valid_product(self, product):
        """Validate product - filter out accessories and invalid items"""
        # Accessory keywords to block
        accessory_keywords = [
            'case', 'cover', 'charger', 'cable', 'protector', 'accessory',
            'adapter', 'holder', 'stand', 'skin', 'sticker', 'pouch',
            'earphone', 'headphone', 'headset', 'screen guard', 'tempered glass',
            'memory card', 'usb', 'power bank', 'car charger', 'wall charger'
        ]
        
        product_name_lower = product.product_name.lower()
        
        # Block accessories
        for keyword in accessory_keywords:
            if keyword in product_name_lower:
                print(f"⛔ Blocked accessory: {product.product_name[:50]}")
                return False
        
        # Price sanity check - block abnormally low prices for electronics
        if product.price and product.price != 'Price not available':
            try:
                # Extract numeric price
                import re
                price_match = re.search(r'\d+\.?\d*', product.price.replace(',', ''))
                if price_match:
                    price_value = float(price_match.group())
                    # If price is too low (likely an accessory), block it
                    if price_value < 1000:  # Less than ₹1000 is likely an accessory
                        print(f"⛔ Blocked low-price item (₹{price_value}): {product.product_name[:50]}")
                        return False
            except:
                pass
        
        return True
    
    def _strict_match_filter(self, products, original_query):
        """Apply strict matching filter to products based on original query"""
        if not products or not original_query:
            return products
        
        # Tokenize query into important keywords
        query_lower = original_query.lower()
        query_tokens = set(query_lower.split())
        
        # Remove common stopwords
        stopwords = {'the', 'a', 'an', 'and', 'or', 'for', 'with'}
        query_tokens = query_tokens - stopwords
        
        filtered_products = []
        
        for product in products:
            product_name_lower = product.product_name.lower()
            
            # Check if ALL query tokens exist in product name
            tokens_found = sum(1 for token in query_tokens if token in product_name_lower)
            match_ratio = tokens_found / len(query_tokens) if query_tokens else 0
            
            # Require at least 80% token match for strict filtering
            if match_ratio >= 0.8:
                filtered_products.append(product)
            else:
                print(f"⛔ Filtered out (low match): {product.product_name[:60]}")
        
        print(f"🎯 Strict filter: {len(products)} -> {len(filtered_products)} products")
        return filtered_products
