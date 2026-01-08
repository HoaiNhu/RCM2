"""
Train Recommendation Model using Implicit (ALS algorithm)
Nhanh hơn và tương thích tốt hơn LightFM trên Windows
"""
import pymongo
import numpy as np
import pickle
from datetime import datetime
from scipy.sparse import csr_matrix
import implicit
import warnings
warnings.filterwarnings('ignore')

from app.core.config import get_settings

print("="*70)
print("🚀 TRAINING WITH IMPLICIT ALS")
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

all_users = sorted(list(users_set))
all_products = sorted(list(products_set))

print(f"   👥 Users: {len(all_users)}")
print(f"   📦 Products: {len(all_products)}")

# Create mappings
user_to_idx = {user_id: idx for idx, user_id in enumerate(all_users)}
product_to_idx = {product_id: idx for idx, product_id in enumerate(all_products)}

# Collect interactions
print("\n🔗 Creating interaction matrix...")
rows = []
cols = []
data = []

for order in db.orders.find():
    user_id = str(order.get('userId', ''))
    if not user_id or user_id == 'None' or user_id not in user_to_idx:
        continue
    for item in order.get('orderItems', []):
        product_id = str(item.get('product', ''))
        if product_id and product_id != 'None' and product_id in product_to_idx:
            rows.append(user_to_idx[user_id])
            cols.append(product_to_idx[product_id])
            data.append(5.0)  # Order weight

for rating in db.ratings.find():
    user_id = str(rating.get('userId', ''))
    product_id = str(rating.get('productId', ''))
    if (user_id and product_id and user_id != 'None' and product_id != 'None' 
        and user_id in user_to_idx and product_id in product_to_idx):
        rating_value = rating.get('rating', 3)
        weight = 3.0 * (rating_value / 5.0)
        rows.append(user_to_idx[user_id])
        cols.append(product_to_idx[product_id])
        data.append(weight)

# Create sparse matrix
interaction_matrix = csr_matrix(
    (data, (rows, cols)), 
    shape=(len(all_users), len(all_products))
)

print(f"   Matrix shape: {interaction_matrix.shape}")
print(f"   Total interactions: {len(data)}")
print(f"   Sparsity: {100 * (1 - len(data) / (len(all_users) * len(all_products))):.2f}%")

# Train Implicit ALS model
print("\n🚀 Training Implicit ALS model...")
print("   ⚙️  Config: 32 factors, 15 iterations, regularization=0.01")

model = implicit.als.AlternatingLeastSquares(
    factors=32,
    regularization=0.01,
    iterations=15,
    random_state=42
)

print("\n📈 Training progress:")
# Implicit shows progress automatically
model.fit(interaction_matrix, show_progress=True)

print("\n✅ Training completed!")

# Evaluate
print("\n📊 Quick evaluation...")
try:
    # Calculate some basic metrics
    nonzero_users = interaction_matrix.getnnz(axis=1) > 0
    n_users_with_interactions = nonzero_users.sum()
    avg_interactions_per_user = len(data) / n_users_with_interactions
    
    print(f"   Users with interactions: {n_users_with_interactions}/{len(all_users)}")
    print(f"   Avg interactions per user: {avg_interactions_per_user:.2f}")
    
    metrics = {
        'n_users_with_interactions': int(n_users_with_interactions),
        'avg_interactions_per_user': float(avg_interactions_per_user)
    }
except Exception as e:
    print(f"   ⚠️  Evaluation skipped: {e}")
    metrics = {}

# Save model
print("\n💾 Saving model...")

# Create compatible structure with LightFM format
model_data = {
    'model': model,
    'interaction_matrix': interaction_matrix,
    'user_to_idx': user_to_idx,
    'product_to_idx': product_to_idx,
    'all_users': all_users,
    'all_products': all_products,
    'model_type': 'implicit_als',  # Mark as implicit model
    'metadata': {
        'trained_at': datetime.utcnow().isoformat(),
        'n_interactions': len(data),
        'algorithm': 'Implicit ALS',
        'factors': 32,
        'iterations': 15,
        'metrics': metrics
    }
}

with open('lightfm_model.pkl', 'wb') as f:
    pickle.dump(model_data, f)

file_size = len(pickle.dumps(model_data)) / 1024
print(f"✅ Model saved as: lightfm_model.pkl")
print(f"   File size: {file_size:.1f} KB")

print("\n" + "="*70)
print("🎉 TRAINING COMPLETE!")
print("   Algorithm: Implicit ALS (Alternating Least Squares)")
print("   Run: py -3.11 run.py")
print("="*70)
