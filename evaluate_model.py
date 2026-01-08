"""
Evaluate Implicit ALS Model
Calculate precision, recall, MAP, and other metrics
"""
import pymongo
import numpy as np
import pickle
from scipy.sparse import csr_matrix
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

from app.core.config import get_settings

print("="*70)
print("📊 EVALUATING IMPLICIT ALS MODEL")
print("="*70)

# Load model
print("\n1️⃣ Loading model...")
with open('lightfm_model.pkl', 'rb') as f:
    model_data = pickle.load(f)

model = model_data['model']
user_to_idx = model_data['user_to_idx']
product_to_idx = model_data['product_to_idx']
all_users = model_data['all_users']
all_products = model_data['all_products']

print(f"   ✅ Model loaded")
print(f"   👥 Users: {len(all_users)}")
print(f"   📦 Products: {len(all_products)}")

# Connect MongoDB and get test data
print("\n2️⃣ Preparing test data...")
settings = get_settings()
client = pymongo.MongoClient(settings.mongodb_uri)
db = client[settings.MONGODB_DATABASE]

# Rebuild interaction matrix
rows = []
cols = []
data = []
user_items_dict = defaultdict(set)

for order in db.orders.find():
    user_id = str(order.get('userId', ''))
    if not user_id or user_id == 'None' or user_id not in user_to_idx:
        continue
    for item in order.get('orderItems', []):
        product_id = str(item.get('product', ''))
        if product_id and product_id != 'None' and product_id in product_to_idx:
            user_idx = user_to_idx[user_id]
            product_idx = product_to_idx[product_id]
            rows.append(user_idx)
            cols.append(product_idx)
            data.append(5.0)
            user_items_dict[user_idx].add(product_idx)

for rating in db.ratings.find():
    user_id = str(rating.get('userId', ''))
    product_id = str(rating.get('productId', ''))
    if (user_id and product_id and user_id != 'None' and product_id != 'None' 
        and user_id in user_to_idx and product_id in product_to_idx):
        user_idx = user_to_idx[user_id]
        product_idx = product_to_idx[product_id]
        rating_value = rating.get('rating', 3)
        weight = 3.0 * (rating_value / 5.0)
        rows.append(user_idx)
        cols.append(product_idx)
        data.append(weight)
        user_items_dict[user_idx].add(product_idx)

interaction_matrix = csr_matrix(
    (data, (rows, cols)), 
    shape=(len(all_users), len(all_products))
)

print(f"   ✅ Interaction matrix: {interaction_matrix.shape}")
print(f"   📊 Total interactions: {len(data)}")
print(f"   👤 Users with interactions: {len(user_items_dict)}")

# Calculate metrics
print("\n3️⃣ Calculating metrics...")

def precision_at_k(recommendations, actual_items, k):
    """Calculate precision@k"""
    if len(actual_items) == 0:
        return 0.0
    
    rec_k = recommendations[:k]
    relevant = sum(1 for item in rec_k if item in actual_items)
    return relevant / k

def recall_at_k(recommendations, actual_items, k):
    """Calculate recall@k"""
    if len(actual_items) == 0:
        return 0.0
    
    rec_k = recommendations[:k]
    relevant = sum(1 for item in rec_k if item in actual_items)
    return relevant / len(actual_items)

def average_precision(recommendations, actual_items):
    """Calculate average precision"""
    if len(actual_items) == 0:
        return 0.0
    
    num_hits = 0
    sum_precisions = 0.0
    
    for k, item in enumerate(recommendations, 1):
        if item in actual_items:
            num_hits += 1
            sum_precisions += num_hits / k
    
    return sum_precisions / len(actual_items) if num_hits > 0 else 0.0

# Evaluate on all users
k_values = [5, 10, 20]
precision_scores = {k: [] for k in k_values}
recall_scores = {k: [] for k in k_values}
map_scores = []
coverage_items = set()

