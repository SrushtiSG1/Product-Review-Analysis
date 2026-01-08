"""
Smart Search Engine with Query Understanding
Includes synonym expansion, spell correction, and query enhancement
"""

import re
from nltk.corpus import wordnet, stopwords
from nltk.stem import WordNetLemmatizer
import nltk

# Download required NLTK data (already downloaded in setup)
try:
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('wordnet')

try:
    nltk.data.find('corpora/omw-1.4')
except LookupError:
    nltk.download('omw-1.4')

class SmartSearchEngine:
    def __init__(self):
        """Initialize smart search engine"""
        self.lemmatizer = WordNetLemmatizer()
        try:
            self.stop_words = set(stopwords.words('english'))
        except:
            nltk.download('stopwords')
            self.stop_words = set(stopwords.words('english'))
        
        # Domain-specific synonyms for e-commerce
        self.domain_synonyms = {
            'phone': ['smartphone', 'mobile', 'cellphone', 'handset'],
            'laptop': ['notebook', 'computer', 'pc'],
            'headphone': ['headset', 'earphone', 'earbuds'],
            'tv': ['television', 'smart tv', 'led tv'],
            'watch': ['smartwatch', 'wristwatch', 'timepiece'],
            'camera': ['dslr', 'camcorder', 'digital camera'],
            'tablet': ['ipad', 'tab'],
            'speaker': ['bluetooth speaker', 'wireless speaker'],
        }
        
        # Common misspellings
        self.spell_corrections = {
            'iphone': ['ipone', 'i phone', 'iph0ne'],
            'samsung': ['samsng', 'samung'],
            'laptop': ['labtop', 'loptop'],
            'headphone': ['headfone', 'hedphone'],
        }
        
    def expand_query_with_synonyms(self, query):
        """
        Expand query with synonyms for better search coverage
        
        Args:
            query: Original search query
            
        Returns:
            list: Expanded query terms
        """
        query_lower = query.lower().strip()
        expanded_terms = [query_lower]
        
        # Add domain-specific synonyms
        for key, synonyms in self.domain_synonyms.items():
            if key in query_lower:
                expanded_terms.extend(synonyms)
        
        # Add WordNet synonyms for key terms
        words = query_lower.split()
        for word in words:
            if word not in self.stop_words and len(word) > 3:
                synsets = wordnet.synsets(word)
                for synset in synsets[:2]:  # Limit to top 2 synsets
                    for lemma in synset.lemmas()[:2]:  # Limit to top 2 lemmas
                        synonym = lemma.name().replace('_', ' ')
                        if synonym != word and synonym not in expanded_terms:
                            expanded_terms.append(synonym)
        
        return list(set(expanded_terms))
    
    def correct_spelling(self, query):
        """
        Attempt to correct common misspellings
        
        Args:
            query: Original query that might have misspellings
            
        Returns:
            str: Corrected query
        """
        query_lower = query.lower()
        
        # Check against known misspellings
        for correct, misspellings in self.spell_corrections.items():
            for misspell in misspellings:
                if misspell in query_lower:
                    query_lower = query_lower.replace(misspell, correct)
                    return query_lower
        
        return query
    
    def normalize_query(self, query):
        """
        Normalize query text
        
        Args:
            query: Raw query string
            
        Returns:
            str: Normalized query
        """
        # Convert to lowercase
        query = query.lower().strip()
        
        # Remove special characters but keep spaces and letters/numbers
        query = re.sub(r'[^\w\s]', ' ', query)
        
        # Remove extra whitespace
        query = re.sub(r'\s+', ' ', query).strip()
        
        # Lemmatize words
        words = query.split()
        lemmatized = [self.lemmatizer.lemmatize(word) for word in words]
        
        return ' '.join(lemmatized)
    
    def extract_brand(self, query):
        """
        Extract brand name from query
        
        Args:
            query: Search query
            
        Returns:
            str or None: Detected brand name
        """
        common_brands = [
            'apple', 'samsung', 'sony', 'lg', 'dell', 'hp', 'lenovo',
            'asus', 'acer', 'microsoft', 'google', 'oneplus', 'xiaomi',
            'realme', 'oppo', 'vivo', 'nokia', 'motorola', 'huawei',
            'bose', 'jbl', 'boat', 'amazon', 'flipkart'
        ]
        
        query_lower = query.lower()
        for brand in common_brands:
            if brand in query_lower:
                return brand.capitalize()
        
        return None
    
    def extract_price_range(self, query):
        """
        Extract price range from query if mentioned
        
        Args:
            query: Search query
            
        Returns:
            dict or None: Price range {min, max}
        """
        # Look for patterns like "under 10000", "below 5000", "between 1000 and 2000"
        query_lower = query.lower()
        
        # Under/below pattern
        under_match = re.search(r'(?:under|below|less than)\s+(\d+)', query_lower)
        if under_match:
            return {'min': 0, 'max': int(under_match.group(1))}
        
        # Between pattern
        between_match = re.search(r'between\s+(\d+)\s+and\s+(\d+)', query_lower)
        if between_match:
            return {'min': int(between_match.group(1)), 'max': int(between_match.group(2))}
        
        # Above/over pattern
        above_match = re.search(r'(?:above|over|more than)\s+(\d+)', query_lower)
        if above_match:
            return {'min': int(above_match.group(1)), 'max': float('inf')}
        
        return None
    
    def classify_query_intent(self, query):
        """
        Classify the intent of the search query
        
        Args:
            query: Search query
            
        Returns:
            str: Query intent category
        """
        query_lower = query.lower()
        
        # Informational intent
        info_keywords = ['what', 'how', 'why', 'when', 'difference', 'compare']
        if any(keyword in query_lower for keyword in info_keywords):
            return 'informational'
        
        # Navigational intent
        nav_keywords = ['website', 'site', 'official', 'store']
        if any(keyword in query_lower for keyword in nav_keywords):
            return 'navigational'
        
        # Transactional intent (most common for e-commerce)
        trans_keywords = ['buy', 'purchase', 'shop', 'price', 'deal', 'offer', 'discount']
        if any(keyword in query_lower for keyword in trans_keywords):
            return 'transactional'
        
        # Default to product search
        return 'product_search'
    
    def enhance_query(self, query):
        """
        Enhance query with all smart search features
        
        Args:
            query: Original query
            
        Returns:
            dict: Enhanced query information
        """
        # Correct spelling
        corrected_query = self.correct_spelling(query)
        
        # Normalize
        normalized_query = self.normalize_query(corrected_query)
        
        # Expand with synonyms
        expanded_terms = self.expand_query_with_synonyms(normalized_query)
        
        # Extract metadata
        brand = self.extract_brand(query)
        price_range = self.extract_price_range(query)
        intent = self.classify_query_intent(query)
        
        # Remove stop words for core query
        words = normalized_query.split()
        core_terms = [w for w in words if w not in self.stop_words or len(words) <= 2]
        core_query = ' '.join(core_terms)
        
        return {
            'original_query': query,
            'corrected_query': corrected_query,
            'normalized_query': normalized_query,
            'core_query': core_query,
            'expanded_terms': expanded_terms,
            'brand': brand,
            'price_range': price_range,
            'intent': intent,
            'search_strategy': self._determine_search_strategy(intent, brand, price_range)
        }
    
    def _determine_search_strategy(self, intent, brand, price_range):
        """Determine the best search strategy based on query analysis"""
        if intent == 'transactional' and price_range:
            return 'price_focused'
        elif brand:
            return 'brand_focused'
        elif intent == 'informational':
            return 'review_focused'
        else:
            return 'general_search'
    
    def generate_search_suggestions(self, query):
        """
        Generate search suggestions/autocomplete
        
        Args:
            query: Partial query
            
        Returns:
            list: Suggested queries
        """
        suggestions = []
        query_lower = query.lower()
        
        # Add popular completions
        popular_products = [
            'iphone 15', 'samsung galaxy s24', 'macbook pro', 'airpods pro',
            'dell laptop', 'hp laptop', 'sony headphones', 'lg tv',
            'oneplus phone', 'xiaomi phone', 'tablet', 'smartwatch'
        ]
        
        for product in popular_products:
            if product.startswith(query_lower):
                suggestions.append(product)
        
        return suggestions[:5]  # Limit to top 5


# Global instance
_search_engine_instance = None

def get_search_engine():
    """Get or create global search engine instance"""
    global _search_engine_instance
    if _search_engine_instance is None:
        _search_engine_instance = SmartSearchEngine()
    return _search_engine_instance


if __name__ == "__main__":
    # Test the smart search engine
    engine = SmartSearchEngine()
    
    test_queries = [
        "iphone 15",
        "laptop under 50000",
        "best hedphones for music",  # Misspelled
        "samsung phone"
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        enhanced = engine.enhance_query(query)
        print(f"Corrected: {enhanced['corrected_query']}")
        print(f"Normalized: {enhanced['normalized_query']}")
        print(f"Core Query: {enhanced['core_query']}")
        print(f"Expanded Terms: {enhanced['expanded_terms'][:3]}")
        print(f"Brand: {enhanced['brand']}")
        print(f"Price Range: {enhanced['price_range']}")
        print(f"Intent: {enhanced['intent']}")
        print(f"Strategy: {enhanced['search_strategy']}")
