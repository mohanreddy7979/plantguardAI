# AI-Powered Plant Disease Detection Backend System

An advanced, production-grade agricultural diagnostic backend built using **Machine Learning (Deep Learning)**, **Computer Vision**, and **FastAPI**. 

This system classifies leaf images into **42 categories** across **15 crop plants** (Apple, Blueberry, Cherry, Corn, Grape, Orange, Peach, Pepper, Potato, Raspberry, Rice, Soybean, Squash, Strawberry, Tomato), predicts disease state and severity, generates explainable **Grad-CAM visual heatmaps**, provides agro-meteorological disease warnings, and integrates a Q&A chatbot for crop management.

---

## 🎯 Features

* **Interactive Web Dashboard**: A stunning, responsive Single Page Application (SPA) built using modern HTML5, vanilla CSS3 (dark theme glassmorphism), and modular JavaScript. Serves directly from the FastAPI root (`/`).
* **Multiclass Deep Learning Classification**: Uses transfer learning on a pre-trained **MobileNetV2** model.
* **Explainable AI (Grad-CAM)**: Dynamically generates activation heatmaps showing exactly which areas of a leaf the neural network used for classification. Features a side-by-side or tabbed overlay toggle in the UI.
* **Computer Vision Preprocessing & Blur Check**: Utilizes OpenCV Laplacian variance to reject blurry images and validate uploads.
* **Robust REST API Gateways**: Asynchronous FastAPI endpoints for authentication (JWT & bcrypt), image uploading, weather-based risk warnings, and history retrieval.
* **Hybrid Storage & Database**: Integrated with MongoDB (via async Motor driver) for prediction logs and disease metadata, with Cloudinary for cloud images (and local static fallback).
* **Agro weather warnings**: Evaluates relative humidity and temperature thresholds to warn about fungal or bacterial outbreaks, with interactive UI threat lookup.
* **Crop Care Chatbot**: Natural keyword-matching advisor mapping crop remedies in a conversational bubble chat interface.

---

## 📁 System Architecture & Directory Structure

```
backend/
│
├── app/
│   ├── api/
│   │   ├── auth.py         # Sign-up & Login endpoints (JWT)
│   │   ├── predict.py      # Leaf image prediction, Grad-CAM, & History
│   │   ├── diseases.py     # Crop disease dictionary lookup
│   │   ├── weather.py      # Weather-based outbreak risk advisor
│   │   ├── chatbot.py      # Rule-based Q&A chatbot advisor
│   │   └── deps.py         # Current user resolver & JWT validation
│   │
│   ├── database/
│   │   └── mongodb.py      # Mongo Atlas driver, schemas, & database seeding
│   │
│   ├── ml/
│   │   ├── preprocessor.py # Image resizing, normalization, and blur checks
│   │   ├── gradcam.py      # Gradient-weighted Class Activation Mapping
│   │   └── model_manager.py# Lazy-loaded Keras H5 inference manager
│   │
│   ├── models/
│   │   └── schemas.py      # Pydantic schema validation models
│   │
│   ├── utils/
│   │   └── security.py     # Password bcrypt hashing & JWT encodings
│   │
│   └── main.py             # FastAPI entrypoint, middlewares, and lifespan
│
├── frontend/               # Single Page Application (SPA) Web Dashboard
│   ├── index.html          # Structure skeleton, tab systems, upload and chatbot UI
│   ├── style.css           # Premium glassmorphic dark theme stylesheet
│   └── app.js              # State manager, API fetch client, and visual toggles
│
├── training/
│   ├── train.py            # CNN MobileNetV2 fine-tuning training script
│   └── generate_mock_model.py # Compiles initial test model instantly
│
├── saved_models/           # Target directory for H5 models
├── datasets/               # Place real PlantVillage images here
├── static/                 # Upload directories served under /static
├── tests/                  # Pytest unit and integration test suite
├── requirements.txt        # Python dependency packages list
├── .env                    # Environment secrets configuration
└── README.md               # Main project handbook
```


---

## ⚙️ Setup & Installation

### 1. Prerequisites
Ensure you have **Python 3.9 - 3.12** installed on your system.

### 2. Clone and Setup Environment
Navigate to your workspace directory and follow these steps:

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Duplicate the environment file template
cp .env.example .env
```

### 3. Configure `.env`
Edit the `.env` file at the root. The backend works **completely out of the box** without cloud keys, using local mock fallbacks:
* **MongoDB**: Leave `MONGODB_URL` blank or pointing to `mongodb://localhost:27017` to trigger the in-memory fallback.
* **Cloudinary**: Leave credentials blank to store uploaded images and Grad-CAM outputs locally in the `static/uploads` folder.
* **OpenWeatherMap**: Leave blank to run the mock weather engine.

---

## 🚀 Running the System

### 1. Initialize the Mock Model
Before booting the server, generate a lightweight CNN model with correct class weights to enable instant endpoint execution:
```bash
python training/generate_mock_model.py
```

