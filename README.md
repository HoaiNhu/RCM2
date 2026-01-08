# RCM System - LightFM Recommendation Engine 🚀

Production-ready recommendation system using **LightFM** hybrid collaborative filtering.

## 📋 Overview

This system provides personalized product recommendations using LightFM, a hybrid recommendation algorithm that combines:

- **Collaborative Filtering**: Learning from user-product interactions
- **Content-Based Filtering**: Using user and item features (rank, location, category, tags)
- **Cold Start Handling**: Smart recommendations for new users via quiz responses
- **Fallback Strategy**: Graceful degradation when model unavailable

## 🏗️ Architecture

```
app/
├── main.py                  # FastAPI application entry point
├── lightfm_service.py      # LightFM recommendation service (core logic)
├── repositories.py         # Data access layer (MongoDB)
├── api/
│   ├── __init__.py
│   └── routes.py          # API endpoints
└── core/
    ├── config.py          # Configuration settings
    └── dependencies.py    # Dependency injection
```

### Clean Architecture Principles

- ✅ **Separation of Concerns**: Service → Repository → Database
- ✅ **Dependency Injection**: Singleton pattern for DB, Redis, Service
- ✅ **Repository Pattern**: Abstracted data access
- ✅ **Configuration Management**: Environment-based settings

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file:

```env
# MongoDB
MONGODB_USERNAME=your_username
MONGODB_PASSWORD=your_password
MONGODB_DATABASE=your_database
MONGODB_CLUSTER=your_cluster.mongodb.net

# Redis (Optional - for caching)
UPSTASH_REDIS_HOST=your_redis_host
UPSTASH_REDIS_PORT=6379
UPSTASH_REDIS_PASSWORD=your_redis_password
```

### 3. Train Model on Google Colab

Use the provided Colab notebook: `train_lightfm_colab.ipynb`

1. Upload notebook to Google Colab
2. Run all cells to train model
3. Download `lightfm_model.pkl`
4. Place in project root directory

### 4. Run Server

```bash
# Using run.py
python run.py

# Or using uvicorn directly
uvicorn app.main:app --host 0.0.0.0 --port 8004 --reload
```

Server will start at: http://localhost:8004

## 📚 API Endpoints

### Health Check

```http
GET /api/v1/health
```

### Get Recommendations

```http
POST /api/v1/recommend
Content-Type: application/json

{
  "user_id": "string",
  "current_product_id": "string",  // optional
  "n_items": 5,
  "filter_categories": []  // optional
}
```

Response:

```json
{
  "user_id": "...",
  "recommendations": ["product_id_1", "product_id_2", ...],
  "source": "model",  // or "cold_start" or "fallback"
  "count": 5
}
```

### Model Information

```http
GET /api/v1/model/info
```

## 🎯 Recommendation Strategies

### 1. Model-Based (Existing Users)

- Uses LightFM predictions with user/item features
- Quality filtering (min rating: 2.0)
- Diversity constraint (max 2 products per category)
- Redis caching (1 hour TTL)

### 2. Cold Start (New Users)

- Extract preferences from quiz responses
- Get popular products from preferred categories
- Fallback to overall popular products

### 3. Fallback (No Model)

- Similar products (same category)
- Popular products by rating

## 🔧 Configuration

Edit `app/core/config.py` for advanced settings:

```python
# Recommendation settings
DEFAULT_N_ITEMS = 5           # Default recommendations count
MAX_RECOMMENDATIONS = 20      # Maximum allowed
MIN_RATING_THRESHOLD = 2.0    # Quality filter
MAX_PRODUCTS_PER_CATEGORY = 2 # Diversity constraint

# Cache settings
CACHE_TTL = 3600  # 1 hour
```

## 📦 Project Structure Benefits

### Before (Old Structure)

❌ Multiple unused models (CF, NMF, ContentBased, etc.)  
❌ Scattered business logic  
❌ Duplicate code in multiple files  
❌ Hard to test and maintain

### After (New Structure)

✅ **Single model (LightFM)** - focused and optimized  
✅ **Repository Pattern** - clean data access  
✅ **Service Layer** - business logic centralized  
✅ **Dependency Injection** - testable and flexible  
✅ **Configuration Management** - environment-based settings

## 🧪 Testing

Test the API with provided Postman collection:

- `RCM_System_API.postman_collection.json`

Or use curl:

```bash
# Health check
curl http://localhost:8004/api/v1/health

# Get recommendations
curl -X POST http://localhost:8004/api/v1/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "your_user_id",
    "n_items": 5
  }'
```

## 📊 Model Training

For best results with limited data:

1. **Feature Engineering**:

   - User features: rank, location
   - Item features: category, tags, avgRating

2. **LightFM Hyperparameters**:

   - Use WARP loss for implicit feedback
   - Increase epochs for small datasets
   - Tune learning rate and regularization

3. **Data Augmentation**:
   - Include implicit signals (views, searches)
   - Weight by interaction type

See `train_lightfm_colab.ipynb` for details.

## 🐛 Troubleshooting

### Model not loading?

- Check if `lightfm_model.pkl` exists in project root
- Verify file was downloaded completely from Colab
- Check server logs for error details

### No recommendations?

- System uses fallback strategy (popular products)
- Check MongoDB connection in `/api/v1/health`

### Poor recommendation quality?

- Retrain model with more data
- Adjust feature weights in training
- Tune MIN_RATING_THRESHOLD in config

## 📝 Development Guide

### Adding New Features

1. **Add feature to training** (`train_lightfm_colab.ipynb`)
2. **Update config** (`app/core/config.py`)
3. **Modify service** if needed (`app/lightfm_service.py`)

### Adding New Endpoints

1. Define models in `app/api/routes.py`
2. Add endpoint function
3. Update API documentation

### Testing

```bash
# Install dev dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/
```

## 🚢 Production Deployment

1. **Environment Variables**: Use production values
2. **CORS**: Configure allowed origins in `main.py`
3. **Redis**: Enable caching for performance
4. **Monitoring**: Add logging and metrics
5. **Docker**: Use provided `Dockerfile`

```bash
# Build Docker image
docker build -t rcm-system .

# Run container
docker run -p 8004:8004 --env-file .env rcm-system
```

## 📄 License

MIT License

## 👥 Authors

- Your Team

## 🙏 Acknowledgments

- [LightFM](https://github.com/lyst/lightfm) - Hybrid recommendation algorithm
- FastAPI - Modern web framework
- MongoDB - Database
- Redis - Caching layer
