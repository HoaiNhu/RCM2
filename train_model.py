"""
Train LightFM Model Locally
Chạy script này để train model trực tiếp trên laptop
"""
import pymongo
from bson import ObjectId
import numpy as np
import pickle
from datetime import datetime
from lightfm import LightFM
from lightfm.data import Dataset
from lightfm.evaluation import precision_at_k, recall_at_k, auc_score
import warnings
warnings.filterwarnings('ignore')

from app.core.config import get_settings


def collect_users_products(db):
    """Thu thập tất cả user_id và product_id"""
    print("\n📊 Đang thu thập users và products...")
    
    users_set = set()
    products_set = set()
    
    # From orders
    print("  - Processing orders...")
    for order in db.orders.find():
        if order.get('userId'):
            users_set.add(str(order['userId']))
        for item in order.get('orderItems', []):
            if item.get('product'):
                products_set.add(str(item['product']))
    
    # From ratings
    print("  - Processing ratings...")
    for rating in db.ratings.find():
        if rating.get('userId'):
            users_set.add(str(rating['userId']))
        if rating.get('productId'):
            products_set.add(str(rating['productId']))
    
    # From product views
    print("  - Processing product views...")
    for view in db.productviews.find():
        if view.get('userId'):
            users_set.add(str(view['userId']))
        if view.get('productId'):
            products_set.add(str(view['productId']))
    
    all_users = sorted(list(users_set))
    all_products = sorted(list(products_set))
    
    print(f"\n✅ Thu thập xong:")
    print(f"   👥 Users: {len(all_users)}")
    print(f"   📦 Products: {len(all_products)}")
    
    return all_users, all_products


def collect_user_features(db, all_users):
    """Thu thập features của users"""
    print("\n👤 Đang thu thập user features...")
    
    user_features_list = []
    all_user_feature_names = set()
    
    for idx, user_id in enumerate(all_users):
        if (idx + 1) % 100 == 0:
            print(f"   Processed {idx + 1}/{len(all_users)} users...")
        
        features = []
        
        try:
            user = db.users.find_one({'_id': ObjectId(user_id)})
            if user:
                # Rank feature
                rank_id = user.get('currentRank')
                if rank_id:
                    rank = db.ranks.find_one({'_id': ObjectId(rank_id)})
                    if rank:
                        rank_name = rank.get('rankName', 'Bronze')
                        features.append(f"rank:{rank_name}")
                        all_user_feature_names.add(f"rank:{rank_name}")
                
                # Location feature
                city = user.get('userCity', 'unknown')
                if city and city != 'unknown':
                    features.append(f"city:{city}")
                    all_user_feature_names.add(f"city:{city}")
        except Exception as e:
            pass
        
        user_features_list.append((user_id, features))
    
    print(f"\n✅ User features collected:")
    print(f"   🏷️ Unique features: {len(all_user_feature_names)}")
    
    return user_features_list, list(all_user_feature_names)


def collect_item_features(db, all_products):
    """Thu thập features của products"""
    print("\n📦 Đang thu thập item features...")
    
    item_features_list = []
    all_item_feature_names = set()
    
    for idx, product_id in enumerate(all_products):
        if (idx + 1) % 100 == 0:
            print(f"   Processed {idx + 1}/{len(all_products)} products...")
        
        features = []
        
        try:
            product = db.products.find_one({'_id': ObjectId(product_id)})
            if product:
                # Category feature
                category_id = product.get('category')
                if category_id:
                    category = db.categories.find_one({'_id': ObjectId(category_id)})
                    if category:
                        cat_name = category.get('categoryName', 'unknown')
                        features.append(f"category:{cat_name}")
                        all_item_feature_names.add(f"category:{cat_name}")
                
                # Tags feature
                tags = product.get('tags', [])
                for tag in tags[:3]:
                    if tag:
                        features.append(f"tag:{tag}")
                        all_item_feature_names.add(f"tag:{tag}")
                
                # Price range feature
                price = product.get('price', 0)
                if price < 50000:
                    price_range = "low"
                elif price < 150000:
                    price_range = "medium"
                else:
                    price_range = "high"
                features.append(f"price:{price_range}")
                all_item_feature_names.add(f"price:{price_range}")
        except Exception as e:
            pass
        
        item_features_list.append((product_id, features))
    
    print(f"\n✅ Item features collected:")
    print(f"   🏷️ Unique features: {len(all_item_feature_names)}")
    
    return item_features_list, list(all_item_feature_names)


