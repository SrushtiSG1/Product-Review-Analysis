"""
Product Recommendation System
Uses TF-IDF and Cosine Similarity for content-based filtering
"""

import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from database import get_db_connection

class ProductRecommender:
    def __init__(self):
        """Initialize the recommender system"""
        self.vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self.products_data = []
        self.tfidf_matrix = None
        self.product_ids = []
        
    def load_products_from_db(self):
        """Load all products from database"""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM products')
        products = cursor.fetchall()
        conn.close()
        
        self.products_data = []
        self.product_ids = []
        
        for product in products:
            self.products_data.append({
                'id': product['id'],
                'product_name': product['product_name'],
                'description': product['description'],
                'price': product['price'],
                'reviews': product['reviews'],
                'latest_reviews': product['latest_reviews'],
                'site_source': product['site_source'],
                'image_url': product['image_url'],
                'product_url': product.get('product_url', ''),
                'sentiment_score': product.get('sentiment_score', 0.0),
                'sentiment_label': product.get('sentiment_label', 'Neutral')
            })
            self.product_ids.append(product['id'])
        
        return len(self.products_data)
    
    def build_content_matrix(self):
        """Build TF-IDF matrix from product descriptions and names"""
        if not self.products_data:
            self.load_products_from_db()
        
        if len(self.products_data) == 0:
            return False
        
        # Combine product name, description, and reviews for better matching
        combined_text = []
        for product in self.products_data:
            text = f"{product['product_name']} {product['description']} {product['site_source']}"
            if product['reviews'] and product['reviews'] != 'No reviews summary available':
                text += f" {product['reviews']}"
            combined_text.append(text)
        
        # Build TF-IDF matrix
        self.tfidf_matrix = self.vectorizer.fit_transform(combined_text)
        return True
    
    def get_similar_products(self, product_id, top_n=5):
        """
        Get similar products based on content similarity
        
        Args:
            product_id: ID of the product to find similar items for
            top_n: Number of recommendations to return
            
        Returns:
            list: List of similar products with similarity scores
        """
        # Ensure we have the latest data
        if self.tfidf_matrix is None or len(self.product_ids) == 0:
            self.build_content_matrix()
        
        # Find product index
        if product_id not in self.product_ids:
            return []
        
        product_idx = self.product_ids.index(product_id)
        
        # Calculate cosine similarity
        cosine_similarities = cosine_similarity(
            self.tfidf_matrix[product_idx:product_idx+1], 
            self.tfidf_matrix
        ).flatten()
        
        # Get indices of most similar products (excluding the product itself)
        similar_indices = cosine_similarities.argsort()[::-1]
        similar_indices = [idx for idx in similar_indices if idx != product_idx][:top_n]
        
        # Prepare recommendations
        recommendations = []
        for idx in similar_indices:
            product = self.products_data[idx]
            recommendations.append({
                'product': product,
                'similarity_score': float(cosine_similarities[idx]),
                'recommendation_reason': self._generate_recommendation_reason(
                    self.products_data[product_idx],
                    product,
                    cosine_similarities[idx]
                )
            })
        
        return recommendations
    
    def get_recommendations_by_query(self, query, top_n=10):
        """
        Get product recommendations based on search query
        
        Args:
            query: Search query string
            top_n: Number of recommendations
            
        Returns:
            list: Recommended products
        """
        if self.tfidf_matrix is None:
            self.build_content_matrix()
        
        # Transform query to TF-IDF vector
        query_vector = self.vectorizer.transform([query])
        
        # Calculate similarity scores
        similarity_scores = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        
        # Get top N products
        top_indices = similarity_scores.argsort()[::-1][:top_n]
        
        recommendations = []
        for idx in top_indices:
            if similarity_scores[idx] > 0.01:  # Minimum similarity threshold
                product = self.products_data[idx]
                recommendations.append({
                    'product': product,
                    'relevance_score': float(similarity_scores[idx]),
                    'match_type': 'content_based'
                })
        
        return recommendations
    
    def get_collaborative_recommendations(self, user_interaction_history, top_n=5):
        """
        Simple collaborative filtering based on user interaction history
        
        Args:
            user_interaction_history: List of product IDs user has viewed/interacted with
            top_n: Number of recommendations
            
        Returns:
            list: Recommended products
        """
        if not user_interaction_history:
            return self.get_trending_products(top_n)
        
        # Build recommendation based on similar products
        all_recommendations = {}
        
        for product_id in user_interaction_history:
            similar_products = self.get_similar_products(product_id, top_n=10)
            
            for rec in similar_products:
                rec_id = rec['product']['id']
                if rec_id not in user_interaction_history:
                    if rec_id in all_recommendations:
                        all_recommendations[rec_id]['score'] += rec['similarity_score']
                        all_recommendations[rec_id]['count'] += 1
                    else:
                        all_recommendations[rec_id] = {
                            'product': rec['product'],
                            'score': rec['similarity_score'],
                            'count': 1
                        }
        
        # Sort by score and return top N
        sorted_recs = sorted(
            all_recommendations.values(),
            key=lambda x: x['score'] / x['count'],
            reverse=True
        )[:top_n]
        
        return [
            {
                'product': rec['product'],
                'recommendation_score': rec['score'] / rec['count'],
                'match_type': 'collaborative'
            }
            for rec in sorted_recs
        ]
    
    def get_trending_products(self, top_n=5):
        """
        Get trending products based on sentiment and reviews
        
        Args:
            top_n: Number of products to return
            
        Returns:
            list: Trending products
        """
        if not self.products_data:
            self.load_products_from_db()
        
        # Score products based on sentiment and review count
        scored_products = []
        for product in self.products_data:
            score = 0
            
            # Sentiment score (higher is better)
            sentiment_score = product.get('sentiment_score', 0.0)
            score += sentiment_score * 50  # Weight: 50
            
            # Review count (from reviews string)
            import re
            reviews_text = product.get('reviews', '')
            review_match = re.search(r'Total Reviews:\s*([0-9,]+)', reviews_text)
            if review_match:
                review_count = int(review_match.group(1).replace(',', ''))
                score += min(review_count / 100, 50)  # Weight: up to 50
            
            # Rating
            rating_match = re.search(r'Rating:\s*([0-9.]+)', reviews_text)
            if rating_match:
                rating = float(rating_match.group(1))
                score += rating * 10  # Weight: 50 (max 5 stars * 10)
            
            scored_products.append({
                'product': product,
                'trending_score': score
            })
        
        # Sort by score and return top N
        sorted_products = sorted(scored_products, key=lambda x: x['trending_score'], reverse=True)[:top_n]
        
        return [
            {
                'product': p['product'],
                'trending_score': p['trending_score'],
                'match_type': 'trending'
            }
            for p in sorted_products
        ]
    
    def get_hybrid_recommendations(self, query=None, user_history=None, product_id=None, top_n=5):
        """
        Hybrid recommendation combining content-based and collaborative filtering
        
        Args:
            query: Search query (optional)
            user_history: List of product IDs user interacted with (optional)
            product_id: Current product ID for similar product recommendations (optional)
            top_n: Number of recommendations
            
        Returns:
            list: Hybrid recommendations
        """
        all_recommendations = {}
        
        # Content-based recommendations from query
        if query:
            content_recs = self.get_recommendations_by_query(query, top_n=top_n)
            for rec in content_recs:
                rec_id = rec['product']['id']
                all_recommendations[rec_id] = {
                    'product': rec['product'],
                    'score': rec['relevance_score'] * 0.4,  # 40% weight
                    'sources': ['content']
                }
        
        # Collaborative recommendations from user history
        if user_history:
            collab_recs = self.get_collaborative_recommendations(user_history, top_n=top_n)
            for rec in collab_recs:
                rec_id = rec['product']['id']
                if rec_id in all_recommendations:
                    all_recommendations[rec_id]['score'] += rec['recommendation_score'] * 0.3  # 30% weight
                    all_recommendations[rec_id]['sources'].append('collaborative')
                else:
                    all_recommendations[rec_id] = {
                        'product': rec['product'],
                        'score': rec['recommendation_score'] * 0.3,
                        'sources': ['collaborative']
                    }
        
        # Similar product recommendations
        if product_id:
            similar_recs = self.get_similar_products(product_id, top_n=top_n)
            for rec in similar_recs:
                rec_id = rec['product']['id']
                if rec_id in all_recommendations:
                    all_recommendations[rec_id]['score'] += rec['similarity_score'] * 0.3  # 30% weight
                    all_recommendations[rec_id]['sources'].append('similar')
                else:
                    all_recommendations[rec_id] = {
                        'product': rec['product'],
                        'score': rec['similarity_score'] * 0.3,
                        'sources': ['similar']
                    }
        
        # If no specific recommendations, return trending
        if not all_recommendations:
            return self.get_trending_products(top_n)
        
        # Sort and return top N
        sorted_recs = sorted(all_recommendations.values(), key=lambda x: x['score'], reverse=True)[:top_n]
        
        return [
            {
                'product': rec['product'],
                'hybrid_score': rec['score'],
                'recommendation_sources': rec['sources']
            }
            for rec in sorted_recs
        ]
    
    def _generate_recommendation_reason(self, source_product, recommended_product, similarity_score):
        """Generate human-readable recommendation reason"""
        reasons = []
        
        # Check if same category/brand
        source_name_lower = source_product['product_name'].lower()
        rec_name_lower = recommended_product['product_name'].lower()
        
        # Find common words (potential categories/brands)
        source_words = set(source_name_lower.split())
        rec_words = set(rec_name_lower.split())
        common_words = source_words & rec_words
        
        if len(common_words) >= 2:
            reasons.append("Similar product category")
        
        # Check sentiment similarity
        source_sentiment = source_product.get('sentiment_label', 'Neutral')
        rec_sentiment = recommended_product.get('sentiment_label', 'Neutral')
        if source_sentiment == rec_sentiment and source_sentiment == 'Positive':
            reasons.append("Highly rated by customers")
        
        # Check price similarity
        if similarity_score > 0.7:
            reasons.append("Very similar features")
        elif similarity_score > 0.5:
            reasons.append("Similar features")
        
        return " | ".join(reasons) if reasons else "Recommended based on your interests"
    
    def refresh_data(self):
        """Refresh product data and rebuild matrices"""
        self.load_products_from_db()
        self.build_content_matrix()


# Global recommender instance
_recommender_instance = None

def get_recommender():
    """Get or create global recommender instance"""
    global _recommender_instance
    if _recommender_instance is None:
        _recommender_instance = ProductRecommender()
        _recommender_instance.load_products_from_db()
        _recommender_instance.build_content_matrix()
    return _recommender_instance


if __name__ == "__main__":
    # Test the recommender
    recommender = ProductRecommender()
    count = recommender.load_products_from_db()
    print(f"Loaded {count} products from database")
    
    if count > 0:
        recommender.build_content_matrix()
        print("TF-IDF matrix built successfully")
        
        # Test query-based recommendations
        recs = recommender.get_recommendations_by_query("iphone", top_n=3)
        print(f"\nQuery-based recommendations: {len(recs)} products")
        
        # Test trending products
        trending = recommender.get_trending_products(top_n=3)
        print(f"Trending products: {len(trending)} products")
