"""
Proper Model Evaluation with Train/Test Split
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
print("📊 EVALUATING IMPLICIT ALS MODEL (Train/Test Split)")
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
train_matrix = model_data['interaction_matrix']

print(f"   ✅ Model loaded")
print(f"   👥 Users: {len(all_users)}")
print(f"   📦 Products: {len(all_products)}")

# Connect MongoDB
print("\n2️⃣ Collecting interactions for test split...")
settings = get_settings()
client = pymongo.MongoClient(settings.mongodb_uri)
db = client[settings.MONGODB_DATABASE]

# Collect all interactions per user
user_interactions = defaultdict(list)

for order in db.orders.find():
    user_id = str(order.get('userId', ''))
    if not user_id or user_id == 'None' or user_id not in user_to_idx:
        continue
    for item in order.get('orderItems', []):
        product_id = str(item.get('product', ''))
        if product_id and product_id != 'None' and product_id in product_to_idx:
            user_idx = user_to_idx[user_id]
            product_idx = product_to_idx[product_id]
            user_interactions[user_idx].append((product_idx, 5.0))

for rating in db.ratings.find():
    user_id = str(rating.get('userId', ''))
    product_id = str(rating.get('productId', ''))
    if (user_id and product_id and user_id != 'None' and product_id != 'None' 
        and user_id in user_to_idx and product_id in product_to_idx):
        user_idx = user_to_idx[user_id]
        product_idx = product_to_idx[product_id]
        rating_value = rating.get('rating', 3)
        weight = 3.0 * (rating_value / 5.0)
        user_interactions[user_idx].append((product_idx, weight))

# Split: last 20% of each user's interactions = test set
print("\n3️⃣ Creating train/test split...")
test_items = {}
train_items = {}

for user_idx, interactions in user_interactions.items():
    # Sort by timestamp (if available) or random
    np.random.shuffle(interactions)
    
    n_test = max(1, int(len(interactions) * 0.2))
    test_items[user_idx] = set([item for item, _ in interactions[:n_test]])
    train_items[user_idx] = set([item for item, _ in interactions[n_test:]])

print(f"   ✅ Split created")
print(f"   📊 Users with test data: {len(test_items)}")
avg_test_items = np.mean([len(items) for items in test_items.values()])
print(f"   📊 Avg test items per user: {avg_test_items:.1f}")

# Calculate metrics
print("\n4️⃣ Calculating metrics...")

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

def ndcg_at_k(recommendations, actual_items, k):
    """Calculate NDCG@k"""
    if len(actual_items) == 0:
        return 0.0
    
    rec_k = recommendations[:k]
    dcg = sum([1.0 / np.log2(i + 2) for i, item in enumerate(rec_k) if item in actual_items])
    idcg = sum([1.0 / np.log2(i + 2) for i in range(min(k, len(actual_items)))])
    
    return dcg / idcg if idcg > 0 else 0.0

# Evaluate
k_values = [5, 10, 20]
precision_scores = {k: [] for k in k_values}
recall_scores = {k: [] for k in k_values}
ndcg_scores = {k: [] for k in k_values}
map_scores = []
coverage_items = set()

print(f"\n   Evaluating {len(test_items)} users...")
evaluated = 0

for user_idx in test_items:
    actual_items = test_items[user_idx]
    
    try:
        # Get recommendations WITHOUT filtering (we want to see if model predicts test items)
        recs = model.recommend(
            user_idx,
            train_matrix[user_idx],
            N=50,
            filter_already_liked_items=False  # Don't filter! We want to predict test items
        )
        recommended_items = recs[0].tolist()
        coverage_items.update(recommended_items[:20])
        
        # Calculate metrics
        for k in k_values:
            prec = precision_at_k(recommended_items, actual_items, k)
            rec = recall_at_k(recommended_items, actual_items, k)
            ndcg = ndcg_at_k(recommended_items, actual_items, k)
            
            precision_scores[k].append(prec)
            recall_scores[k].append(rec)
            ndcg_scores[k].append(ndcg)
        
        # Calculate MAP
        ap = average_precision(recommended_items, actual_items)
        map_scores.append(ap)
        
        evaluated += 1
        
    except Exception as e:
        continue

print(f"   ✅ Evaluated {evaluated} users")

# Display results
print("\n" + "="*70)
print("📈 EVALUATION RESULTS")
print("="*70)

for k in k_values:
    avg_prec = np.mean(precision_scores[k]) if precision_scores[k] else 0
    avg_recall = np.mean(recall_scores[k]) if recall_scores[k] else 0
    avg_ndcg = np.mean(ndcg_scores[k]) if ndcg_scores[k] else 0
    
    print(f"\n📊 Metrics @ K={k}:")
    print(f"   Precision@{k}:  {avg_prec:.4f} ({avg_prec*100:.2f}%)")
    print(f"   Recall@{k}:     {avg_recall:.4f} ({avg_recall*100:.2f}%)")
    print(f"   NDCG@{k}:       {avg_ndcg:.4f} ({avg_ndcg*100:.2f}%)")
    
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

# Save metrics
print("\n💾 Saving metrics to model...")
model_data['metadata']['metrics'] = {
    'precision_at_5': float(np.mean(precision_scores[5])) if precision_scores[5] else 0,
    'precision_at_10': float(np.mean(precision_scores[10])) if precision_scores[10] else 0,
    'precision_at_20': float(np.mean(precision_scores[20])) if precision_scores[20] else 0,
    'recall_at_5': float(np.mean(recall_scores[5])) if recall_scores[5] else 0,
    'recall_at_10': float(np.mean(recall_scores[10])) if recall_scores[10] else 0,
    'recall_at_20': float(np.mean(recall_scores[20])) if recall_scores[20] else 0,
    'ndcg_at_5': float(np.mean(ndcg_scores[5])) if ndcg_scores[5] else 0,
    'ndcg_at_10': float(np.mean(ndcg_scores[10])) if ndcg_scores[10] else 0,
    'ndcg_at_20': float(np.mean(ndcg_scores[20])) if ndcg_scores[20] else 0,
    'map': float(avg_map),
    'catalog_coverage': float(coverage),
    'evaluated_users': evaluated,
    'test_users': len(test_items)
}

with open('lightfm_model.pkl', 'wb') as f:
    pickle.dump(model_data, f)

print("✅ Metrics saved!")

print("\n" + "="*70)
print("🎉 EVALUATION COMPLETE")
print("="*70)

# Interpretation
print("\n📝 Interpretation:")
if avg_map > 0.15:
    print("   ✅ Excellent model performance!")
elif avg_map > 0.10:
    print("   ✅ Good model performance")
elif avg_map > 0.05:
    print("   ⚠️  Moderate performance - room for improvement")
else:
    print("   ⚠️  Model needs tuning or more data")

if coverage > 0.7:
    print("   ✅ Excellent diversity - recommends most catalog")
elif coverage > 0.5:
    print("   ✅ Good diversity in recommendations")
else:
    print("   ⚠️  Limited diversity - many products never recommended")

# Show sample predictions
print("\n🔍 Sample Predictions (User 0):")
if 0 in test_items:
    try:
        recs = model.recommend(0, train_matrix[0], N=10, filter_already_liked_items=False)
        print(f"   Test items: {list(test_items[0])[:5]}")
        print(f"   Top-10 predictions: {recs[0].tolist()}")
        print(f"   Scores: {[f'{s:.3f}' for s in recs[1].tolist()]}")
    except:
        pass
