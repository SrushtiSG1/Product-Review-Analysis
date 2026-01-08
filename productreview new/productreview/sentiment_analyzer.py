"""
Sentiment Analysis Module for Product Reviews
Uses VADER and TextBlob for comprehensive sentiment analysis
"""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob
import re
import json

class SentimentAnalyzer:
    def __init__(self):
        """Initialize sentiment analyzer with VADER"""
        self.vader = SentimentIntensityAnalyzer()
        
        # Aspect keywords for aspect-based sentiment analysis
        self.aspects = {
            'quality': ['quality', 'build', 'material', 'durable', 'sturdy', 'construction', 'made'],
            'price': ['price', 'cost', 'expensive', 'cheap', 'value', 'worth', 'affordable'],
            'performance': ['performance', 'speed', 'fast', 'slow', 'efficient', 'works', 'battery'],
            'design': ['design', 'look', 'appearance', 'beautiful', 'ugly', 'style', 'aesthetic'],
            'delivery': ['delivery', 'shipping', 'arrived', 'packaging', 'package', 'delivered'],
            'customer_service': ['service', 'support', 'customer', 'help', 'response', 'seller']
        }
    
    def analyze_review(self, review_text):
        """
        Analyze a single review and return sentiment scores
        
        Returns:
            dict: {
                'score': float (-1 to 1),
                'label': str ('Positive', 'Negative', 'Neutral'),
                'confidence': float (0 to 1)
            }
        """
        if not review_text or len(review_text.strip()) < 3:
            return {
                'score': 0.0,
                'label': 'Neutral',
                'confidence': 0.0
            }
        
        # VADER analysis (better for social media and short texts)
        vader_scores = self.vader.polarity_scores(review_text)
        vader_compound = vader_scores['compound']
        
        # TextBlob analysis (better for longer texts)
        blob = TextBlob(review_text)
        textblob_polarity = blob.sentiment.polarity
        
        # Combine both scores (weighted average)
        combined_score = (vader_compound * 0.6) + (textblob_polarity * 0.4)
        
        # Determine sentiment label
        if combined_score >= 0.05:
            label = 'Positive'
        elif combined_score <= -0.05:
            label = 'Negative'
        else:
            label = 'Neutral'
        
        # Calculate confidence (higher absolute value = higher confidence)
        confidence = min(abs(combined_score), 1.0)
        
        return {
            'score': round(combined_score, 3),
            'label': label,
            'confidence': round(confidence, 3)
        }
    
    def analyze_reviews_batch(self, reviews_list):
        """
        Analyze multiple reviews and return aggregated sentiment
        
        Args:
            reviews_list: List of review strings
            
        Returns:
            dict: Aggregated sentiment data
        """
        if not reviews_list:
            return {
                'overall_score': 0.0,
                'overall_label': 'Neutral',
                'positive_count': 0,
                'negative_count': 0,
                'neutral_count': 0,
                'total_reviews': 0
            }
        
        sentiments = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        for review in reviews_list:
            if isinstance(review, str) and len(review.strip()) > 3:
                sentiment = self.analyze_review(review)
                sentiments.append(sentiment['score'])
                
                if sentiment['label'] == 'Positive':
                    positive_count += 1
                elif sentiment['label'] == 'Negative':
                    negative_count += 1
                else:
                    neutral_count += 1
        
        # Calculate overall sentiment
        if sentiments:
            overall_score = sum(sentiments) / len(sentiments)
            
            if overall_score >= 0.05:
                overall_label = 'Positive'
            elif overall_score <= -0.05:
                overall_label = 'Negative'
            else:
                overall_label = 'Neutral'
        else:
            overall_score = 0.0
            overall_label = 'Neutral'
        
        return {
            'overall_score': round(overall_score, 3),
            'overall_label': overall_label,
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'total_reviews': len(sentiments),
            'positive_percentage': round((positive_count / len(sentiments) * 100) if sentiments else 0, 1),
            'negative_percentage': round((negative_count / len(sentiments) * 100) if sentiments else 0, 1)
        }
    
    def analyze_product_reviews(self, reviews_text):
        """
        Analyze reviews from the product reviews string
        Handles the format used in the database
        
        Args:
            reviews_text: String containing reviews (e.g., "Rating: 4.5/5 | Total Reviews: 1200")
            
        Returns:
            dict: Sentiment analysis results
        """
        # Extract rating if available
        rating_match = re.search(r'Rating:\s*([0-9.]+)', reviews_text)
        review_count_match = re.search(r'Total Reviews:\s*([0-9,KkMm.]+)', reviews_text)
        
        # Convert rating to sentiment score (-1 to 1 scale)
        if rating_match:
            rating = float(rating_match.group(1))
            # Convert 5-star rating to -1 to 1 scale
            # 5 stars = 1.0, 3 stars = 0.0, 1 star = -1.0
            sentiment_score = (rating - 3) / 2
            
            if rating >= 4.0:
                label = 'Positive'
            elif rating >= 3.0:
                label = 'Neutral'
            else:
                label = 'Negative'
            
            return {
                'overall_score': round(sentiment_score, 3),
                'overall_label': label,
                'confidence': 0.8,  # Rating-based sentiment is fairly reliable
                'source': 'rating'
            }
        
        # If no rating, return neutral
        return {
            'overall_score': 0.0,
            'overall_label': 'Neutral',
            'confidence': 0.0,
            'source': 'default'
        }
    
    def analyze_latest_reviews(self, latest_reviews_text):
        """
        Analyze the latest reviews text and extract individual review sentiments
        
        Args:
            latest_reviews_text: String containing latest reviews
            
        Returns:
            dict: Detailed sentiment analysis with aspect-based sentiments
        """
        if not latest_reviews_text or latest_reviews_text == "No detailed reviews available":
            return {
                'overall_score': 0.0,
                'overall_label': 'Neutral',
                'review_sentiments': [],
                'aspect_sentiments': {}
            }
        
        # Parse individual reviews
        review_lines = latest_reviews_text.split('\n')
        review_sentiments = []
        all_review_texts = []
        
        for line in review_lines:
            # Extract review text (after the review number and emoji)
            if re.match(r'\d+\.', line.strip()):
                # Remove numbering and rating prefix
                review_text = re.sub(r'^\d+\.\s*⭐.*?:', '', line)
                if review_text and len(review_text.strip()) > 10:
                    sentiment = self.analyze_review(review_text)
                    review_sentiments.append(sentiment)
                    all_review_texts.append(review_text)
        
        # Calculate overall sentiment
        if review_sentiments:
            avg_score = sum(s['score'] for s in review_sentiments) / len(review_sentiments)
            if avg_score >= 0.05:
                overall_label = 'Positive'
            elif avg_score <= -0.05:
                overall_label = 'Negative'
            else:
                overall_label = 'Neutral'
        else:
            avg_score = 0.0
            overall_label = 'Neutral'
        
        # Aspect-based sentiment analysis
        aspect_sentiments = self.analyze_aspects(all_review_texts)
        
        return {
            'overall_score': round(avg_score, 3),
            'overall_label': overall_label,
            'review_sentiments': review_sentiments,
            'aspect_sentiments': aspect_sentiments,
            'total_analyzed': len(review_sentiments)
        }
    
    def analyze_aspects(self, review_texts):
        """
        Perform aspect-based sentiment analysis
        
        Args:
            review_texts: List of review text strings
            
        Returns:
            dict: Aspect sentiments
        """
        aspect_sentiments = {}
        
        for aspect_name, keywords in self.aspects.items():
            aspect_scores = []
            
            for review_text in review_texts:
                review_lower = review_text.lower()
                
                # Check if aspect is mentioned in the review
                aspect_mentioned = any(keyword in review_lower for keyword in keywords)
                
                if aspect_mentioned:
                    # Extract sentences containing aspect keywords
                    sentences = re.split(r'[.!?]', review_text)
                    for sentence in sentences:
                        sentence_lower = sentence.lower()
                        if any(keyword in sentence_lower for keyword in keywords):
                            sentiment = self.analyze_review(sentence)
                            aspect_scores.append(sentiment['score'])
            
            # Calculate average sentiment for this aspect
            if aspect_scores:
                avg_score = sum(aspect_scores) / len(aspect_scores)
                if avg_score >= 0.05:
                    label = 'Positive'
                elif avg_score <= -0.05:
                    label = 'Negative'
                else:
                    label = 'Neutral'
                
                aspect_sentiments[aspect_name] = {
                    'score': round(avg_score, 3),
                    'label': label,
                    'mention_count': len(aspect_scores)
                }
        
        return aspect_sentiments
    
    def get_sentiment_emoji(self, label):
        """Get emoji representation of sentiment"""
        emoji_map = {
            'Positive': '😊',
            'Negative': '😞',
            'Neutral': '😐'
        }
        return emoji_map.get(label, '😐')
    
    def get_sentiment_color(self, label):
        """Get color code for sentiment visualization"""
        color_map = {
            'Positive': '#4CAF50',  # Green
            'Negative': '#F44336',  # Red
            'Neutral': '#FFC107'    # Amber
        }
        return color_map.get(label, '#9E9E9E')
    
    def format_sentiment_summary(self, sentiment_data):
        """
        Format sentiment data into human-readable summary
        
        Args:
            sentiment_data: Dictionary with sentiment analysis results
            
        Returns:
            str: Formatted summary string
        """
        label = sentiment_data.get('overall_label', 'Neutral')
        score = sentiment_data.get('overall_score', 0.0)
        emoji = self.get_sentiment_emoji(label)
        
        summary = f"{emoji} {label} Sentiment (Score: {score:.2f})"
        
        if 'positive_percentage' in sentiment_data:
            summary += f" | {sentiment_data['positive_percentage']}% Positive"
        
        if 'total_analyzed' in sentiment_data:
            summary += f" | Based on {sentiment_data['total_analyzed']} reviews"
        
        return summary


