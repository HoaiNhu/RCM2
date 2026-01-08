# 📂 Project Structure

## Overview

Refactored project với **Clean Architecture** và **SOLID principles**.

```
RCM_System - Copy/
│
├── 📱 app/                          # Application code
│   ├── __init__.py
│   ├── main.py                      # FastAPI entry point
│   ├── lightfm_service.py          # Recommendation service (business logic)
│   ├── repositories.py             # Data access layer
│   │
│   ├── 🌐 api/                      # API layer
│   │   ├── __init__.py
│   │   └── routes.py               # API endpoints
│   │
│   └── ⚙️ core/                     # Core infrastructure
│       ├── __init__.py
│       ├── config.py               # Configuration settings
│       └── dependencies.py         # Dependency injection
│
├── 📚 Documentation/                # Project documentation
│   ├── README.md                   # Main documentation
│   ├── QUICKSTART.md              # Quick setup guide
│   ├── ARCHITECTURE.md            # Architecture diagrams
│   ├── TRAINING_GUIDE.md          # Model training guide
│   ├── API_EXAMPLES.md            # API usage examples
│   └── REFACTORING_SUMMARY.md     # Refactoring details
│
├── 🧪 Testing/                      # Testing resources
│   ├── RCM_System_API.postman_collection.json
│   ├── RCM_System_Implicit.postman_collection.json
│   ├── RCM_System_Local.postman_environment.json
│   └── RCM_System_Production.postman_environment.json
│
├── 🎓 Training/                     # Model training
│   └── train_lightfm_colab.ipynb   # Google Colab notebook
│
├── 📦 Configuration/                # Configuration files
│   ├── .env                        # Environment variables (gitignored)
│   ├── .env.example               # Environment template
│   ├── .gitignore                 # Git ignore rules
│   └── requirements.txt           # Python dependencies
│
├── 🚀 Deployment/                   # Deployment files
│   ├── Dockerfile                  # Docker image
│   ├── docker-compose.yml         # Docker compose (if exists)
│   └── start.sh                   # Startup script
│
├── 📊 Models/                       # Trained models
│   └── lightfm_model.pkl          # LightFM model (gitignored)
│
└── 🔧 Scripts/                      # Utility scripts
    └── run.py                      # Development server runner
```

## File Descriptions

### Core Application

#### `app/main.py`

FastAPI application entry point:

- Application setup
- Middleware configuration (CORS)
- Router registration
- Startup/shutdown events
- Background model initialization

#### `app/lightfm_service.py`

Recommendation service (business logic):

- LightFM model loading
- Recommendation strategies:
  - Model-based predictions
  - Cold start handling
  - Fallback recommendations
- Quality filtering
- Diversity constraints
- Caching logic
- Error handling

#### `app/repositories.py`

Data access layer:

- `ProductRepository`: Product queries
  - find_by_id()
  - find_popular()
  - find_by_category()
- `UserQuizRepository`: Quiz queries
  - find_by_user()
  - extract_preferred_categories()

#### `app/api/routes.py`

API endpoints:

- POST `/api/v1/recommend` - Get recommendations
- GET `/api/v1/health` - Health check
- GET `/api/v1/model/info` - Model information

#### `app/core/config.py`

Configuration management:

- Environment variables
- Settings with Pydantic
- Default values
- Cached singleton

#### `app/core/dependencies.py`

Dependency injection:

- MongoDB connection (singleton)
- Redis connection (singleton)
- LightFM service (singleton)
- Lazy loading

### Documentation

#### `README.md`

Comprehensive project documentation:

- Overview
- Architecture
- Quick start
- API documentation
- Configuration
- Deployment guide

#### `QUICKSTART.md`

Quick setup guide in Vietnamese:

- Installation steps
- Configuration
- Running server
- Testing endpoints

#### `ARCHITECTURE.md`

Architecture diagrams and patterns:

- System architecture
- Layer responsibilities
- Design patterns
- Data flow
- SOLID principles

#### `TRAINING_GUIDE.md`

Model training guide:

- Google Colab setup
- Training process
- Hyperparameter tuning
- Evaluation metrics
- Troubleshooting

#### `API_EXAMPLES.md`

API usage examples:

- Request/response examples
- Code examples (Python, JavaScript)
- Integration examples
- Best practices

#### `REFACTORING_SUMMARY.md`

Refactoring details:

- Before/after comparison
- Changes made
- Benefits
- Migration guide

### Configuration

#### `.env`

Environment variables (not in git):

```env
MONGODB_USERNAME=...
MONGODB_PASSWORD=...
MONGODB_DATABASE=...
MONGODB_CLUSTER=...
UPSTASH_REDIS_HOST=...
UPSTASH_REDIS_PORT=...
UPSTASH_REDIS_PASSWORD=...
```

#### `requirements.txt`

