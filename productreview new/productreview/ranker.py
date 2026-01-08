"""
Personalized Product Ranking System
Uses user preferences and interaction history for personalized ranking
"""

import json
import re
from database import get_db_connection

class PersonalizedRanker:
    def __init__(self):
        """Initialize the personalized ranker"""
        self.ranking_weights = {
            'sentiment_score': 0.25,
            'price_score': 0.20,
            'rating': 0.25,
            'review_count': 0.15,
            'user_preference': 0.15
        }
    
    def track_user_interaction(self, user_id, product_id, interaction_type):
        """
        Track user interactions for personalization
        
        Args:
            user_id: User identifier
            product_id: Product ID
            interaction_type: Type of interaction (view, click, search)
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO user_interactions (user_id, product_id, interaction_type)
                VALUES (?, ?, ?)
            ''', (user_id, product_id, interaction_type))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ Error tracking interaction: {e}")
            return False
    
    def get_user_interaction_history(self, user_id, limit=20):
        """
        Get user's recent interaction history
        
        Args:
            user_id: User identifier
            limit: Number of recent interactions to fetch
            
        Returns:
            list: List of product IDs user interacted with
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT product_id FROM user_interactions
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (user_id, limit))
            
            interactions = [row['product_id'] for row in cursor.fetchall()]
            conn.close()
            return interactions
        except Exception as e:
            print(f"❌ Error fetching user history: {e}")
            return []
    
    def update_user_preferences(self, user_id, preferred_categories=None, 
                               price_range_min=None, price_range_max=None, 
                               preferred_sites=None):
        """
        Update or create user preferences
        
        Args:
            user_id: User identifier
            preferred_categories: JSON string of preferred categories
            price_range_min: Minimum preferred price
            price_range_max: Maximum preferred price
            preferred_sites: JSON string of preferred sites
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Check if preferences exist
            cursor.execute('SELECT * FROM user_preferences WHERE user_id = ?', (user_id,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing preferences
                cursor.execute('''
                    UPDATE user_preferences
                    SET preferred_categories = COALESCE(?, preferred_categories),
                        price_range_min = COALESCE(?, price_range_min),
                        price_range_max = COALESCE(?, price_range_max),
                        preferred_sites = COALESCE(?, preferred_sites),
                        last_updated = CURRENT_TIMESTAMP
                    WHERE user_id = ?
                ''', (preferred_categories, price_range_min, price_range_max, preferred_sites, user_id))
            else:
                # Insert new preferences
                cursor.execute('''
                    INSERT INTO user_preferences (user_id, preferred_categories, price_range_min, 
                                                 price_range_max, preferred_sites)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, preferred_categories, price_range_min, price_range_max, preferred_sites))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"❌ Error updating preferences: {e}")
            return False
    
    def get_user_preferences(self, user_id):
        """
        Get user preferences
        
        Args:
            user_id: User identifier
            
        Returns:
            dict: User preferences or None
        """
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM user_preferences WHERE user_id = ?', (user_id,))
            prefs = cursor.fetchone()
            conn.close()
            
            if prefs:
                return dict(prefs)
            return None
        except Exception as e:
            print(f"❌ Error fetching preferences: {e}")
            return None
    
    def calculate_product_score(self, product, user_preferences=None):
        """
        Calculate personalized score for a product
        
        Args:
            product: Product dictionary
            user_preferences: User preference dictionary (optional)
            
        Returns:
            float: Personalized score (0-100)
        """
        score = 0.0
        
        # Sentiment score component (0-25)
        sentiment_score = product.get('sentiment_score', 0.0)
        # Convert from [-1, 1] to [0, 25]
        score += ((sentiment_score + 1) / 2) * 25 * self.ranking_weights['sentiment_score'] / 0.25
        
        # Rating component (0-25)
        reviews_text = product.get('reviews', '')
        rating_match = re.search(r'Rating:\s*([0-9.]+)', reviews_text)
        if rating_match:
            rating = float(rating_match.group(1))
            score += (rating / 5) * 25 * self.ranking_weights['rating'] / 0.25
        
        # Review count component (0-15)
        review_count_match = re.search(r'Total Reviews:\s*([0-9,KkMm.]+)', reviews_text)
        if review_count_match:
            count_str = review_count_match.group(1)
            if 'k' in count_str.lower():
                review_count = float(count_str.lower().replace('k', '')) * 1000
            elif 'm' in count_str.lower():
                review_count = float(count_str.lower().replace('m', '')) * 1000000
            else:
                review_count = float(count_str.replace(',', ''))
            
            # Normalize review count (log scale)
            import math
            normalized_count = min(math.log10(review_count + 1) / 5, 1.0)  # Max at 100k reviews
            score += normalized_count * 15 * self.ranking_weights['review_count'] / 0.15
        
        # Price score component (0-20)
        price_text = product.get('price', '')
        price_match = re.search(r'[₹$]([0-9,]+\.?\d*)', price_text)
        if price_match:
            price = float(price_match.group(1).replace(',', ''))
            
            # Price score: Lower is better within reasonable range
            if price < 1000:
                price_score = 10  # Very cheap items might be low quality
            elif price < 10000:
                price_score = 20  # Sweet spot
            elif price < 50000:
                price_score = 15  # Mid-range
            elif price < 100000:
                price_score = 10  # High-end
            else:
                price_score = 5   # Very expensive
            
            # Adjust based on user preferences
            if user_preferences and user_preferences.get('price_range_min') and user_preferences.get('price_range_max'):
                min_price = user_preferences['price_range_min']
                max_price = user_preferences['price_range_max']
                
                if min_price <= price <= max_price:
                    price_score += 10  # Bonus for matching user's price preference
            
            score += price_score * self.ranking_weights['price_score'] / 0.20
        
        # User preference component (0-15)
        if user_preferences:
            pref_bonus = 0
            
            # Preferred sites
            preferred_sites_json = user_preferences.get('preferred_sites')
            if preferred_sites_json:
                try:
                    preferred_sites = json.loads(preferred_sites_json)
                    if product.get('site_source') in preferred_sites:
                        pref_bonus += 10
                except:
                    pass
            
            # Preferred categories (based on product name)
            preferred_categories_json = user_preferences.get('preferred_categories')
            if preferred_categories_json:
                try:
                    preferred_categories = json.loads(preferred_categories_json)
                    product_name_lower = product.get('product_name', '').lower()
                    for category in preferred_categories:
                        if category.lower() in product_name_lower:
                            pref_bonus += 5
                            break
                except:
                    pass
            
            score += pref_bonus * self.ranking_weights['user_preference'] / 0.15
        
        return min(score, 100.0)  # Cap at 100
    
    def rank_products(self, products, user_id=None):
        """
        Rank products with personalization
        
        Args:
            products: List of product dictionaries
            user_id: User identifier (optional)
            
        Returns:
            list: Ranked products with scores
        """
        # Get user preferences if user_id provided
        user_preferences = None
        if user_id:
            user_preferences = self.get_user_preferences(user_id)
        
        # Calculate scores for all products
        scored_products = []
        for product in products:
            score = self.calculate_product_score(product, user_preferences)
            scored_products.append({
                'product': product,
                'personalized_score': score
            })
        
        # Sort by score descending
        ranked = sorted(scored_products, key=lambda x: x['personalized_score'], reverse=True)
        
        return ranked
    
    def get_ranking_explanation(self, product, score):
        """
        Generate explanation for why a product was ranked at a certain position
        
        Args:
            product: Product dictionary
            score: Calculated score
            
        Returns:
            str: Explanation text
        """
        reasons = []
        
        # Sentiment
        sentiment_label = product.get('sentiment_label', 'Neutral')
        if sentiment_label == 'Positive':
            reasons.append("Positive customer reviews")
        
        # Rating
        reviews_text = product.get('reviews', '')
        rating_match = re.search(r'Rating:\s*([0-9.]+)', reviews_text)
        if rating_match:
            rating = float(rating_match.group(1))
            if rating >= 4.0:
                reasons.append(f"High rating ({rating}/5)")
        
        # Popular
        if 'Total Reviews' in reviews_text:
            reasons.append("Popular product")
        
        if not reasons:
            reasons.append("Good match for your search")
        
        return " • ".join(reasons)


# Global instance
_ranker_instance = None

def get_ranker():
    """Get or create global ranker instance"""
    global _ranker_instance
    if _ranker_instance is None:
        _ranker_instance = PersonalizedRanker()
    return _ranker_instance


if __name__ == "__main__":
    # Test the ranker
    ranker = PersonalizedRanker()
    
    # Test product scoring
    test_product = {
        'product_name': 'iPhone 15 Pro',
        'price': '₹129,900',
        'reviews': 'Rating: 4.5/5 | Total Reviews: 2.5K',
        'sentiment_score': 0.7,
        'sentiment_label': 'Positive',
        'site_source': 'Amazon'
    }
    
    score = ranker.calculate_product_score(test_product)
    print(f"Product Score: {score:.2f}/100")
    print(f"Explanation: {ranker.get_ranking_explanation(test_product, score)}")
