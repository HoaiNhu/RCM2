"""Test recommendation diversity"""
import requests
import json

BASE_URL = "http://localhost:8004"

# Clear cache
requests.delete(f"{BASE_URL}/debug/cache")

# Test products
products = [
    "694ce424555d0357169c2d5e",
    "694ce2e0c26aa85eb5ff0fc1",
    "6720c58de4c6b488f7a22d03",
    "67765db11f858633ea5ba243"
]

print("\n=== Testing Recommendation Diversity ===\n")

results = []
for i, pid in enumerate(products, 1):
    response = requests.post(
        f"{BASE_URL}/recommend",
        json={"user_id": "test_user", "product_id": pid, "n_items": 5}
    )
    data = response.json()
    recs = data['recommendations']
    results.append(set(recs))
    
    print(f"Product {i} ({pid[:8]}...):")
    print(f"  Recommendations: {recs}")
    print(f"  Source: {data['source']}\n")

# Calculate overlaps
print("=== Overlap Analysis ===\n")
for i in range(len(products)):
    for j in range(i+1, len(products)):
        overlap = len(results[i] & results[j])
        print(f"Product {i+1} ∩ Product {j+1}: {overlap}/5 common")

# Test consistency
print("\n=== Testing Consistency ===\n")
requests.delete(f"{BASE_URL}/debug/cache")
response2 = requests.post(
    f"{BASE_URL}/recommend",
    json={"user_id": "test_user", "product_id": products[0], "n_items": 5}
)
recs2 = set(response2.json()['recommendations'])
consistency = len(results[0] & recs2)
print(f"Product 1 (2nd call): {consistency}/5 same as 1st call")
print(f"✅ PASS" if consistency == 5 else "❌ FAIL")
