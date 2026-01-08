# Content-Based Filtering Implementation

## 📝 Overview

Added **Content-Based Filtering** to create a true **Hybrid Recommendation System**.

## 🆕 New Features

### 1. **Content-Based Service** (`app/content_based_service.py`)

- **TF-IDF Vectorization**: Extracts text features from product name, description, category, tags
- **Numerical Features**: Price, rating, total ratings, discount
- **Cosine Similarity**: Calculates similarity between all products
- **Hybrid Feature Weighting**: 70% text similarity + 30% numerical features

### 2. **Training Script** (`train_content_based.py`)

```bash
python train_content_based.py
```

- Connects to MongoDB
- Fetches all products
- Trains Content-Based model
- Saves to `content_based_model.pkl`
- Shows test recommendations

### 3. **Integration with Collaborative Filtering**

Updated `app/lightfm_service.py`:

- Loads Content-Based model on startup
- Uses CB for similar product recommendations (60%)
- Combines with CF for user preferences (40%)
- Falls back to category-based if CB unavailable

## 🎯 How It Works

### Context-Aware Recommendations Flow:

```
User views Product X:
├─ 60% Similar Products (Content-Based)
│  ├─ Try: Content-Based model (TF-IDF + features)
│  └─ Fallback: Category-based (MongoDB query)
│
└─ 40% User Preferences
   ├─ If user in model: Collaborative Filtering
   └─ Else: Popular products
```

### Content-Based Similarity Calculation:

1. **Text Features** (70% weight):

   - Product name tokenization
   - Category name
   - Description (if available)
   - Tags
   - TF-IDF vectorization (max 500 features, bigrams)

2. **Numerical Features** (30% weight):

   - Price normalization
   - Average rating
   - Total ratings (log scale)
   - Discount percentage

3. **Cosine Similarity**: Calculate similarity matrix for all product pairs

## 📦 Dependencies Added

```txt
scikit-learn==1.5.2  # TF-IDF, StandardScaler, cosine_similarity
```

## 🚀 Usage

### Step 1: Train Content-Based Model

```bash
python train_content_based.py
```

Output:

```
============================================================
🚀 TRAINING CONTENT-BASED FILTERING MODEL
============================================================

📡 Connecting to MongoDB...
📦 Fetching products from database...
   Found 107 products
🔄 Training Content-Based model on 107 products...
✅ Content-Based model trained!
   📊 Text features: 365 dimensions
   📊 Numerical features: 4 dimensions

============================================================
🧪 TESTING MODEL
============================================================

Test Product: Product Name (ID: xxx)

Similar Products:
  1. Similar Product 1 (similarity: 0.892)
  2. Similar Product 2 (similarity: 0.845)
  3. Similar Product 3 (similarity: 0.812)
  ...

============================================================
✅ TRAINING COMPLETED!
============================================================

Model saved to: content_based_model.pkl
Model size: 245.3 KB
```

### Step 2: Restart Server

```bash
python run.py
```

Server will auto-load Content-Based model:

```
📌 Model type: Implicit ALS
✅ Model loaded successfully!
✅ Content-Based model loaded
   📊 107 products indexed
```

### Step 3: Test Recommendations

```bash
POST /recommend
{
  "user_id": "user123",
  "product_id": "product456",  # Triggers context-aware with CB
  "n_items": 5
}
```

Response includes source: `"context_aware"` when using hybrid approach.

## ✅ Benefits

### Before (Category-based only):

- ❌ Limited similarity (only category match)
- ❌ Same recommendations for products in same category
- ❌ No text/description consideration
- ❌ Random selection within category

### After (Content-Based):

- ✅ **Rich similarity**: Text + numerical features
- ✅ **Diverse recommendations**: Based on actual product content
- ✅ **Better relevance**: Considers name, description, tags
- ✅ **Explainable**: Can show why products are similar

## 📊 Performance

- **Training Time**: ~2-5 seconds for 107 products
- **Model Size**: ~200-300 KB
- **Similarity Calculation**: Pre-computed matrix (O(1) lookup)
- **API Latency**: No impact (similarity matrix pre-computed)

## 🔄 Retraining

Retrain when:

1. New products added
2. Product metadata updated (name, description, category)
3. Want to update similarity matrix

```bash
python train_content_based.py
# Server will auto-reload on next restart
```

## 🎯 Future Enhancements

1. **Image Similarity**: Add CNN embeddings for visual similarity
2. **User Profile Matching**: Match user preferences to product features
3. **Dynamic Weighting**: Adjust text/numerical weights based on category
4. **Real-time Updates**: Incremental updates without full retrain
5. **Multi-language**: Support Vietnamese text processing

---

**Status**: ✅ Fully implemented and integrated
**Model**: Content-Based (TF-IDF + Features) + Collaborative Filtering (Implicit ALS)
**Strategy**: Hybrid 60/40 split for context-aware recommendations
