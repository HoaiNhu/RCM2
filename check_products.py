"""Check product structure in MongoDB"""
import sys
import os
from pymongo import MongoClient
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app'))
from core.config import get_settings

load_dotenv()

settings = get_settings()
client = MongoClient(settings.mongodb_uri)
db = client[settings.MONGODB_DATABASE]

# Get one sample product
product = db.products.find_one()

print("Sample Product Structure:")
print("="*60)
for key, value in product.items():
    print(f"{key}: {type(value).__name__} = {str(value)[:100]}")

print("\n" + "="*60)
print(f"Total products: {db.products.count_documents({})}")

# Check fields availability
fields_check = {
    'name': db.products.count_documents({'name': {'$exists': True, '$ne': None, '$ne': ''}}),
    'description': db.products.count_documents({'description': {'$exists': True, '$ne': None, '$ne': ''}}),
    'category': db.products.count_documents({'category': {'$exists': True, '$ne': None}}),
    'tags': db.products.count_documents({'tags': {'$exists': True, '$ne': []}}),
    'price': db.products.count_documents({'price': {'$exists': True, '$ne': None}}),
    'averageRating': db.products.count_documents({'averageRating': {'$exists': True, '$ne': None}}),
}

print("\nField Availability:")
print("="*60)
for field, count in fields_check.items():
    print(f"{field}: {count} products")

client.close()
