"""
Content-Based Filtering Service
Uses product features (name, category, price, rating) to find similar items
"""
from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler
import pickle
import os


class ContentBasedRecommender:
    """Content-based recommendation using product features"""
    
    def __init__(self):
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=500,
            ngram_range=(1, 2),
            min_df=1,  # Include terms that appear in at least 1 document
            lowercase=True,
            # Removed stop_words to support Vietnamese and special terms
            token_pattern=r'(?u)\b\w+\b'  # Include Vietnamese characters
        )
        self.scaler = StandardScaler()
        
        # Will be populated during fit
        self.product_ids = []
        self.tfidf_matrix = None
        self.feature_matrix = None
        self.similarity_matrix = None
        self.product_to_idx = {}
        
    def _extract_text_features(self, product: Dict[str, Any]) -> str:
        """Extract text from product for TF-IDF"""
        texts = []
        
        # Product name
        if 'name' in product and product['name']:
            texts.append(str(product['name']))
        
        # Category
        if 'category' in product and product['category']:
            cat_name = product['category'].get('name', '') if isinstance(product['category'], dict) else str(product['category'])
            if cat_name:
                texts.append(cat_name)
        
        # Description (if available)
        if 'description' in product and product['description']:
            texts.append(str(product['description']))
        
        # Tags (if available)
        if 'tags' in product and isinstance(product['tags'], list):
            texts.extend([str(tag) for tag in product['tags'] if tag])
        
        # Return combined text or placeholder if empty
        result = ' '.join(texts).strip()
        return result if result else 'product'  # Fallback to avoid empty strings
    
    def _extract_numerical_features(self, product: Dict[str, Any]) -> List[float]:
        """Extract numerical features from product"""
        features = []
        
        # Price (normalized)
        price = product.get('price', 0)
        features.append(float(price) if price else 0.0)
        
        # Average rating
        rating = product.get('averageRating', 0)
        features.append(float(rating) if rating else 0.0)
        
        # Total ratings (log scale)
        total_ratings = product.get('totalRatings', 0)
        features.append(np.log1p(float(total_ratings)) if total_ratings else 0.0)
        
        # Discount percentage (if available)
        discount = product.get('discount', 0)
        features.append(float(discount) if discount else 0.0)
        
        return features
    
    def fit(self, products: List[Dict[str, Any]]):
        """
        Fit the content-based model on products
        
        Args:
            products: List of product documents from MongoDB
        """
        if not products:
            raise ValueError("No products provided for training")
        
        print(f"🔄 Training Content-Based model on {len(products)} products...")
        
        # Store product IDs and create mapping
        self.product_ids = [str(p['_id']) for p in products]
        self.product_to_idx = {pid: idx for idx, pid in enumerate(self.product_ids)}
        
        # Extract text features
        text_features = [self._extract_text_features(p) for p in products]
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(text_features)
        
        # Extract numerical features
        numerical_features = np.array([self._extract_numerical_features(p) for p in products])
        self.feature_matrix = self.scaler.fit_transform(numerical_features)
        
        # Combine TF-IDF and numerical features
        # Weight: 70% text similarity, 30% numerical features
        tfidf_dense = self.tfidf_matrix.toarray()
        
        # Normalize to same scale
        tfidf_norm = tfidf_dense / (np.linalg.norm(tfidf_dense, axis=1, keepdims=True) + 1e-10)
        feature_norm = self.feature_matrix / (np.linalg.norm(self.feature_matrix, axis=1, keepdims=True) + 1e-10)
        
        # Combine features
        combined_features = np.hstack([
            tfidf_norm * 0.7,  # 70% weight on text
            feature_norm * 0.3   # 30% weight on numerical
        ])
        
        # Calculate similarity matrix
        self.similarity_matrix = cosine_similarity(combined_features)
        
        print(f"✅ Content-Based model trained!")
        print(f"   📊 Text features: {self.tfidf_matrix.shape[1]} dimensions")
        print(f"   📊 Numerical features: {self.feature_matrix.shape[1]} dimensions")
        
    def get_similar_products(
        self,
        product_id: str,
        n_items: int = 10,
        exclude_ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        Get similar products based on content similarity
        
        Args:
            product_id: Reference product ID
            n_items: Number of similar products to return
            exclude_ids: Product IDs to exclude from results
            
        Returns:
            List of similar product IDs
        """
        if self.similarity_matrix is None:
            raise ValueError("Model not trained. Call fit() first.")
        
        if product_id not in self.product_to_idx:
            return []
        
        # Get similarity scores
        idx = self.product_to_idx[product_id]
        similarities = self.similarity_matrix[idx]
        
        # Create list of (product_id, similarity) excluding self
        candidates = []
        for i, sim in enumerate(similarities):
            pid = self.product_ids[i]
            
            # Skip self
            if pid == product_id:
                continue
            
            # Skip excluded products
            if exclude_ids and pid in exclude_ids:
                continue
            
            candidates.append((pid, sim))
        
        # Sort by similarity descending
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        # Return top N product IDs
        return [pid for pid, _ in candidates[:n_items]]
    
    def get_similarity_score(self, product_id1: str, product_id2: str) -> float:
        """Get similarity score between two products"""
        if self.similarity_matrix is None:
            return 0.0
        
        if product_id1 not in self.product_to_idx or product_id2 not in self.product_to_idx:
            return 0.0
        
        idx1 = self.product_to_idx[product_id1]
        idx2 = self.product_to_idx[product_id2]
        
        return float(self.similarity_matrix[idx1, idx2])
    
    def save(self, filepath: str):
        """Save model to disk"""
        model_data = {
            'tfidf_vectorizer': self.tfidf_vectorizer,
            'scaler': self.scaler,
            'product_ids': self.product_ids,
            'tfidf_matrix': self.tfidf_matrix,
            'feature_matrix': self.feature_matrix,
            'similarity_matrix': self.similarity_matrix,
            'product_to_idx': self.product_to_idx
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"✅ Content-Based model saved to {filepath}")
    
    def load(self, filepath: str):
        """Load model from disk"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found: {filepath}")
        
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.tfidf_vectorizer = model_data['tfidf_vectorizer']
        self.scaler = model_data['scaler']
        self.product_ids = model_data['product_ids']
        self.tfidf_matrix = model_data['tfidf_matrix']
        self.feature_matrix = model_data['feature_matrix']
        self.similarity_matrix = model_data['similarity_matrix']
        self.product_to_idx = model_data['product_to_idx']
        
        print(f"✅ Content-Based model loaded from {filepath}")
        print(f"   📊 {len(self.product_ids)} products indexed")
