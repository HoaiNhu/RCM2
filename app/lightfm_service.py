"""
LightFM-based Recommendation Service
Clean, production-ready implementation with proper separation of concerns
"""
import os
import pickle
import json
from typing import List, Optional, Dict, Any
from bson import ObjectId
import numpy as np
from pymongo.database import Database
from redis import Redis

from .repositories import ProductRepository, UserQuizRepository
from .core.config import get_settings
from .content_based_service import ContentBasedRecommender


class LightFMRecommendationService:
    """
    Service for LightFM-based recommendations
    
    Handles:
    - Model predictions for existing users
    - Cold start for new users
    - Fallback recommendations
    - Caching for performance
    """
    
    def __init__(self, db: Database, redis_client: Optional[Redis] = None):
        """
        Initialize recommendation service
        
        Args:
            db: MongoDB database connection
            redis_client: Optional Redis client for caching
        """
        self.db = db
        self.redis_client = redis_client
        self.settings = get_settings()
        
        # Repositories
        self.product_repo = ProductRepository(db)
        self.quiz_repo = UserQuizRepository(db)
        
        # Content-Based model
        self.content_based = ContentBasedRecommender()
        self._load_content_based_model()
        
        # Model components (loaded lazily)
        self.model = None
        self.dataset = None
        self.user_features_matrix = None
        self.item_features_matrix = None
        self.user_mapping = None
        self.item_mapping = None
        self.all_users = []
        self.all_products = []
        self.metadata = {}
        
        # Load model if exists
        self._load_model()
    
    def _load_model(self) -> bool:
        """Load LightFM model from pickle file"""
        model_path = self.settings.LIGHTFM_MODEL_PATH
        
        if not os.path.exists(model_path):
            print(f"⚠️  Model file not found: {model_path}")
            print(f"   Train model on Google Colab and copy {model_path} here")
            return False
        
        try:
            print(f"📦 Loading model from {model_path}...")
            
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            
            # Extract model components
            self.model = model_data['model']
            self.all_users = model_data['all_users']
            self.all_products = model_data['all_products']
            self.metadata = model_data.get('metadata', {})
            
            # Check model type
            model_type = model_data.get('model_type', 'lightfm')
            
            if model_type == 'implicit_als':
                # Implicit ALS model
                print("   📌 Model type: Implicit ALS")
                self.user_mapping = model_data['user_to_idx']
                self.item_mapping = model_data['product_to_idx']
                self.dataset = None
                self.user_features_matrix = None
                self.item_features_matrix = None
            else:
                # LightFM model
                print("   📌 Model type: LightFM")
                self.dataset = model_data.get('dataset')
                self.user_features_matrix = model_data.get('user_features_matrix')
                self.item_features_matrix = model_data.get('item_features_matrix')
                
                if self.dataset:
                    # Get mappings from dataset
                    mappings = self.dataset.mapping()
                    self.user_mapping = mappings[0]  # user_id -> internal_id
                    self.item_mapping = mappings[2]  # product_id -> internal_id
                else:
                    # Simple model without dataset
                    self.user_mapping = {user_id: idx for idx, user_id in enumerate(self.all_users)}
                    self.item_mapping = {product_id: idx for idx, product_id in enumerate(self.all_products)}
            
            self._log_model_info()
            return True
            
        except Exception as e:
            print(f"❌ Failed to load model: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _load_content_based_model(self):
        """Load content-based model if available"""
        try:
            model_path = 'content_based_model.pkl'
            if os.path.exists(model_path):
                self.content_based.load(model_path)
                print("   ✅ Content-Based model loaded")
            else:
                print("   ⚠️ Content-Based model not found (will use category-based similarity)")
        except Exception as e:
            print(f"   ⚠️ Could not load Content-Based model: {e}")
    
    def _log_model_info(self):
        """Log model information after loading"""
        print(f"✅ Model loaded successfully!")
        print(f"   📊 Users: {len(self.all_users)}")
        print(f"   📦 Products: {len(self.all_products)}")
        print(f"   🕒 Trained at: {self.metadata.get('trained_at', 'N/A')}")
        
        if 'metrics' in self.metadata:
            metrics = self.metadata['metrics']
            print(f"   📈 Metrics:")
            print(f"      - Precision@10: {metrics.get('precision_at_10', 0):.4f}")
            print(f"      - Recall@10: {metrics.get('recall_at_10', 0):.4f}")
            print(f"      - AUC Score: {metrics.get('auc_score', 0):.4f}")
    
    def is_ready(self) -> bool:
        """Check if model is ready for predictions"""
        return self.model is not None
    
    def recommend(
        self, 
        user_id: str, 
        current_product_id: Optional[str] = None,
        n_items: int = None,
        filter_categories: Optional[List[str]] = None
    ) -> List[str]:
        """
        Get product recommendations for user
        
        Args:
            user_id: User ID
            current_product_id: Optional current product to get similar items for
            n_items: Number of recommendations (default from settings)
            filter_categories: Optional category IDs to filter
            
        Returns:
            List of recommended product IDs
        """
        n_items = n_items or self.settings.DEFAULT_N_ITEMS
        
        # Try cache first
        cached = self._get_cached_recommendations(user_id, current_product_id, n_items)
        if cached:
            return cached
        
        # If current_product_id is provided, mix similar products with user preferences
        # This gives context-aware recommendations regardless of user state
        if current_product_id:
            recommendations = self._context_aware_recommendations(
                user_id, current_product_id, n_items, filter_categories
            )
        # Otherwise, use regular user-based recommendations
        elif not self.is_ready():
            recommendations = self._fallback_recommendations(
                user_id, None, n_items, filter_categories
            )
        elif user_id not in self.user_mapping:
            recommendations = self._cold_start_recommendations(
                user_id, None, n_items, filter_categories
            )
        else:
            recommendations = self._model_recommendations(
                user_id, None, n_items, filter_categories
            )
        
        # Cache the result
        self._cache_recommendations(user_id, current_product_id, n_items, recommendations)
        
        return recommendations
    
    def _model_recommendations(
        self,
        user_id: str,
        current_product_id: Optional[str],
        n_items: int,
        filter_categories: Optional[List[str]]
    ) -> List[str]:
        """Generate recommendations using model (LightFM or Implicit)"""
        try:
            # Get user internal ID
            user_internal_id = self.user_mapping[user_id]
            
            # Check if this is Implicit or LightFM model
            is_implicit = self.metadata.get('algorithm') == 'Implicit ALS'
            
            if is_implicit:
                # Use Implicit ALS model
                recommendations_with_scores = self.model.recommend(
                    user_internal_id,
                    None,  # No need for user_items for predict
                    N=n_items * 3,  # Get more to filter
                    filter_already_liked_items=False
                )
                # recommendations_with_scores is tuple of (indices, scores)
                top_indices = recommendations_with_scores[0]
            else:
                # Use LightFM model
                n_products = len(self.all_products)
                item_ids = np.arange(n_products)
                
                scores = self.model.predict(
                    user_ids=user_internal_id,
                    item_ids=item_ids,
                    user_features=self.user_features_matrix,
                    item_features=self.item_features_matrix
                )
                
                # Sort by score (descending)
                top_indices = np.argsort(-scores)
            
            # Filter and collect recommendations
            recommendations = []
            seen_categories = {}
            
            for idx in top_indices:
                if len(recommendations) >= n_items:
                    break
                
                product_id = self.all_products[idx]
                
                # Skip current product
                if current_product_id and product_id == current_product_id:
                    continue
                
                # Validate and filter product
                product = self.product_repo.find_by_id(product_id)
                if not product:
                    continue
                
                # Apply filters
                if not self._should_include_product(
                    product, filter_categories, seen_categories
                ):
                    continue
                
                recommendations.append(product_id)
            
            # Ensure we have enough recommendations
            if len(recommendations) < n_items:
                recommendations = self._pad_with_fallback(
                    recommendations, user_id, current_product_id, n_items, filter_categories
                )
            
            return recommendations[:n_items]
            
        except Exception as e:
            print(f"❌ Error in model recommendations: {e}")
            return self._fallback_recommendations(user_id, current_product_id, n_items, filter_categories)
    
    def _cold_start_recommendations(
        self,
        user_id: str,
        current_product_id: Optional[str],
        n_items: int,
        filter_categories: Optional[List[str]]
    ) -> List[str]:
        """
        Recommendations for new users (cold start)
        Strategy: Quiz-based preferences + popular products
        """
        try:
            recommendations = []
            
            # Check user quiz responses
            quiz_responses = self.quiz_repo.find_by_user(user_id)
            
            if quiz_responses:
                # Extract preferred categories from quiz
                preferred_categories = self.quiz_repo.extract_preferred_categories(quiz_responses)
                
                if preferred_categories:
                    # Get popular products from preferred categories
                    products = self.product_repo.find_popular(
                        limit=n_items,
                        category_ids=preferred_categories,
                        exclude_id=current_product_id
                    )
                    recommendations = [str(p['_id']) for p in products]
            
            # Pad with popular products if needed
            if len(recommendations) < n_items:
                recommendations = self._pad_with_fallback(
                    recommendations, user_id, current_product_id, n_items, filter_categories
                )
            
            return recommendations[:n_items]
            
        except Exception as e:
            print(f"❌ Error in cold start recommendations: {e}")
            return self._fallback_recommendations(user_id, current_product_id, n_items, filter_categories)
    
    def _context_aware_recommendations(
        self,
        user_id: str,
        current_product_id: str,
        n_items: int,
        filter_categories: Optional[List[str]]
    ) -> List[str]:
        """
        Context-aware recommendations when viewing a specific product
        Strategy: Mix similar products (60%) with user preferences (40%)
        Uses Content-Based model if available, falls back to category-based
        """
        try:
            recommendations = []
            similar_count = int(n_items * 0.6)  # 60% similar products
            
            # Try Content-Based model first
            if self.content_based.similarity_matrix is not None:
                try:
                    similar_ids = self.content_based.get_similar_products(
                        product_id=current_product_id,
                        n_items=similar_count
                    )
                    recommendations.extend(similar_ids)
                except Exception as e:
                    print(f"⚠️ Content-Based failed, using fallback: {e}")
            
            # Fallback to category-based if content-based didn't work or not enough
            if len(recommendations) < similar_count:
                similar_products = self.product_repo.find_similar_products(
                    product_id=current_product_id,
                    limit=similar_count - len(recommendations)
                )
                recommendations.extend([str(p['_id']) for p in similar_products])
            
            # Get user-preference products to fill the rest (40%)
            remaining = n_items - len(recommendations)
            if remaining > 0:
                if self.is_ready() and user_id in self.user_mapping:
                    # Use collaborative filtering for user preferences
                    user_prefs = self._model_recommendations(
                        user_id, current_product_id, remaining, filter_categories
                    )
                else:
                    # Use popular products as fallback
                    popular = self.product_repo.find_popular(
                        limit=remaining,
                        exclude_id=current_product_id
                    )
                    user_prefs = [str(p['_id']) for p in popular]
                
                # Add user preferences that aren't already in recommendations
                for prod_id in user_prefs:
                    if prod_id not in recommendations:
                        recommendations.append(prod_id)
                        if len(recommendations) >= n_items:
                            break
            
            # If still not enough, pad with popular products
            if len(recommendations) < n_items:
                recommendations = self._pad_with_fallback(
                    recommendations, user_id, current_product_id, n_items, filter_categories
                )
            
            return recommendations[:n_items]
            
        except Exception as e:
            print(f"❌ Error in context-aware recommendations: {e}")
            return self._fallback_recommendations(user_id, current_product_id, n_items, filter_categories)
    
    def _fallback_recommendations(
        self,
        user_id: str,
        current_product_id: Optional[str],
        n_items: int,
        filter_categories: Optional[List[str]]
    ) -> List[str]:
        """
        Fallback recommendations when model is unavailable
        Strategy: Similar products (same category) or popular products
        """
        try:
            # Try similar products first
            if current_product_id:
                similar_products = self.product_repo.find_similar_products(
                    product_id=current_product_id,
                    limit=n_items
                )
                
                if similar_products:
                    return [str(p['_id']) for p in similar_products]
            
            # Fallback to popular products
            popular_products = self.product_repo.find_popular(
                limit=n_items,
                category_ids=filter_categories,
                exclude_id=current_product_id
            )
            
            return [str(p['_id']) for p in popular_products]
            
        except Exception as e:
            print(f"❌ Error in fallback recommendations: {e}")
            return []
    
    def _should_include_product(
        self,
        product: Dict[str, Any],
        filter_categories: Optional[List[str]],
        seen_categories: Dict[str, int]
    ) -> bool:
        """Check if product should be included in recommendations"""
        # Quality filter
        avg_rating = product.get('averageRating', 0)
        if avg_rating < self.settings.MIN_RATING_THRESHOLD:
            return False
        
        # Category filter
        category_id = str(product.get('category', ''))
        if filter_categories and category_id not in filter_categories:
            return False
        
        # Diversity: limit products per category
        if category_id:
            category_count = seen_categories.get(category_id, 0)
            if category_count >= self.settings.MAX_PRODUCTS_PER_CATEGORY:
                return False
            seen_categories[category_id] = category_count + 1
        
        return True
    
    def _pad_with_fallback(
        self,
        current_recommendations: List[str],
        user_id: str,
        current_product_id: Optional[str],
        target_count: int,
        filter_categories: Optional[List[str]]
    ) -> List[str]:
        """Pad recommendations with fallback if not enough"""
        needed = target_count - len(current_recommendations)
        if needed <= 0:
            return current_recommendations
        
        fallback = self._fallback_recommendations(
            user_id, current_product_id, needed, filter_categories
        )
        
        # Add fallback items not already in recommendations
        result = current_recommendations.copy()
        for product_id in fallback:
            if product_id not in result:
                result.append(product_id)
                if len(result) >= target_count:
                    break
        
        return result
    
    def _get_cached_recommendations(
        self,
        user_id: str,
        current_product_id: Optional[str],
        n_items: int
    ) -> Optional[List[str]]:
        """Get recommendations from cache"""
        if not self.redis_client:
            return None
        
        try:
            cache_key = f"lightfm:{user_id}:{current_product_id or 'none'}:{n_items}"
            cached = self.redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
        except:
            pass
        
        return None
    
    def _cache_recommendations(
        self,
        user_id: str,
        current_product_id: Optional[str],
        n_items: int,
        recommendations: List[str]
    ):
        """Cache recommendations"""
        if not self.redis_client:
            return
        
        try:
            cache_key = f"lightfm:{user_id}:{current_product_id or 'none'}:{n_items}"
            self.redis_client.setex(
                cache_key,
                self.settings.CACHE_TTL,
                json.dumps(recommendations)
            )
        except:
            pass
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        if not self.is_ready():
            return {
                'status': 'not_loaded',
                'message': 'Model not found. Train on Google Colab and copy lightfm_model.pkl here.'
            }
        
        return {
            'status': 'ready',
            'n_users': len(self.all_users),
            'n_products': len(self.all_products),
            'trained_at': self.metadata.get('trained_at'),
            'metrics': self.metadata.get('metrics', {}),
            'n_interactions': self.metadata.get('n_interactions', 0),
            'n_user_features': self.metadata.get('n_user_features', 0),
            'n_item_features': self.metadata.get('n_item_features', 0)
        }
