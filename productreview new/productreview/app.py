from flask import Flask, render_template, request, jsonify, session
from database import init_db
from serpapi_service import SerpApiService
from models import Product
from recommender import get_recommender
from search_engine import get_search_engine
from ranker import get_ranker
import secrets

app = Flask(__name__)

# Set secret key for sessions
app.secret_key = secrets.token_hex(16)

# Initialize database
init_db()

# Replace with your actual SerpAPI key
SERPAPI_KEY = "d251196703b0ebdce4834aecb1eb6a8bf957a05f75d9998c371a269a366e2874"

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/test-api')
def test_api():
    """Test SerpAPI connection"""
    serpapi_service = SerpApiService(SERPAPI_KEY)
    success = serpapi_service.test_api_connection()
    
    return jsonify({
        'success': success,
        'message': 'API test completed - check console for details'
    })

@app.route('/debug-search')
def debug_search():
    """Debug search with a known working query"""
    serpapi_service = SerpApiService(SERPAPI_KEY)
    
    # Test with a simple query that should work
    test_products = serpapi_service.search_products("iphone")
    
    products_data = []
    for product in test_products:
        products_data.append({
            'product_name': product.product_name,
            'description': product.description,
            'price': product.price,
            'reviews': product.reviews,
            'latest_reviews': product.latest_reviews,
            'site_source': product.site_source,
            'image_url': product.image_url,
            'product_url': product.product_url,
            'sentiment_score': product.sentiment_score,
            'sentiment_label': product.sentiment_label,
            'aspect_sentiments': product.aspect_sentiments
        })
    
    return jsonify({
        'success': True,
        'products': products_data,
        'count': len(products_data)
    })

