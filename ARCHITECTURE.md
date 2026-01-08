# 🏗️ Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Apps                          │
│           (Web, Mobile, Other Services)                     │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP/REST
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                      │
│                       (app/main.py)                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │               API Routes Layer                       │  │
│  │              (app/api/routes.py)                     │  │
│  │  • POST /api/v1/recommend                           │  │
│  │  • GET  /api/v1/health                              │  │
│  │  • GET  /api/v1/model/info                          │  │
│  └───────────────────┬──────────────────────────────────┘  │
│                      │                                      │
│                      ▼                                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           Service Layer (Business Logic)             │  │
│  │         (app/lightfm_service.py)                     │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  LightFMRecommendationService                  │  │  │
│  │  │  ┌──────────────────────────────────────────┐  │  │  │
│  │  │  │  recommend()                             │  │  │  │
│  │  │  │    ├─ _model_recommendations()          │  │  │  │
│  │  │  │    ├─ _cold_start_recommendations()     │  │  │  │
│  │  │  │    └─ _fallback_recommendations()       │  │  │  │
│  │  │  └──────────────────────────────────────────┘  │  │  │
│  │  │  • Caching (Redis)                             │  │  │
│  │  │  • Quality Filtering                           │  │  │
│  │  │  • Diversity Constraints                       │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  └───────────────────┬──────────────────────────────────┘  │
│                      │                                      │
│                      ▼                                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Repository Layer (Data Access)               │  │
│  │            (app/repositories.py)                     │  │
│  │  • ProductRepository                                 │  │
│  │    ├─ find_by_id()                                   │  │
│  │    ├─ find_popular()                                 │  │
│  │    └─ find_by_category()                             │  │
│  │  • UserQuizRepository                                │  │
│  │    ├─ find_by_user()                                 │  │
│  │    └─ extract_preferred_categories()                 │  │
│  └───────────────────┬──────────────────────────────────┘  │
└────────────────────────┼────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
┌─────────────┐  ┌──────────────┐  ┌─────────────┐
│   MongoDB   │  │    Redis     │  │  LightFM    │
│             │  │   (Cache)    │  │   Model     │
│ • products  │  │              │  │   (.pkl)    │
│ • users     │  │ TTL: 1 hour  │  │             │
│ • ratings   │  │              │  │ Trained on  │
│ • orders    │  │              │  │ Colab       │
│ • quizzes   │  │              │  │             │
└─────────────┘  └──────────────┘  └─────────────┘
```

## Request Flow

### 1. Normal User (Model-based)

```
Client → API → Service.recommend()
              ├─ Check cache (Redis)
              ├─ Check user exists
              ├─ LightFM.predict()
              ├─ Filter & rank
              ├─ Apply diversity
              ├─ Cache result
              └─ Return recommendations
```

### 2. New User (Cold Start)

```
Client → API → Service.recommend()
              ├─ Check user not in model
              ├─ Query user quiz (Repository)
              ├─ Extract preferences
              ├─ Get popular in categories
              ├─ Pad with overall popular
              └─ Return recommendations
```

### 3. No Model (Fallback)

```
Client → API → Service.recommend()
              ├─ Model not loaded
              ├─ Get similar products (same category)
              │   OR
              ├─ Get popular products
              └─ Return recommendations
```

## Component Diagram

```
┌───────────────────────────────────────────────────────────┐
│                     Dependencies                          │
│                 (app/core/dependencies.py)                │
│  ┌─────────────────────────────────────────────────────┐ │
│  │  Singleton Pattern                                  │ │
│  │  • get_db() → MongoDB connection                    │ │
│  │  • get_redis() → Redis connection                   │ │
│  │  • get_lightfm_service() → Service instance         │ │
│  └─────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────┘
                          │
                          │ Provides
                          ▼
