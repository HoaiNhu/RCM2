"""
Quick LightFM Training Script - Simplified & Fast
Train với ít epochs hơn và có progress output
"""
import pymongo
import numpy as np
import pickle
from datetime import datetime
from lightfm import LightFM
from lightfm.data import Dataset
from lightfm.evaluation import precision_at_k, recall_at_k, auc_score
import warnings
warnings.filterwarnings('ignore')

from app.core.config import get_settings

print("="*70)
print("🚀 QUICK LIGHTFM TRAINING")
print("="*70)

# Connect MongoDB
settings = get_settings()
print(f"\n📡 Connecting to MongoDB...")
client = pymongo.MongoClient(settings.mongodb_uri)
db = client[settings.MONGODB_DATABASE]
db.command("ping")
print("✅ Connected!")

# Collect users and products
print("\n📊 Collecting data...")
users_set = set()
products_set = set()

for order in db.orders.find():
    if order.get('userId'):
        users_set.add(str(order['userId']))
    for item in order.get('orderItems', []):
        if item.get('product'):
            products_set.add(str(item['product']))

for rating in db.ratings.find():
    if rating.get('userId'):
        users_set.add(str(rating['userId']))
    if rating.get('productId'):
        products_set.add(str(rating['productId']))

all_users = list(users_set)
all_products = list(products_set)

print(f"   👥 Users: {len(all_users)}")
print(f"   📦 Products: {len(all_products)}")

# Collect interactions
print("\n🔗 Creating interactions...")
interactions = []

for order in db.orders.find():
    user_id = str(order.get('userId', ''))
    if not user_id or user_id == 'None':
        continue
    for item in order.get('orderItems', []):
        product_id = str(item.get('product', ''))
        if product_id and product_id != 'None' and user_id in all_users and product_id in all_products:
            interactions.append((user_id, product_id, 5.0))

for rating in db.ratings.find():
    user_id = str(rating.get('userId', ''))
    product_id = str(rating.get('productId', ''))
    if user_id and product_id and user_id != 'None' and product_id != 'None':
        if user_id in all_users and product_id in all_products:
            rating_value = rating.get('rating', 3)
            weight = 3.0 * (rating_value / 5.0)
            interactions.append((user_id, product_id, weight))

print(f"   Total interactions: {len(interactions)}")

# Create dataset
print("\n🏗️ Building dataset...")
dataset = Dataset()
dataset.fit(users=all_users, items=all_products)

# Build matrices
print("   Building interaction matrix...")
(interactions_matrix, weights) = dataset.build_interactions(interactions)
print(f"   Matrix shape: {interactions_matrix.shape}")

# Train model
print("\n🚀 Training LightFM model...")
print("   ⚙️  Config: 16 components, 3 epochs, WARP loss")

model = LightFM(
    no_components=16,
    loss='warp',
    learning_rate=0.05,
    random_state=42
)

print("\n📈 Training (this may take 1-2 minutes)...")
model.fit(interactions_matrix, epochs=3, num_threads=1, verbose=True)

print("\n✅ Training completed!")

# Quick evaluation
print("\n📊 Evaluating...")
try:
    precision = precision_at_k(model, interactions_matrix, k=10, num_threads=1).mean()
    recall = recall_at_k(model, interactions_matrix, k=10, num_threads=1).mean()
    auc = auc_score(model, interactions_matrix, num_threads=1).mean()
    
    print(f"   Precision@10: {precision:.4f}")
    print(f"   Recall@10:    {recall:.4f}")
    print(f"   AUC Score:    {auc:.4f}")
    
    metrics = {
        'precision_at_10': float(precision),
        'recall_at_10': float(recall),
        'auc_score': float(auc)
    }
except Exception as e:
    print(f"   ⚠️  Evaluation skipped: {e}")
    metrics = {}

# Save model
print("\n💾 Saving model...")
model_data = {
    'model': model,
    'dataset': dataset,
    'user_features_matrix': None,  # Simple version without features
    'item_features_matrix': None,
    'all_users': all_users,
    'all_products': all_products,
    'metadata': {
        'trained_at': datetime.utcnow().isoformat(),
        'n_interactions': len(interactions),
        'n_user_features': 0,
        'n_item_features': 0,
        'metrics': metrics
    }
}

with open('lightfm_model.pkl', 'wb') as f:
    pickle.dump(model_data, f)

print("✅ Model saved as: lightfm_model.pkl")
print(f"   File size: {len(pickle.dumps(model_data)) / 1024:.1f} KB")

print("\n" + "="*70)
print("🎉 TRAINING COMPLETE!")
print("   Run: py -3.11 run.py")
print("="*70)