print(f"\n   Evaluating {len(user_items_dict)} users...")
for user_idx in user_items_dict:
    # Get ground truth items
    actual_items = user_items_dict[user_idx]
    
    # Get recommendations
    try:
        recs = model.recommend(
            user_idx,
            interaction_matrix[user_idx],
            N=50,
            filter_already_liked_items=True
        )
        # recs is tuple of (indices, scores)
        recommended_items = recs[0].tolist()
        coverage_items.update(recommended_items[:20])
        
        # Calculate metrics at different k
        for k in k_values:
            prec = precision_at_k(recommended_items, actual_items, k)
            rec = recall_at_k(recommended_items, actual_items, k)
            precision_scores[k].append(prec)
            recall_scores[k].append(rec)
        
        # Calculate MAP
        ap = average_precision(recommended_items, actual_items)
        map_scores.append(ap)
        
    except Exception as e:
        # Skip users with errors
        continue

# Calculate averages
print("\n" + "="*70)
print("📈 EVALUATION RESULTS")
print("="*70)

for k in k_values:
    avg_prec = np.mean(precision_scores[k]) if precision_scores[k] else 0
    avg_recall = np.mean(recall_scores[k]) if recall_scores[k] else 0
    
    print(f"\n📊 Metrics @ K={k}:")
    print(f"   Precision@{k}:  {avg_prec:.4f} ({avg_prec*100:.2f}%)")
    print(f"   Recall@{k}:     {avg_recall:.4f} ({avg_recall*100:.2f}%)")
    
    # F1 Score
    if avg_prec + avg_recall > 0:
        f1 = 2 * (avg_prec * avg_recall) / (avg_prec + avg_recall)
        print(f"   F1-Score@{k}:   {f1:.4f} ({f1*100:.2f}%)")

# MAP
avg_map = np.mean(map_scores) if map_scores else 0
print(f"\n🎯 Mean Average Precision (MAP):")
print(f"   MAP: {avg_map:.4f} ({avg_map*100:.2f}%)")

# Coverage
coverage = len(coverage_items) / len(all_products)
print(f"\n📦 Catalog Coverage:")
print(f"   {len(coverage_items)}/{len(all_products)} products recommended")
print(f"   Coverage: {coverage:.4f} ({coverage*100:.2f}%)")

# User coverage
user_coverage = len(user_items_dict) / len(all_users)
print(f"\n👥 User Coverage:")
print(f"   {len(user_items_dict)}/{len(all_users)} users have interactions")
print(f"   Coverage: {user_coverage:.4f} ({user_coverage*100:.2f}%)")

# Save metrics
print("\n💾 Saving updated metrics...")
model_data['metadata']['metrics'] = {
    'precision_at_5': float(np.mean(precision_scores[5])) if precision_scores[5] else 0,
    'precision_at_10': float(np.mean(precision_scores[10])) if precision_scores[10] else 0,
    'precision_at_20': float(np.mean(precision_scores[20])) if precision_scores[20] else 0,
    'recall_at_5': float(np.mean(recall_scores[5])) if recall_scores[5] else 0,
    'recall_at_10': float(np.mean(recall_scores[10])) if recall_scores[10] else 0,
    'recall_at_20': float(np.mean(recall_scores[20])) if recall_scores[20] else 0,
    'map': float(avg_map),
    'catalog_coverage': float(coverage),
    'user_coverage': float(user_coverage)
}

with open('lightfm_model.pkl', 'wb') as f:
    pickle.dump(model_data, f)

print("✅ Metrics saved to model file")

print("\n" + "="*70)
print("🎉 EVALUATION COMPLETE")
print("="*70)

# Interpretation
print("\n📝 Interpretation:")
if avg_map > 0.1:
    print("   ✅ Model performs well with good ranking quality")
elif avg_map > 0.05:
    print("   ⚠️  Model has moderate performance, could be improved")
else:
    print("   ❌ Model needs improvement, consider more data or tuning")

if coverage > 0.5:
    print("   ✅ Good catalog coverage - diverse recommendations")
elif coverage > 0.3:
    print("   ⚠️  Moderate coverage - some products rarely recommended")
else:
    print("   ❌ Low coverage - recommendations lack diversity")