┌───────────────────────────────────────────────────────────┐
│                    Configuration                          │
│                  (app/core/config.py)                     │
│  • Settings (Pydantic)                                    │
│  • Environment variables                                  │
│  • Default values                                         │
└───────────────────────────────────────────────────────────┘
```

## Data Flow - Recommendation Strategy

```
                    recommend(user_id, ...)
                            │
                            ▼
                    ┌───────────────┐
                    │ Check Cache?  │
                    └───────┬───────┘
                            │
                   ┌────────┴────────┐
                   │                 │
                Yes│                 │No
                   ▼                 ▼
            Return cached    ┌──────────────┐
            recommendations  │ Model Ready? │
                            └──────┬───────┘
                                   │
                          ┌────────┴────────┐
                          │                 │
                      Yes │                 │ No
                          ▼                 ▼
                  ┌───────────────┐  ┌──────────────┐
                  │ User Exists?  │  │  Fallback    │
                  └───────┬───────┘  │  Strategy    │
                          │          └──────────────┘
                   ┌──────┴──────┐
                   │             │
               Yes │             │ No
                   ▼             ▼
           ┌──────────────┐  ┌──────────────┐
           │    Model     │  │  Cold Start  │
           │ Predictions  │  │   Strategy   │
           └──────────────┘  └──────────────┘
                   │             │
                   └──────┬──────┘
                          │
                          ▼
                  ┌──────────────┐
                  │   Filter &   │
                  │   Validate   │
                  └──────┬───────┘
                          │
                          ▼
                  ┌──────────────┐
                  │  Apply       │
                  │  Diversity   │
                  └──────┬───────┘
                          │
                          ▼
                  ┌──────────────┐
                  │ Cache Result │
                  └──────┬───────┘
                          │
                          ▼
                  Return recommendations
```

## Layer Responsibilities

### 1. **API Layer** (routes.py)

- ✅ Request validation (Pydantic)
- ✅ Response formatting
- ✅ HTTP error handling
- ✅ Documentation (OpenAPI)

### 2. **Service Layer** (lightfm_service.py)

- ✅ Business logic
- ✅ Recommendation strategies
- ✅ Quality filtering
- ✅ Diversity constraints
- ✅ Caching logic
- ✅ Error recovery (fallback)

### 3. **Repository Layer** (repositories.py)

- ✅ Database queries
- ✅ Data transformation
- ✅ Query optimization
- ✅ Data validation

### 4. **Configuration Layer** (config.py, dependencies.py)

- ✅ Settings management
- ✅ Dependency injection
- ✅ Resource lifecycle

## Design Patterns Used

### 1. **Repository Pattern**

```python
# Abstract data access
class ProductRepository:
    def find_by_id(self, id): ...
    def find_popular(self, ...): ...
```

### 2. **Singleton Pattern**

```python
# One instance per application
_lightfm_service = None

def get_lightfm_service():
    global _lightfm_service
    if _lightfm_service is None:
        _lightfm_service = LightFMRecommendationService(...)
    return _lightfm_service
```

### 3. **Strategy Pattern**

```python
# Different recommendation strategies
def recommend(...):
    if model_ready and user_exists:
        return _model_recommendations()
    elif model_ready:
        return _cold_start_recommendations()
    else:
        return _fallback_recommendations()
```

### 4. **Dependency Injection**

```python
# Dependencies injected via constructor
class LightFMRecommendationService:
    def __init__(self, db, redis_client):
        self.db = db
        self.redis_client = redis_client
```

## SOLID Principles Applied

### S - Single Responsibility

- ✅ Each class has one reason to change
- ✅ Service handles recommendations only
- ✅ Repository handles data access only

### O - Open/Closed

- ✅ Open for extension (add new strategies)
- ✅ Closed for modification (existing code stable)

### L - Liskov Substitution

- ✅ Repository interfaces consistent
- ✅ Can swap implementations easily

### I - Interface Segregation

- ✅ Small, focused interfaces
- ✅ No fat interfaces

### D - Dependency Inversion

- ✅ Depend on abstractions (repositories)
- ✅ Not on concrete implementations

## Benefits

### 🎯 **Maintainability**

- Clear separation of concerns
- Easy to locate bugs
- Easy to add features

### 🧪 **Testability**

- Can mock dependencies
- Unit test each layer
- Integration test entire flow

### 📈 **Scalability**

- Horizontal scaling (add servers)
- Caching layer for performance
- Async support (FastAPI)

### 🔒 **Reliability**

- Fallback strategies
- Error handling at each layer
- Graceful degradation

### 📚 **Understandability**

- Clear naming
- Documented code
- Logical structure