@app.route('/search', methods=['POST'])
def search_products():
    """Search for products with smart query enhancement"""
    query = request.form.get('query', '').strip()
    sites_input = request.form.get('sites', '').strip()
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    # Smart search enhancement
    search_engine = get_search_engine()
    enhanced_query = search_engine.enhance_query(query)
    
    print(f"🦾 Smart Search Enhancement:")
    print(f"   Original: '{query}'")
    print(f"   Enhanced: '{enhanced_query['core_query']}'")
    print(f"   Brand: {enhanced_query['brand']}")
    print(f"   Intent: {enhanced_query['intent']}")
    
    # Clean up sites list
    sites = []
    if sites_input:
        sites = [site.strip() for site in sites_input.split(',') if site.strip()]
    
    # Use enhanced query for search
    search_query = enhanced_query['core_query']
    print(f"🔍 Search request - Query: '{search_query}', Sites: {sites}")
    
    # Initialize SerpAPI service
    serpapi_service = SerpApiService(SERPAPI_KEY)
    
    try:
        # Search products
        if sites:
            products = serpapi_service.search_multiple_sites(search_query, sites)
        else:
            products = serpapi_service.search_multiple_sites(search_query)
        
        # Convert products to dictionary for JSON response
        products_data = []
        for product in products:
            products_data.append({
                'product_name': product.product_name,
                'description': product.description,
                'price': product.price,
                'reviews': product.reviews,
                'latest_reviews': product.latest_reviews,
                'site_source': product.site_source,
                'image_url': product.image_url,
                'product_url': product.product_url,
                'sentiment_score': product.sentiment_score,
                'sentiment_label': product.sentiment_label,
                'aspect_sentiments': product.aspect_sentiments
            })
        
        # Apply personalized ranking
        ranker = get_ranker()
        user_id = session.get('user_id', 'anonymous')
        ranked_products = ranker.rank_products(products_data, user_id=user_id)
        
        # Add ranking scores to products
        final_products = []
        for ranked in ranked_products:
            prod = ranked['product']
            prod['ranking_score'] = ranked['personalized_score']
            prod['ranking_reason'] = ranker.get_ranking_explanation(prod, ranked['personalized_score'])
            final_products.append(prod)
        
        print(f"✅ Search completed - Found {len(final_products)} products (ranked with ML)")
        
        return jsonify({
            'success': True,
            'products': final_products,
            'count': len(final_products),
            'search_metadata': {
                'original_query': query,
                'enhanced_query': enhanced_query['core_query'],
                'brand': enhanced_query['brand'],
                'intent': enhanced_query['intent'],
                'strategy': enhanced_query['search_strategy'],
                'ranking_applied': True,
                'ml_features': ['sentiment_analysis', 'smart_search', 'personalized_ranking', 'recommendations']
            }
        })
        
    except Exception as e:
        print(f"❌ Search error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/products')
def get_products():
    """Get all products from database"""
    try:
        products = Product.get_all()
        products_data = []
        
        for product in products:
            products_data.append({
                'id': product['id'],
                'product_name': product['product_name'],
                'description': product['description'],
                'price': product['price'],
                'reviews': product['reviews'],
                'latest_reviews': product['latest_reviews'],
                'site_source': product['site_source'],
                'image_url': product['image_url'],
                'product_url': product.get('product_url', ''),
                'created_at': product['created_at'],
                'sentiment_score': product.get('sentiment_score', 0.0),
                'sentiment_label': product.get('sentiment_label', 'Neutral'),
                'aspect_sentiments': product.get('aspect_sentiments', '{}')
            })
        
        return jsonify({
            'success': True,
            'products': products_data,
            'count': len(products_data)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/search-db', methods=['POST'])
def search_database():
    """Search products in database"""
    query = request.form.get('query', '')
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    try:
        products = Product.search_by_name(query)
        products_data = []
        
        for product in products:
            products_data.append({
                'id': product['id'],
                'product_name': product['product_name'],
                'description': product['description'],
                'price': product['price'],
                'reviews': product['reviews'],
                'latest_reviews': product['latest_reviews'],
                'site_source': product['site_source'],
                'image_url': product['image_url'],
                'product_url': product.get('product_url', ''),
                'created_at': product['created_at'],
                'sentiment_score': product.get('sentiment_score', 0.0),
                'sentiment_label': product.get('sentiment_label', 'Neutral'),
                'aspect_sentiments': product.get('aspect_sentiments', '{}')
            })
        
        return jsonify({
            'success': True,
            'products': products_data,
            'count': len(products_data)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/db-status')
def db_status():
    """Check database status"""
    try:
        products = Product.get_all()
        return jsonify({
            'success': True,
            'total_products': len(products),
            'products': [dict(product) for product in products]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/recommendations', methods=['POST'])
def get_recommendations():
    """Get product recommendations"""
    try:
        data = request.get_json() or {}
        query = data.get('query', '')
        product_id = data.get('product_id')
        user_history = data.get('user_history', [])
        top_n = data.get('top_n', 5)
        
        recommender = get_recommender()
        
        # Refresh recommender data to include latest products
        recommender.refresh_data()
        
        # Get hybrid recommendations
        recommendations = recommender.get_hybrid_recommendations(
            query=query if query else None,
            user_history=user_history if user_history else None,
            product_id=product_id,
            top_n=top_n
        )
        
        # Format recommendations for response
        recommendations_data = []
        for rec in recommendations:
            product = rec['product']
            recommendations_data.append({
                'product_name': product['product_name'],
                'description': product['description'],
                'price': product['price'],
                'reviews': product['reviews'],
                'site_source': product['site_source'],
                'image_url': product['image_url'],
                'product_url': product['product_url'],
                'sentiment_score': product.get('sentiment_score', 0.0),
                'sentiment_label': product.get('sentiment_label', 'Neutral'),
                'recommendation_score': rec.get('hybrid_score', rec.get('trending_score', 0.0)),
                'recommendation_sources': rec.get('recommendation_sources', ['trending'])
            })
        
        return jsonify({
            'success': True,
            'recommendations': recommendations_data,
            'count': len(recommendations_data)
        })
        
    except Exception as e:
        print(f"❌ Recommendation error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/similar-products/<int:product_id>')
def get_similar_products(product_id):
    """Get similar products for a given product"""
    try:
        recommender = get_recommender()
        recommender.refresh_data()
        
        similar_products = recommender.get_similar_products(product_id, top_n=5)
        
        similar_data = []
        for sim in similar_products:
            product = sim['product']
            similar_data.append({
                'product_name': product['product_name'],
                'description': product['description'],
                'price': product['price'],
                'reviews': product['reviews'],
                'site_source': product['site_source'],
                'image_url': product['image_url'],
                'product_url': product['product_url'],
                'sentiment_score': product.get('sentiment_score', 0.0),
                'sentiment_label': product.get('sentiment_label', 'Neutral'),
                'similarity_score': sim['similarity_score'],
                'recommendation_reason': sim['recommendation_reason']
            })
        
        return jsonify({
            'success': True,
            'similar_products': similar_data,
            'count': len(similar_data)
        })
        
    except Exception as e:
        print(f"❌ Similar products error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/trending')
def get_trending():
    """Get trending products"""
    try:
        recommender = get_recommender()
        recommender.refresh_data()
        
        trending = recommender.get_trending_products(top_n=10)
        
        trending_data = []
        for trend in trending:
            product = trend['product']
            trending_data.append({
                'product_name': product['product_name'],
                'description': product['description'],
                'price': product['price'],
                'reviews': product['reviews'],
                'site_source': product['site_source'],
                'image_url': product['image_url'],
                'product_url': product['product_url'],
                'sentiment_score': product.get('sentiment_score', 0.0),
                'sentiment_label': product.get('sentiment_label', 'Neutral'),
                'trending_score': trend['trending_score']
            })
        
        return jsonify({
            'success': True,
            'trending_products': trending_data,
            'count': len(trending_data)
        })
        
    except Exception as e:
        print(f"❌ Trending products error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
