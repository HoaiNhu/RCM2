"""
Train Content-Based Filtering model
"""
import sys
import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add app directory to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app'))
from content_based_service import ContentBasedRecommender
from core.config import get_settings

# Load environment variables
load_dotenv()

def train_content_based_model():
    """Train and save content-based model"""
    
    print("\n" + "="*60)
    print("🚀 TRAINING CONTENT-BASED FILTERING MODEL")
    print("="*60 + "\n")
    
    # Get settings
    settings = get_settings()
    
    # Connect to MongoDB
    print("📡 Connecting to MongoDB...")
    client = MongoClient(settings.mongodb_uri)
    db = client[settings.MONGODB_DATABASE]
    
    # Fetch all products
    print("📦 Fetching products from database...")
    products = list(db.products.find({}))
    print(f"   Found {len(products)} products")
    
    if not products:
        print("❌ No products found in database!")
        return
    
    # Show sample product structure
    print("\n📋 Sample Product Structure:")
    sample = products[0]
    print(f"   Keys: {list(sample.keys())}")
    if 'name' in sample:
        print(f"   Name example: {sample.get('name', 'N/A')}")
    if 'category' in sample:
        print(f"   Category: {sample.get('category', 'N/A')}")
    print()
    
    # Initialize and train model
    model = ContentBasedRecommender()
    model.fit(products)
    
    # Save model
    model_path = 'content_based_model.pkl'
    model.save(model_path)
    
    # Test model
    print("\n" + "="*60)
    print("🧪 TESTING MODEL")
    print("="*60 + "\n")
    
    # Get a random product
    test_product = products[0]
    test_id = str(test_product['_id'])
    test_name = test_product.get('name', 'Unknown')
    
    print(f"Test Product: {test_name} (ID: {test_id})")
    print("\nSimilar Products:")
    
    similar_ids = model.get_similar_products(test_id, n_items=5)
    
    for i, pid in enumerate(similar_ids, 1):
        # Find product name
        prod = next((p for p in products if str(p['_id']) == pid), None)
        if prod:
            similarity = model.get_similarity_score(test_id, pid)
            print(f"  {i}. {prod.get('name', 'Unknown')} (similarity: {similarity:.3f})")
    
    print("\n" + "="*60)
    print("✅ TRAINING COMPLETED!")
    print("="*60)
    print(f"\nModel saved to: {model_path}")
    print(f"Model size: {os.path.getsize(model_path) / 1024:.1f} KB")
    
    client.close()


if __name__ == '__main__':
    try:
        train_content_based_model()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