# Convenience functions for easy use
def analyze_product_sentiment(reviews_text, latest_reviews_text):
    """
    Quick function to analyze product sentiment from both review sources
    
    Returns:
        dict: Complete sentiment analysis
    """
    analyzer = SentimentAnalyzer()
    
    # Analyze review summary
    summary_sentiment = analyzer.analyze_product_reviews(reviews_text)
    
    # Analyze detailed reviews
    detailed_sentiment = analyzer.analyze_latest_reviews(latest_reviews_text)
    
    # Combine both analyses (prioritize detailed reviews if available)
    if detailed_sentiment['overall_score'] != 0.0:
        final_sentiment = detailed_sentiment
    else:
        final_sentiment = summary_sentiment
    
    return {
        'sentiment_score': final_sentiment['overall_score'],
        'sentiment_label': final_sentiment['overall_label'],
        'aspect_sentiments': detailed_sentiment.get('aspect_sentiments', {}),
        'summary_sentiment': summary_sentiment,
        'detailed_sentiment': detailed_sentiment
    }


if __name__ == "__main__":
    # Test the sentiment analyzer
    analyzer = SentimentAnalyzer()
    
    # Test single review
    test_review = "This product is amazing! Great quality and fast delivery. Highly recommended!"
    result = analyzer.analyze_review(test_review)
    print(f"Single Review Analysis: {result}")
    
    # Test multiple reviews
    test_reviews = [
        "Excellent product, very satisfied!",
        "Poor quality, not worth the price.",
        "It's okay, nothing special."
    ]
    batch_result = analyzer.analyze_reviews_batch(test_reviews)
    print(f"\nBatch Analysis: {batch_result}")
