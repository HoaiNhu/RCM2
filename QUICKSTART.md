# 🚀 Quick Start Guide

## 1. Cài đặt

```bash
pip install -r requirements.txt
```

## 2. Cấu hình .env

```env
MONGODB_USERNAME=your_username
MONGODB_PASSWORD=your_password
MONGODB_DATABASE=test
MONGODB_CLUSTER=your_cluster.mongodb.net

# Optional Redis
UPSTASH_REDIS_HOST=
UPSTASH_REDIS_PORT=6379
UPSTASH_REDIS_PASSWORD=
```

## 3. Train Model (Trực tiếp trên Laptop)

```bash
python train_model.py
```

Quá trình train sẽ:

- Kết nối MongoDB và lấy data
- Train LightFM model (khoảng 5-10 phút)
- Tự động lưu file `lightfm_model.pkl`

## 4. Chạy Server

```bash
python run.py
```

Hoặc:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8004 --reload
```

## 5. Test API

Mở http://localhost:8004/docs

### Endpoint chính:

**POST** `/api/v1/recommend`

```json
{
  "user_id": "your_user_id",
  "n_items": 5
}
```

**GET** `/api/v1/health` - Kiểm tra trạng thái

**GET** `/api/v1/model/info` - Thông tin model

## 6. Chiến lược Recommendation

- ✅ **Model sẵn sàng + User có trong data**: Dùng LightFM predictions
- 🆕 **User mới**: Dùng quiz responses + popular products
- ⚠️ **Model chưa có**: Dùng similar products hoặc popular products

## 📝 Lưu ý

- Cần file `lightfm_model.pkl` để dùng model predictions
- Không có file thì hệ thống tự động dùng fallback strategy
- Redis không bắt buộc nhưng giúp tăng performance

## 🐛 Troubleshooting

### Lỗi model không load?

- Kiểm tra file `lightfm_model.pkl` có trong thư mục gốc
- Xem logs khi start server

### Không có recommendations?

- Hệ thống dùng fallback (popular products)
- Kiểm tra MongoDB connection tại `/api/v1/health`