def create_interactions(db, all_users, all_products):
    """Tạo interactions matrix"""
    print("\n🔗 Đang tạo interactions matrix...")
    
    interactions = []
    user_idx_map = {uid: idx for idx, uid in enumerate(all_users)}
    item_idx_map = {pid: idx for idx, pid in enumerate(all_products)}
    
    # From orders (weight = 5.0)
    print("  - Processing orders (weight=5.0)...")
    for order in db.orders.find():
        user_id = str(order.get('userId', ''))
        if user_id in user_idx_map:
            for item in order.get('orderItems', []):
                product_id = str(item.get('product', ''))
                if product_id in item_idx_map:
                    quantity = item.get('quantity', 1)
                    weight = 5.0 * quantity
                    interactions.append((user_id, product_id, weight))
    
    # From ratings (weight = 3.0)
    print("  - Processing ratings (weight=3.0)...")
    for rating in db.ratings.find():
        user_id = str(rating.get('userId', ''))
        product_id = str(rating.get('productId', ''))
        if user_id in user_idx_map and product_id in item_idx_map:
            rating_value = rating.get('rating', 3)
            weight = 3.0 * (rating_value / 5.0)
            interactions.append((user_id, product_id, weight))
    
    # From product views (weight = 1.0)
    print("  - Processing views (weight=1.0)...")
    for view in db.productviews.find():
        user_id = str(view.get('userId', ''))
        product_id = str(view.get('productId', ''))
        if user_id in user_idx_map and product_id in item_idx_map:
            interactions.append((user_id, product_id, 1.0))
    
    print(f"\n✅ Created {len(interactions)} interactions")
    return interactions


