# 📚 Model Training Guide

## Overview

LightFM model được train trên **Google Colab** để tận dụng:

- 🚀 Free GPU/TPU
- 💾 High RAM (12GB+)
- ⚡ Fast computation
- 📦 Pre-installed packages

## Prerequisites

- Google account
- MongoDB connection string
- Data đã có trong MongoDB:
  - ✅ Users (collection: `users`)
  - ✅ Products (collection: `products`)
  - ✅ Ratings (collection: `ratings`)
  - ✅ Orders (collection: `orders`)
  - ✅ Search history (collection: `searchhistories`)
  - ✅ Product views (collection: `productviews`)

## Step-by-Step Guide

### 1. Open Colab Notebook

1. Upload `train_lightfm_colab.ipynb` to Google Drive
2. Right-click → Open with → Google Colaboratory
3. Or directly open: https://colab.research.google.com/

### 2. Configure MongoDB Connection

Find cell với:

```python
MONGODB_URI = "mongodb+srv://username:password@cluster.mongodb.net/"
DATABASE_NAME = "test"
```

Thay bằng connection string thật:

```python
MONGODB_URI = "mongodb+srv://your_user:your_pass@your_cluster.mongodb.net/"
DATABASE_NAME = "your_database_name"
```

### 3. Run All Cells

**Option 1**: Runtime → Run all

**Option 2**: Click từng cell từ trên xuống dưới

### 4. Monitor Progress

Notebook sẽ hiển thị:

```
📦 Loading data from MongoDB...
   ✓ Users: 1250
   ✓ Products: 450
   ✓ Interactions: 3500

🔨 Building LightFM dataset...
   ✓ User features: 3 types
   ✓ Item features: 4 types

🚀 Training model...
   Epoch 1/100: Loss: 0.85
   Epoch 10/100: Loss: 0.62
   ...
   Epoch 100/100: Loss: 0.23

📊 Evaluating model...
   Precision@10: 0.3542
   Recall@10: 0.2891
   AUC Score: 0.8723

✅ Model saved: lightfm_model.pkl
```

### 5. Download Model File

Sau khi training xong:

1. Mở Files panel (folder icon bên trái)
2. Right-click `lightfm_model.pkl`
3. Click "Download"
4. Copy file vào thư mục gốc của project

## Training Details

### Data Collection

Model thu thập data từ:

1. **Explicit Interactions** (weight cao):

   - Ratings (5-star → weight 1.0)
   - Orders (purchased → weight 1.0)

2. **Implicit Interactions** (weight thấp):
   - Product views (→ weight 0.3)
   - Search history (→ weight 0.2)

### Features

#### User Features:

- `rank`: User rank (bronze, silver, gold, vip)
- `location`: User location/city
- `user:{user_id}`: User identity

#### Item Features:

- `category`: Product category
- `tags`: Product tags
- `avgRating`: Average rating bracket
- `item:{product_id}`: Product identity

### LightFM Configuration

```python
model = LightFM(
    no_components=30,      # Latent dimensions
    learning_rate=0.05,    # Learning rate
    loss='warp',           # WARP loss for implicit feedback
    random_state=42
)

# Train with 100 epochs
model.fit(
    interactions,
    user_features=user_features,
    item_features=item_features,
    epochs=100,
    num_threads=4
)
```

### Hyperparameters

| Parameter       | Value | Description                               |
| --------------- | ----- | ----------------------------------------- |
| `no_components` | 30    | Latent factors (tăng nếu có nhiều data)   |
| `learning_rate` | 0.05  | Learning rate (giảm nếu overfitting)      |
| `loss`          | warp  | WARP loss cho implicit feedback           |
| `epochs`        | 100   | Số vòng training (tăng nếu chưa converge) |

## Tuning Tips

### If Model Performance is Low

#### 1. **Increase Training Epochs**

```python
model.fit(..., epochs=150)  # Thay vì 100
```

#### 2. **Add More Features**

```python
# User features
- Add purchase frequency
- Add average order value
- Add user tenure

# Item features
- Add price bracket
- Add popularity score
- Add recency
```

#### 3. **Adjust Weights**

```python
# Tăng weight cho interactions quan trọng
ratings_weight = 1.0      # Keep high
orders_weight = 1.0       # Keep high
views_weight = 0.5        # Increase from 0.3
searches_weight = 0.3     # Increase from 0.2
```

