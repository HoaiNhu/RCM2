"""
Test Recommendation System with Various Cases
"""
import requests
import json
from pymongo import MongoClient
from app.core.config import get_settings

BASE_URL = "http://localhost:8004/api/v1"

print("="*70)
print("🧪 TESTING RECOMMENDATION SYSTEM - MULTIPLE CASES")
print("="*70)

# Get some real user IDs from database
settings = get_settings()
client = MongoClient(settings.mongodb_uri)
db = client[settings.MONGODB_DATABASE]

# Collect user data
print("\n📊 Collecting test users from database...")
users_with_orders = list(db.orders.aggregate([
    {"$group": {"_id": "$userId", "order_count": {"$sum": 1}}},
    {"$sort": {"order_count": -1}},
    {"$limit": 10}
]))

users_with_ratings = list(db.ratings.aggregate([
    {"$group": {"_id": "$userId", "rating_count": {"$sum": 1}}},
    {"$sort": {"rating_count": -1}},
    {"$limit": 10}
]))

print(f"   ✅ Found {len(users_with_orders)} users with orders")
print(f"   ✅ Found {len(users_with_ratings)} users with ratings")

# Test Cases
test_cases = []

# Case 1: User with many interactions
if users_with_orders:
    test_cases.append({
        "name": "👤 User với nhiều đơn hàng",
        "user_id": str(users_with_orders[0]["_id"]),
        "n_items": 10,
        "info": f"Order count: {users_with_orders[0]['order_count']}"
    })

# Case 2: User with fewer interactions
if len(users_with_orders) > 5:
    test_cases.append({
        "name": "👤 User với ít đơn hàng",
        "user_id": str(users_with_orders[5]["_id"]),
        "n_items": 10,
        "info": f"Order count: {users_with_orders[5]['order_count']}"
    })

# Case 3: User with ratings
if users_with_ratings:
    test_cases.append({
        "name": "⭐ User có nhiều ratings",
        "user_id": str(users_with_ratings[0]["_id"]),
        "n_items": 10,
        "info": f"Rating count: {users_with_ratings[0]['rating_count']}"
    })

# Case 4: New user (cold start)
test_cases.append({
    "name": "🆕 User mới (Cold Start)",
    "user_id": "000000000000000000000000",  # Non-existent user
    "n_items": 10,
    "info": "No interactions"
})

# Case 5: Request many items
if users_with_orders:
    test_cases.append({
        "name": "📦 Request nhiều items (N=30)",
        "user_id": str(users_with_orders[0]["_id"]),
        "n_items": 30,
        "info": "Testing large batch"
    })

# Case 6: Request few items
if users_with_orders:
    test_cases.append({
        "name": "📦 Request ít items (N=3)",
        "user_id": str(users_with_orders[0]["_id"]),
        "n_items": 3,
        "info": "Testing small batch"
    })

print(f"\n✅ Prepared {len(test_cases)} test cases\n")

# Run tests
results = []

