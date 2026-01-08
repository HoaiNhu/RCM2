"""
Test LightFM training - minimal version để debug
"""
import numpy as np
from lightfm import LightFM
from lightfm.data import Dataset
import time

print("="*60)
print("🧪 TESTING LIGHTFM TRAINING")
print("="*60)

# Create minimal fake data
print("\n1️⃣ Creating minimal dataset...")
users = ['user1', 'user2', 'user3', 'user4', 'user5']
items = ['item1', 'item2', 'item3', 'item4', 'item5']
interactions = [
    ('user1', 'item1', 1.0),
    ('user1', 'item2', 1.0),
    ('user2', 'item2', 1.0),
    ('user2', 'item3', 1.0),
    ('user3', 'item1', 1.0),
    ('user3', 'item3', 1.0),
    ('user4', 'item2', 1.0),
    ('user4', 'item4', 1.0),
    ('user5', 'item3', 1.0),
    ('user5', 'item5', 1.0),
]

print(f"   Users: {len(users)}, Items: {len(items)}, Interactions: {len(interactions)}")

# Build dataset
print("\n2️⃣ Building LightFM dataset...")
dataset = Dataset()
dataset.fit(users=users, items=items)
(interactions_matrix, weights) = dataset.build_interactions(interactions)
print(f"   Matrix shape: {interactions_matrix.shape}")

# Create model
print("\n3️⃣ Creating LightFM model...")
model = LightFM(
    no_components=4,  # Very small
    loss='warp',
    learning_rate=0.05,
    random_state=42
)
print("   Model created ✓")

# Test training with 1 epoch
print("\n4️⃣ Testing training with 1 epoch...")
print("   This should take < 5 seconds...")
start = time.time()

try:
    model.fit(interactions_matrix, epochs=1, num_threads=1, verbose=True)
    elapsed = time.time() - start
    print(f"\n   ✅ SUCCESS! Took {elapsed:.2f} seconds")
except Exception as e:
    elapsed = time.time() - start
    print(f"\n   ❌ FAILED after {elapsed:.2f} seconds")
    print(f"   Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("🏁 TEST COMPLETE")
print("="*60)