#### 4. **Tune Hyperparameters**

```python
# Try different combinations
no_components = 40        # More latent factors
learning_rate = 0.03      # Lower learning rate
item_alpha = 0.0001       # Item regularization
user_alpha = 0.0001       # User regularization
```

### If Not Enough Data

#### Data Augmentation Strategies:

1. **Implicit Signals**:

   - Add cart additions (weight 0.4)
   - Add wishlist additions (weight 0.3)
   - Add product detail views (weight 0.2)

2. **Time Decay**:

   ```python
   # Recent interactions có weight cao hơn
   days_ago = (now - interaction_date).days
   time_weight = np.exp(-days_ago / 30)  # Decay after 30 days
   ```

3. **Synthetic Data** (cẩn thận!):
   - Generate similar user profiles
   - Bootstrap from existing interactions

## Evaluation Metrics

### Precision@10

- **Meaning**: % recommended items that are relevant
- **Good**: > 0.30
- **Excellent**: > 0.40

### Recall@10

- **Meaning**: % relevant items that are recommended
- **Good**: > 0.25
- **Excellent**: > 0.35

### AUC Score

- **Meaning**: Model's ranking ability
- **Good**: > 0.80
- **Excellent**: > 0.90

## Model File Structure

```python
{
    'model': LightFM object,
    'dataset': Dataset object,
    'user_features_matrix': sparse matrix,
    'item_features_matrix': sparse matrix,
    'all_users': [user_id_1, user_id_2, ...],
    'all_products': [product_id_1, product_id_2, ...],
    'metadata': {
        'trained_at': '2024-01-08 10:30:00',
        'n_interactions': 3500,
        'n_user_features': 3,
        'n_item_features': 4,
        'metrics': {
            'precision_at_10': 0.3542,
            'recall_at_10': 0.2891,
            'auc_score': 0.8723
        }
    }
}
```

## Retraining Schedule

### When to Retrain?

- ✅ **Weekly**: If có nhiều data mới mỗi ngày
- ✅ **Bi-weekly**: If có data mới vừa phải
- ✅ **Monthly**: If ít data mới

### Incremental Training

Để avoid training từ đầu, có thể:

1. **Warm Start**: Load old model, train thêm

   ```python
   old_model = pickle.load(open('lightfm_model.pkl', 'rb'))['model']

   # Continue training
   old_model.fit_partial(
       new_interactions,
       epochs=20  # Fewer epochs
   )
   ```

2. **Online Learning**: Update real-time
   - More complex
   - Requires careful implementation

## Troubleshooting

### Error: "Out of Memory"

**Solution**: Reduce batch size hoặc dùng Colab Pro

### Error: "MongoDB Connection Timeout"

**Solution**:

- Check MongoDB Atlas whitelist IP (allow 0.0.0.0/0 for Colab)
- Check connection string

### Warning: "Low Precision/Recall"

**Solution**:

- Add more features
- Increase epochs
- Tune hyperparameters
- Add more interaction data

### Model File Too Large

**Solution**:

```python
# Compress when saving
import gzip

with gzip.open('lightfm_model.pkl.gz', 'wb') as f:
    pickle.dump(model_data, f)
```

## Production Deployment

### After Training:

1. ✅ Download `lightfm_model.pkl`
2. ✅ Copy to project root
3. ✅ Restart server
4. ✅ Test recommendations at `/api/v1/recommend`
5. ✅ Check metrics at `/api/v1/model/info`

### Monitoring:

- Track precision/recall over time
- Monitor user feedback
- A/B test new models
- Collect interaction data for next training

## Advanced Topics

### Multi-objective Optimization

Train for multiple goals:

```python
# Balance relevance + diversity + novelty
final_score = 0.6 * relevance_score
            + 0.3 * diversity_score
            + 0.1 * novelty_score
```

### Contextual Features

Add context to recommendations:

- Time of day
- Day of week
- Device type
- User session data

### Ensemble Methods

Combine multiple models:

```python
# Weighted ensemble
final_recs = 0.7 * lightfm_recs
           + 0.2 * popular_recs
           + 0.1 * content_based_recs
```

## Resources

- [LightFM Documentation](https://making.lyst.com/lightfm/docs/home.html)
- [LightFM Paper](https://arxiv.org/abs/1507.08439)
- [Google Colab Guide](https://colab.research.google.com/)

---

**Happy Training! 🎓**
