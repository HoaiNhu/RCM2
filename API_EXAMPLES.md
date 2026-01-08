# 📡 API Usage Examples

## Base URL

```
Local: http://localhost:8004
Production: https://your-domain.com
```

## Authentication

Currently no authentication required. Add in production:

```python
# Example: Add API key header
headers = {
    "X-API-Key": "your-api-key"
}
```

---

## 1. Health Check

Check system status (MongoDB, Redis, Model).

### Request

```bash
curl -X GET http://localhost:8004/api/v1/health
```

### Response

```json
{
  "status": "healthy",
  "mongodb": "connected",
  "redis": "connected",
  "model": "ready"
}
```

### Status Values

| Component | Values                         |
| --------- | ------------------------------ |
| status    | `healthy`                      |
| mongodb   | `connected` / `disconnected`   |
| redis     | `connected` / `not_configured` |
| model     | `ready` / `not_loaded`         |

---

## 2. Get Recommendations

Get personalized recommendations for a user.

### Request

```bash
curl -X POST http://localhost:8004/api/v1/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "6789abcdef123456",
    "n_items": 5
  }'
```

### With Optional Parameters

```bash
curl -X POST http://localhost:8004/api/v1/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "6789abcdef123456",
    "current_product_id": "abc123def456",
    "n_items": 10,
    "filter_categories": ["cat1", "cat2"]
  }'
```

### Request Body

| Field                | Type    | Required | Default | Description                      |
| -------------------- | ------- | -------- | ------- | -------------------------------- |
| `user_id`            | string  | ✅ Yes   | -       | User ID                          |
| `current_product_id` | string  | No       | null    | Exclude this product             |
| `n_items`            | integer | No       | 5       | Number of recommendations (1-20) |
| `filter_categories`  | array   | No       | null    | Filter by category IDs           |

### Response

```json
{
  "user_id": "6789abcdef123456",
  "recommendations": [
    "prod1_id",
    "prod2_id",
    "prod3_id",
    "prod4_id",
    "prod5_id"
  ],
  "source": "model",
  "count": 5
}
```

### Response Fields

| Field             | Type    | Description               |
| ----------------- | ------- | ------------------------- |
| `user_id`         | string  | User ID from request      |
| `recommendations` | array   | List of product IDs       |
| `source`          | string  | Recommendation source     |
| `count`           | integer | Number of recommendations |

### Source Types

| Source       | Description                         |
| ------------ | ----------------------------------- |
| `model`      | LightFM predictions (existing user) |
| `cold_start` | Quiz-based + popular (new user)     |
| `fallback`   | Similar/popular products (no model) |

---

## 3. Model Information

Get details about the loaded LightFM model.

### Request

```bash
curl -X GET http://localhost:8004/api/v1/model/info
```

### Response (Model Ready)

```json
{
  "status": "ready",
  "n_users": 1250,
  "n_products": 450,
  "trained_at": "2024-01-08 10:30:00",
  "metrics": {
    "precision_at_10": 0.3542,
    "recall_at_10": 0.2891,
    "auc_score": 0.8723
  },
  "n_interactions": 3500,
  "n_user_features": 3,
  "n_item_features": 4
}
```

### Response (Model Not Loaded)

```json
{
  "status": "not_loaded",
  "message": "Model not found. Train on Google Colab and copy lightfm_model.pkl here."
}
```

---

## Error Responses

### 400 Bad Request

Invalid parameters:

```json
{
  "detail": "n_items must be between 1 and 20"
}
```

### 404 Not Found

Resource not found:

```json
{
  "detail": "Product not found"
}
```

### 500 Internal Server Error

Server error:

```json
{
  "detail": "Error generating recommendations: Connection timeout"
}
```

---

## Usage Examples by Language

### Python

```python
import requests

# Get recommendations
response = requests.post(
    "http://localhost:8004/api/v1/recommend",
    json={
        "user_id": "6789abcdef123456",
        "n_items": 5
    }
)

data = response.json()
recommendations = data["recommendations"]
print(f"Recommendations: {recommendations}")
print(f"Source: {data['source']}")
```

### JavaScript (Fetch)

```javascript
// Get recommendations
const response = await fetch("http://localhost:8004/api/v1/recommend", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    user_id: "6789abcdef123456",
    n_items: 5,
  }),
});

const data = await response.json();
console.log("Recommendations:", data.recommendations);
console.log("Source:", data.source);
```

### JavaScript (Axios)

```javascript
import axios from "axios";

// Get recommendations
const { data } = await axios.post("http://localhost:8004/api/v1/recommend", {
  user_id: "6789abcdef123456",
  n_items: 5,
});

console.log("Recommendations:", data.recommendations);
console.log("Source:", data.source);
```

### cURL (Detailed)

```bash
# Health check
curl -v http://localhost:8004/api/v1/health

# Recommendations with all options
curl -X POST http://localhost:8004/api/v1/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "6789abcdef123456",
    "current_product_id": "abc123",
    "n_items": 10,
    "filter_categories": ["cat1", "cat2"]
  }'

# Model info
curl http://localhost:8004/api/v1/model/info

# With authentication (if enabled)
curl -X POST http://localhost:8004/api/v1/recommend \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{"user_id": "123", "n_items": 5}'
```