for i, case in enumerate(test_cases, 1):
    print("="*70)
    print(f"TEST {i}/{len(test_cases)}: {case['name']}")
    print(f"Info: {case['info']}")
    print("-"*70)
    
    try:
        # Test main recommendation endpoint
        payload = {
            "user_id": case["user_id"],
            "n_items": case["n_items"]
        }
        
        response = requests.post(
            f"{BASE_URL}/recommend",
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            recs = data.get("recommendations", [])
            method = data.get("method", "unknown")
            
            print(f"✅ Status: SUCCESS")
            print(f"📊 Method: {method}")
            print(f"📦 Items returned: {len(recs)}")
            print(f"🎯 Top 5 recommendations: {recs[:5]}")
            
            # Get product names
            if recs:
                from bson import ObjectId
                try:
                    product_ids = [ObjectId(r) for r in recs[:5] if ObjectId.is_valid(r)]
                    products = list(db.products.find(
                        {"_id": {"$in": product_ids}},
                        {"name": 1}
                    ).limit(5))
                except Exception as e:
                    products = []
                
                if products:
                    print(f"📝 Product names:")
                    for p in products:
                        print(f"   - {p.get('name', 'Unknown')}")
            
            results.append({
                "case": case["name"],
                "status": "SUCCESS",
                "method": method,
                "count": len(recs)
            })
        else:
            print(f"❌ Status: FAILED")
            print(f"📛 Error: {response.status_code} - {response.text}")
            results.append({
                "case": case["name"],
                "status": "FAILED",
                "error": response.text
            })
    
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        results.append({
            "case": case["name"],
            "status": "EXCEPTION",
            "error": str(e)
        })
    
    print()

# Test additional endpoints
print("="*70)
print("🔍 TESTING ADDITIONAL ENDPOINTS")
print("="*70)

# Test 7: Popular products
print("\n📊 TEST: Popular Products")
print("-"*70)
try:
    response = requests.post(
        f"{BASE_URL}/recommend/popular",
        json={"n_items": 10},
        timeout=10
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status: SUCCESS")
        print(f"📦 Popular items: {len(data.get('recommendations', []))}")
        print(f"🎯 Top 5: {data.get('recommendations', [])[:5]}")
        results.append({"case": "Popular Products", "status": "SUCCESS"})
    else:
        print(f"❌ Status: FAILED - {response.status_code}")
        results.append({"case": "Popular Products", "status": "FAILED"})
except Exception as e:
    print(f"❌ Exception: {str(e)}")
    results.append({"case": "Popular Products", "status": "EXCEPTION"})

# Test 8: Quiz recommendations
print("\n🎯 TEST: Quiz-based Recommendations")
print("-"*70)

# Get a real quiz from database
quiz = db.user_quizzes.find_one()
if quiz:
    try:
        payload = {
            "user_id": str(quiz.get("userId", "000000000000000000000000")),
            "n_items": 10,
            "use_quiz": True
        }
        
        response = requests.post(
            f"{BASE_URL}/recommend/quiz",
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: SUCCESS")
            print(f"📊 Method: {data.get('method', 'unknown')}")
            print(f"📦 Items returned: {len(data.get('recommendations', []))}")
            print(f"🎯 Top 5: {data.get('recommendations', [])[:5]}")
            results.append({"case": "Quiz Recommendations", "status": "SUCCESS"})
        else:
            print(f"❌ Status: FAILED - {response.status_code}")
            results.append({"case": "Quiz Recommendations", "status": "FAILED"})
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        results.append({"case": "Quiz Recommendations", "status": "EXCEPTION"})
else:
    print("⚠️ No quiz data found in database")
    results.append({"case": "Quiz Recommendations", "status": "SKIPPED"})

# Test 9: Health check
print("\n💚 TEST: Health Check")
print("-"*70)
try:
    response = requests.get(f"{BASE_URL}/health", timeout=5)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status: {data.get('status')}")
        print(f"🗄️  Database: {data.get('database')}")
        print(f"📮 Redis: {data.get('redis')}")
        print(f"🤖 Model: {data.get('model')}")
        results.append({"case": "Health Check", "status": "SUCCESS"})
    else:
        print(f"❌ Status: FAILED - {response.status_code}")
        results.append({"case": "Health Check", "status": "FAILED"})
except Exception as e:
    print(f"❌ Exception: {str(e)}")
    results.append({"case": "Health Check", "status": "EXCEPTION"})

# Test 10: Model info
print("\n📊 TEST: Model Information")
print("-"*70)
try:
    response = requests.get(f"{BASE_URL}/model/info", timeout=5)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status: SUCCESS")
        print(f"🤖 Model type: {data.get('model_type')}")
        print(f"👥 Users: {data.get('n_users')}")
        print(f"📦 Products: {data.get('n_products')}")
        print(f"📊 Interactions: {data.get('n_interactions')}")
        print(f"📅 Trained: {data.get('trained_at')}")
        
        if 'metrics' in data:
            metrics = data['metrics']
            print(f"\n📈 Performance Metrics:")
            print(f"   Precision@10: {metrics.get('precision_at_10', 0)*100:.2f}%")
            print(f"   Recall@10: {metrics.get('recall_at_10', 0)*100:.2f}%")
            print(f"   MAP: {metrics.get('map', 0)*100:.2f}%")
        
        results.append({"case": "Model Info", "status": "SUCCESS"})
    else:
        print(f"❌ Status: FAILED - {response.status_code}")
        results.append({"case": "Model Info", "status": "FAILED"})
except Exception as e:
    print(f"❌ Exception: {str(e)}")
    results.append({"case": "Model Info", "status": "EXCEPTION"})

# Summary
print("\n" + "="*70)
print("📊 TEST SUMMARY")
print("="*70)

success_count = sum(1 for r in results if r.get("status") == "SUCCESS")
failed_count = sum(1 for r in results if r.get("status") == "FAILED")
exception_count = sum(1 for r in results if r.get("status") == "EXCEPTION")
skipped_count = sum(1 for r in results if r.get("status") == "SKIPPED")

print(f"\nTotal Tests: {len(results)}")
print(f"✅ Success: {success_count}")
print(f"❌ Failed: {failed_count}")
print(f"⚠️  Exception: {exception_count}")
print(f"⏭️  Skipped: {skipped_count}")

if success_count == len(results):
    print("\n🎉 ALL TESTS PASSED!")
elif success_count > len(results) * 0.8:
    print("\n✅ MOST TESTS PASSED - System is functional")
elif success_count > len(results) * 0.5:
    print("\n⚠️  SOME TESTS FAILED - Check logs")
else:
    print("\n❌ MANY TESTS FAILED - System needs attention")

print("\n" + "="*70)
print("🏁 TESTING COMPLETE")
print("="*70)
