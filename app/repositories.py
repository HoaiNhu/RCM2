"""
Repository layer for MongoDB data access
Follows Repository Pattern for better testability and maintainability
"""
from typing import List, Optional, Dict, Any
from bson import ObjectId
from pymongo.database import Database


class ProductRepository:
    """Repository for product data access"""
    
    def __init__(self, db: Database):
        self.collection = db.products
    
    def find_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Find product by ID"""
        try:
            return self.collection.find_one({'_id': ObjectId(product_id)})
        except:
            return None
    
    def find_popular(
        self, 
        limit: int = 10,
        category_ids: Optional[List[str]] = None,
        exclude_id: Optional[str] = None,
        min_rating: float = 2.0
    ) -> List[Dict[str, Any]]:
        """Find popular products sorted by rating and total ratings"""
        query = {'averageRating': {'$gte': min_rating}}
        
        if category_ids:
            query['category'] = {'$in': [ObjectId(cid) for cid in category_ids]}
        
        if exclude_id:
            query['_id'] = {'$ne': ObjectId(exclude_id)}
        
        return list(
            self.collection.find(query)
            .sort([('averageRating', -1), ('totalRatings', -1)])
            .limit(limit)
        )
    
    def find_by_category(
        self,
        category_id: str,
        limit: int = 10,
        exclude_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Find products in a specific category"""
        query = {'category': ObjectId(category_id)}
        
        if exclude_id:
            query['_id'] = {'$ne': ObjectId(exclude_id)}
        
        return list(
            self.collection.find(query)
            .sort([('averageRating', -1), ('totalRatings', -1)])
            .limit(limit)
        )
    
    def find_similar_products(
        self,
        product_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find similar products with maximum diversity using hash-based selection
        Each product_id gets a unique but consistent set of recommendations
        
        Args:
            product_id: ID of the reference product
            limit: Maximum number of similar products to return
            
        Returns:
            List of similar products (unique per product_id, consistent per call)
        """
        try:
            import random
            import hashlib
            
            # Use product_id hash as seed for consistency
            seed = int(hashlib.md5(product_id.encode()).hexdigest()[:8], 16)
            random.seed(seed)
            
            # Get reference product
            ref_product = self.find_by_id(product_id)
            if not ref_product:
                random.seed()
                return []
            
            # Fetch ALL candidate products (excluding self)
            all_products = list(
                self.collection.find({
                    '_id': {'$ne': ObjectId(product_id)}
                }).limit(200)  # Reasonable limit
            )
            
            if not all_products:
                random.seed()
                return []
            
            # Separate by category
            same_category = []
            diff_category = []
            
            ref_category = ref_product.get('category')
            
            for prod in all_products:
                if ref_category and prod.get('category') == ref_category:
                    same_category.append(prod)
                else:
                    diff_category.append(prod)
            
            # Shuffle both lists with seeded random
            random.shuffle(same_category)
            random.shuffle(diff_category)
            
            # Mix: 30% same category, 70% different categories for maximum diversity
            same_cat_count = max(1, int(limit * 0.3))
            diff_cat_count = limit - same_cat_count
            
            result = []
            result.extend(same_category[:same_cat_count])
            result.extend(diff_category[:diff_cat_count])
            
            # If still need more, add whatever is available
            if len(result) < limit:
                remaining = same_category[same_cat_count:] + diff_category[diff_cat_count:]
                random.shuffle(remaining)
                result.extend(remaining[:limit - len(result)])
            
            # Reset random seed
            random.seed()
            
            return result[:limit]
            
        except Exception as e:
            print(f"❌ Error finding similar products: {e}")
            import random
            random.seed()
            return []


class UserQuizRepository:
    """Repository for user quiz responses"""
    
    def __init__(self, db: Database):
        self.collection = db.userquizresponses
    
    def find_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Find all quiz responses for a user"""
        return list(self.collection.find({'userId': user_id}))
    
    def find_by_user_and_session(self, user_id: str, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Find quiz responses for a user and optional session"""
        query = {'userId': user_id}
        if session_id:
            query['sessionId'] = session_id
        return list(self.collection.find(query))
    
    def extract_preferred_categories(self, responses: List[Dict[str, Any]]) -> List[str]:
        """Extract preferred categories from quiz responses"""
        preferred_categories = set()
        
        for response in responses:
            answer = response.get('answer', '').lower()
            
            # Map quiz answers to categories
            # Customize this based on your quiz structure
            if any(keyword in answer for keyword in ['sweet', 'cake', 'dessert']):
                preferred_categories.add('cakes')
            elif any(keyword in answer for keyword in ['drink', 'beverage', 'coffee', 'tea']):
                preferred_categories.add('beverages')
            elif any(keyword in answer for keyword in ['bread', 'bakery']):
                preferred_categories.add('bakery')
        
        return list(preferred_categories)