---

## Integration Examples

### React Component

```jsx
import { useState, useEffect } from "react";

function ProductRecommendations({ userId }) {
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchRecommendations = async () => {
      try {
        const response = await fetch("http://localhost:8004/api/v1/recommend", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ user_id: userId, n_items: 5 }),
        });

        const data = await response.json();
        setRecommendations(data.recommendations);
      } catch (error) {
        console.error("Error fetching recommendations:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchRecommendations();
  }, [userId]);

  if (loading) return <div>Loading recommendations...</div>;

  return (
    <div>
      <h2>Recommended for You</h2>
      <ul>
        {recommendations.map((productId) => (
          <li key={productId}>
            <Product id={productId} />
          </li>
        ))}
      </ul>
    </div>
  );
}
```

### Express.js Middleware

```javascript
const axios = require("axios");

// Middleware to add recommendations to response
async function addRecommendations(req, res, next) {
  try {
    const userId = req.user?.id;

    if (!userId) {
      req.recommendations = [];
      return next();
    }

    const { data } = await axios.post(
      "http://localhost:8004/api/v1/recommend",
      { user_id: userId, n_items: 5 }
    );

    req.recommendations = data.recommendations;
    next();
  } catch (error) {
    console.error("Failed to fetch recommendations:", error);
    req.recommendations = [];
    next();
  }
}

// Usage
app.get("/products", addRecommendations, (req, res) => {
  res.json({
    products: getAllProducts(),
    recommendations: req.recommendations,
  });
});
```

### Flask Integration

```python
from flask import Flask, jsonify, request
import requests

app = Flask(__name__)
RCM_API = "http://localhost:8004/api/v1"

@app.route('/user/<user_id>/recommendations')
def get_user_recommendations(user_id):
    try:
        response = requests.post(
            f"{RCM_API}/recommend",
            json={"user_id": user_id, "n_items": 5}
        )

        if response.status_code == 200:
            data = response.json()
            return jsonify({
                "success": True,
                "recommendations": data["recommendations"],
                "source": data["source"]
            })
        else:
            return jsonify({
                "success": False,
                "error": "Failed to get recommendations"
            }), 500

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500
```

---

## Best Practices

### 1. Caching Client-Side

```javascript
// Cache recommendations for 5 minutes
const CACHE_TTL = 5 * 60 * 1000;
const cache = new Map();

async function getRecommendations(userId) {
  const cached = cache.get(userId);

  if (cached && Date.now() - cached.timestamp < CACHE_TTL) {
    return cached.data;
  }

  const response = await fetch(...);
  const data = await response.json();

  cache.set(userId, {
    data,
    timestamp: Date.now()
  });

  return data;
}
```

### 2. Error Handling

```javascript
async function getRecommendations(userId) {
  try {
    const response = await fetch("http://localhost:8004/api/v1/recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: userId, n_items: 5 }),
      timeout: 5000, // 5 second timeout
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    console.error("Failed to fetch recommendations:", error);

    // Return fallback recommendations
    return {
      user_id: userId,
      recommendations: await getPopularProducts(),
      source: "client_fallback",
      count: 5,
    };
  }
}
```

### 3. Retry Logic

```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def create_session():
    session = requests.Session()

    # Retry strategy
    retry = Retry(
        total=3,
        backoff_factor=0.3,
        status_forcelist=[500, 502, 503, 504]
    )

    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)

    return session

# Usage
session = create_session()
response = session.post(
    'http://localhost:8004/api/v1/recommend',
    json={'user_id': '123', 'n_items': 5}
)
```

---

## Rate Limiting (Future)

When implementing rate limiting:

```python
# Example rate limit headers
{
  "X-RateLimit-Limit": "100",      # Max requests per window
  "X-RateLimit-Remaining": "95",   # Remaining in current window
  "X-RateLimit-Reset": "1609459200" # Reset timestamp
}
```

---

## Monitoring & Logging

### Log Important Events

```javascript
// Log recommendation requests
console.log("Recommendation request:", {
  userId: userId,
  timestamp: new Date().toISOString(),
  source: data.source,
  count: data.count,
});

// Send to analytics
analytics.track("Recommendations Shown", {
  userId: userId,
  source: data.source,
  productIds: data.recommendations,
});
```

---

## Testing

### Postman Collection

Import `RCM_System_API.postman_collection.json` to test all endpoints.

### Automated Tests

```python
import pytest
import requests

BASE_URL = "http://localhost:8004/api/v1"

def test_health_check():
    response = requests.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_get_recommendations():
    response = requests.post(
        f"{BASE_URL}/recommend",
        json={"user_id": "test_user", "n_items": 5}
    )
    assert response.status_code == 200
    data = response.json()
    assert "recommendations" in data
    assert len(data["recommendations"]) <= 5
    assert data["source"] in ["model", "cold_start", "fallback"]
```

---

For more details, see [API Documentation](http://localhost:8004/docs) (Swagger UI).