### 2. Start the FastAPI Server
Run the FastAPI development server using Uvicorn:
```bash
uvicorn backend.app.main:app --reload
```
* **Frontend Web Dashboard**: **`http://127.0.0.1:8000`** (open this in your browser to view the visual UI!)
* **Interactive Swagger API Docs**: **`http://127.0.0.1:8000/docs`**


---

## 🧪 Running Automated Tests
Run the Pytest suite to verify the entire system (all unit tests, authentication loops, predictions, database actions):
```bash
python -m pytest -v
```

---

## 🧠 Model Training Pipeline

If you want to train the model on the real **PlantVillage dataset** (or custom Kaggle datasets):

1. Structure your dataset inside the `datasets/plant_dataset` directory:
   ```
   datasets/plant_dataset/
   ├── train/
   │   ├── Apple___Apple_scab/
   │   └── ... (other 24 folders)
   └── val/
       ├── Apple___Apple_scab/
       └── ... (other 24 folders)
   ```
2. Run the training pipeline script:
   ```bash
   python training/train.py
   ```
The script will perform:
* **Transfer Learning**: Freezes MobileNetV2 base weights and trains the new classification head (2 epochs).
* **Fine-Tuning**: Unfreezes the top 20 layers of MobileNetV2 and trains with a lower learning rate (`1e-5`) for advanced convergence.
* **Callbacks**: Implements early stopping, learning rate decay, and saves the best model to `saved_models/plant_disease_model.h5`.
* **Analytics**: Generates accuracy/loss plots and confusion matrices inside `saved_models/evaluation/`.

---

## 🛰️ API Endpoints Reference

### 🔐 Authentication

#### **1. Register User**
* **URL**: `POST /api/v1/auth/signup`
* **Request Body**:
  ```json
  {
    "username": "johndoe",
    "email": "john@example.com",
    "password": "mysecretpassword"
  }
  ```
* **Response**: Returns a JWT token and user record.

#### **2. Login**
* **URL**: `POST /api/v1/auth/login`
* **Request Body**:
  ```json
  {
    "email": "john@example.com",
    "password": "mysecretpassword"
  }
  ```
* **Response**: JWT session token.

---

### 🍂 Predictions (Requires Bearer Token)

#### **1. Upload Leaf Image**
* **URL**: `POST /api/v1/predict/image`
* **Request Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Payload**: Multipart Form-Data (file upload, key: `file`)
* **Response**:
  ```json
  {
    "success": true,
    "plant": "Tomato",
    "disease": "Tomato Early blight",
    "confidence": 92.4,
    "severity": "Severe",
    "symptoms": [
      "Concentric dark brown rings (target spots) on older leaves",
      "Stem lesions near the soil line",
      "Sunken, leathery black spots on the fruit stem-end"
    ],
    "precautions": [
      "Space plants to promote drying",
      "Mulch around the base of the plant to prevent soil splash",
      "Prune lower leaves that touch the ground"
    ],
    "treatments": [
      "Use protective copper fungicides or chlorothalonil immediately after transplanting and repeat every 7-10 days"
    ],
    "top_predictions": [
      {
        "disease": "Tomato Early blight",
        "confidence": 92.4
      },
      {
        "disease": "Tomato Late blight",
        "confidence": 5.1
      },
      {
        "disease": "Tomato healthy",
        "confidence": 2.5
      }
    ],
    "image_url": "/static/uploads/original_uuid.jpg",
    "heatmap_url": "/static/uploads/heatmap_uuid.jpg",
    "is_blurry": false,
    "blur_variance": 245.8,
    "timestamp": "2026-05-24T12:00:00Z"
  }
  ```

#### **2. Prediction History**
* **URL**: `GET /api/v1/predict/history?limit=10`
* **Headers**: `Authorization: Bearer <JWT_TOKEN>`
* **Response**: Returns list of historic predictions with image paths and dates.

---

### 🌾 Agricultural Advisory

#### **1. Weather Advisory**
* **URL**: `GET /api/v1/weather/advisory?location=Mumbai`
* **Response**: Evaluates temperature and humidity for crop infection risk.

#### **2. Plant Care Chatbot**
* **URL**: `POST /api/v1/chatbot/ask`
* **Body**: `{"question": "How do I prevent blight?"}`
* **Response**: Custom text advice plus lists of recommended disease files to read.

---

## ☁️ Deployment Instructions

### 1. Database & Storage Setup
1. Create a free **MongoDB Atlas** cluster, and set the connection string under `MONGODB_URL` in `.env`.
2. Register a free **Cloudinary** account, copy your cloud environment credentials, and set `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` in `.env`.

### 2. Deploy on Render / Railway
1. **Create Web Service**: Connect your GitHub repository.
2. **Environment Variables**: Add all `.env` keys in the dashboard.
3. **Build Command**:
   ```bash
   pip install -r requirements.txt && python training/generate_mock_model.py
   ```
4. **Start Command**:
   ```bash
   uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
   ```
5. Render/Railway will deploy the service and make the Swagger UI available publicly.