Python dependencies:

- Core: numpy, scipy, lightfm
- Web: fastapi, uvicorn, pydantic
- Database: pymongo, redis
- Utils: python-dotenv

#### `.gitignore`

Git ignore rules:

- Python bytecode
- Virtual environments
- Model files (\*.pkl)
- Environment files (.env)
- IDE settings

### Training

#### `train_lightfm_colab.ipynb`

Google Colab notebook:

- Data loading from MongoDB
- Feature engineering
- Model training
- Evaluation
- Model export

### Testing

#### Postman Collections

- `RCM_System_API.postman_collection.json`: API tests
- `RCM_System_Implicit.postman_collection.json`: Implicit feedback tests
- Environments for local/production testing

### Scripts

#### `run.py`

Development server runner:

```python
uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8004,
    reload=True
)
```

## Layers & Responsibilities

### 1. API Layer (`app/api/`)

- ✅ HTTP request handling
- ✅ Input validation (Pydantic)
- ✅ Response formatting
- ✅ Error handling
- ✅ Documentation (OpenAPI)

### 2. Service Layer (`app/lightfm_service.py`)

- ✅ Business logic
- ✅ Recommendation algorithms
- ✅ Quality filters
- ✅ Caching
- ✅ Fallback strategies

### 3. Repository Layer (`app/repositories.py`)

- ✅ Database queries
- ✅ Data transformation
- ✅ Query optimization

### 4. Infrastructure Layer (`app/core/`)

- ✅ Configuration management
- ✅ Dependency injection
- ✅ Connection pooling

## Design Principles

### ✅ Clean Architecture

- Separation of concerns
- Dependency inversion
- Independent layers

### ✅ SOLID Principles

- **S**ingle Responsibility
- **O**pen/Closed
- **L**iskov Substitution
- **I**nterface Segregation
- **D**ependency Inversion

### ✅ DRY (Don't Repeat Yourself)

- Reusable repository methods
- Shared utilities
- Configuration management

### ✅ YAGNI (You Aren't Gonna Need It)

- Removed unused models
- Minimal dependencies
- Focus on LightFM only

## Development Workflow

### 1. Local Development

```bash
# Setup
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your values

# Run
python run.py
```

### 2. Training Model

```bash
# Upload train_lightfm_colab.ipynb to Colab
# Run all cells
# Download lightfm_model.pkl
# Copy to project root
```

### 3. Testing

```bash
# Manual testing
curl http://localhost:8004/api/v1/health

# Postman
# Import collections and test

# Automated (if tests exist)
pytest tests/
```

### 4. Deployment

```bash
# Docker
docker build -t rcm-system .
docker run -p 8004:8004 --env-file .env rcm-system

# Direct
uvicorn app.main:app --host 0.0.0.0 --port 8004
```

## File Size Estimates

| Component     | Size     | Note                  |
| ------------- | -------- | --------------------- |
| Source code   | ~50KB    | Clean, minimal        |
| Dependencies  | ~200MB   | NumPy, SciPy, LightFM |
| Model file    | ~10-50MB | Depends on data size  |
| Documentation | ~100KB   | Comprehensive docs    |

## Key Metrics

- **Total files**: ~15 core files (down from 30+)
- **Lines of code**: ~1500 (down from 3000+)
- **Dependencies**: 8 core packages (down from 15+)
- **Test coverage**: Postman collections provided

## Migration Path (Old → New)

```
Old Structure                    New Structure
├── app/                         ├── app/
│   ├── models.py (unused)  ❌       ├── main.py ✅
│   ├── recommender_*.py (4) ❌      ├── lightfm_service.py ✅
│   ├── utils.py (unused)    ❌      ├── repositories.py ✅
│   ├── business_rules.py    ❌      ├── api/
│   ├── repositories/ (empty) ❌     │   └── routes.py ✅
│   ├── services/ (empty)    ❌      └── core/
│   └── schemas/ (empty)     ❌          ├── config.py ✅
├── test_*.py (5 files)      ❌          └── dependencies.py ✅
├── analyze_*.py (3 files)   ❌
├── check_*.py (4 files)     ❌
└── *.md (15 docs)           ❌  └── *.md (6 focused docs) ✅
```

## Next Steps for Improvement

1. **Testing**

   - Add unit tests
   - Add integration tests
   - Add E2E tests

2. **Monitoring**

   - Add structured logging
   - Add metrics (Prometheus)
   - Add tracing (OpenTelemetry)

3. **Performance**

   - Add connection pooling
   - Add request batching
   - Add response compression

4. **Security**

   - Add API authentication
   - Add rate limiting
   - Add input sanitization

5. **CI/CD**
   - Add GitHub Actions
   - Add automated testing
   - Add deployment pipeline

---

**Project Structure Last Updated**: 2024-01-08
