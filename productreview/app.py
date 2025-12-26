from flask import Flask, render_template, request, jsonify
from database import init_db
from serpapi_service import SerpApiService
from models import Product

app = Flask(__name__)

# Initialize database
init_db()

# Replace with your actual SerpAPI key
SERPAPI_KEY = "285d932d053e2723408a0dd67595d61e6a1651e3fe9b13fe4807fae20a3ddaeb"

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
            'product_url': product.product_url
        })
    
    return jsonify({
        'success': True,
        'products': products_data,
        'count': len(products_data)
    })

@app.route('/search', methods=['POST'])
def search_products():
    """Search for products"""
    query = request.form.get('query', '').strip()
    sites_input = request.form.get('sites', '').strip()
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    # Clean up sites list
    sites = []
    if sites_input:
        sites = [site.strip() for site in sites_input.split(',') if site.strip()]
    
    print(f"🔍 Search request - Query: '{query}', Sites: {sites}")
    
    # Initialize SerpAPI service
    serpapi_service = SerpApiService(SERPAPI_KEY)
    
    try:
        # Search products
        if sites:
            products = serpapi_service.search_multiple_sites(query, sites)
        else:
            products = serpapi_service.search_multiple_sites(query)
        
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
                'product_url': product.product_url
            })
        
        print(f"✅ Search completed - Found {len(products_data)} products")
        
        return jsonify({
            'success': True,
            'products': products_data,
            'count': len(products_data)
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
                'created_at': product['created_at']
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
                'created_at': product['created_at']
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

if __name__ == '__main__':
    app.run(debug=True)