def train_model():
    """Main training function"""
    print("\n" + "="*70)
    print("🚀 LIGHTFM MODEL TRAINING - LOCAL")
    print("="*70)
    
    # Load settings
    settings = get_settings()
    
    # Connect to MongoDB
    print("\n📡 Connecting to MongoDB...")
    try:
        client = pymongo.MongoClient(settings.mongodb_uri)
        db = client[settings.MONGODB_DATABASE]
        db.command("ping")
        print("✅ Connected to MongoDB!")
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        return
    
    # Collect data
    all_users, all_products = collect_users_products(db)
    
    if len(all_users) < 10 or len(all_products) < 10:
        print("\n⚠️ Not enough data to train model!")
        print(f"   Need at least 10 users and 10 products")
        return
    
    user_features_list, user_feature_names = collect_user_features(db, all_users)
    item_features_list, item_feature_names = collect_item_features(db, all_products)
    interactions = create_interactions(db, all_users, all_products)
    
    # Create dataset
    print("\n🏗️ Building LightFM Dataset...")
    dataset = Dataset()
    
    dataset.fit(
        users=all_users,
        items=all_products,
        user_features=user_feature_names,
        item_features=item_feature_names
    )
    
    (interactions_matrix, weights) = dataset.build_interactions(interactions)
    user_features_matrix = dataset.build_user_features(user_features_list, normalize=False)
    item_features_matrix = dataset.build_item_features(item_features_list, normalize=False)
    
    print(f"\n✅ Dataset created:")
    print(f"   Interactions: {interactions_matrix.shape}")
    print(f"   User features: {user_features_matrix.shape}")
    print(f"   Item features: {item_features_matrix.shape}")
    
    # Train model
    print("\n🚀 Training LightFM model...")
    model = LightFM(
        no_components=16,  # Giảm xuống 16 để tránh crash
        loss='warp',
        learning_rate=0.05,
        item_alpha=1e-6,
        user_alpha=1e-6,
        random_state=42
    )
    
    print("\nTraining with full epochs (20 epochs at once)...")
    try:
        # Train without features first to test
        print("  Step 1: Training with interactions only (no features)...")
        model.fit(
            interactions_matrix,
            epochs=10,
            num_threads=1,
            verbose=False
        )
        print("  ✅ Step 1 completed!")
        
        # Then with features
        print("  Step 2: Fine-tuning with features...")
        model.fit_partial(
            interactions_matrix,
            user_features=user_features_matrix,
            item_features=item_features_matrix,
            epochs=10,
            num_threads=1
        )
        print("✅ Training completed!")
    except Exception as e:
        print(f"\n⚠️ Training error: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Evaluate
    print("\n📊 Evaluating model...")
    try:
        precision_5 = precision_at_k(model, interactions_matrix, user_features=user_features_matrix, item_features=item_features_matrix, k=5, num_threads=2).mean()
        precision_10 = precision_at_k(model, interactions_matrix, user_features=user_features_matrix, item_features=item_features_matrix, k=10, num_threads=2).mean()
        recall_5 = recall_at_k(model, interactions_matrix, user_features=user_features_matrix, item_features=item_features_matrix, k=5, num_threads=2).mean()
        recall_10 = recall_at_k(model, interactions_matrix, user_features=user_features_matrix, item_features=item_features_matrix, k=10, num_threads=2).mean()
        auc = auc_score(model, interactions_matrix, user_features=user_features_matrix, item_features=item_features_matrix, num_threads=2).mean()
        
        print(f"\n📈 Final Metrics:")
        print(f"   Precision@5:  {precision_5:.4f}")
        print(f"   Precision@10: {precision_10:.4f}")
        print(f"   Recall@5:     {recall_5:.4f}")
        print(f"   Recall@10:    {recall_10:.4f}")
        print(f"   AUC Score:    {auc:.4f}")
    except Exception as e:
        print(f"⚠️ Could not calculate metrics: {e}")
        print("   Model training completed, metrics unavailable")
        precision_5 = precision_10 = recall_5 = recall_10 = auc = 0.0
    
    # Save model
    print("\n💾 Saving model...")
    model_data = {
        'model': model,
        'dataset': dataset,
        'user_features_matrix': user_features_matrix,
        'item_features_matrix': item_features_matrix,
        'all_users': all_users,
        'all_products': all_products,
        'metadata': {
            'trained_at': datetime.now().isoformat(),
            'n_users': len(all_users),
            'n_products': len(all_products),
            'n_interactions': len(interactions),
            'n_user_features': len(user_feature_names),
            'n_item_features': len(item_feature_names),
            'metrics': {
                'precision_at_5': float(precision_5),
                'precision_at_10': float(precision_10),
                'recall_at_5': float(recall_5),
                'recall_at_10': float(recall_10),
                'auc_score': float(auc)
            }
        }
    }
    
    output_file = settings.LIGHTFM_MODEL_PATH
    with open(output_file, 'wb') as f:
        pickle.dump(model_data, f, protocol=pickle.HIGHEST_PROTOCOL)
    
    import os
    file_size = os.path.getsize(output_file) / (1024 * 1024)
    
    print(f"\n✅ Model saved successfully!")
    print(f"   📁 File: {output_file}")
    print(f"   📊 Size: {file_size:.2f} MB")
    
    print("\n" + "="*70)
    print("🎉 TRAINING COMPLETED!")
    print("="*70)
    print("\n💡 Next steps:")
    print("   1. Restart server: python run.py")
    print("   2. Test API: http://localhost:8004/docs")
    print("   3. Check model info: GET /api/v1/model/info")


if __name__ == "__main__":
    try:
        train_model()
    except KeyboardInterrupt:
        print("\n\n⚠️ Training interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error during training: {e}")
        import traceback
        traceback.print_exc()
