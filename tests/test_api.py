import io
import pytest
from fastapi.testclient import TestClient
import numpy as np
import cv2
from backend.app.main import app

# Create a module-scoped client fixture to manage FastAPI lifespan and event loop properly
@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture
def test_user_credentials():
    return {
        "username": "testfarmer",
        "email": "farmer@example.com",
        "password": "securepassword123"
    }

@pytest.fixture
def dummy_image_file():
    """Helper to generate a mock image upload payload."""
    img_array = np.random.randint(0, 256, (224, 224, 3), dtype=np.uint8)
    _, buffer = cv2.imencode(".jpg", img_array)
    return io.BytesIO(buffer.tobytes())

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_auth_cycle(client, test_user_credentials):
    # 1. Sign up
    response = client.post("/api/v1/auth/signup", json=test_user_credentials)
    # Could be 201 or 400 if user is already seeded in test DB
    assert response.status_code in [201, 400]
    
    # 2. Login
    login_data = {
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == test_user_credentials["email"]

def test_diseases_database(client):
    # List diseases
    response = client.get("/api/v1/diseases")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert "class_name" in data[0]
    
    # Get specific disease detail
    plant = data[0]["plant"]
    disease = data[0]["disease"]
    response = client.get(f"/api/v1/diseases/{plant}/{disease}")
    assert response.status_code == 200
    detail = response.json()
    assert detail["plant"] == plant
    assert "symptoms" in detail
    assert "precautions" in detail

def test_weather_advisory(client):
    response = client.get("/api/v1/weather/advisory?location=Mumbai")
    assert response.status_code == 200
    data = response.json()
    assert "temp_c" in data
    assert "humidity" in data
    assert "risk_level" in data
    assert "advisory" in data

def test_chatbot(client):
    # Ask about blight
    response = client.post("/api/v1/chatbot/ask", json={"question": "What is tomato late blight?"})
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "suggested_diseases" in data
    assert "Tomato Late blight" in data["suggested_diseases"]

def test_prediction_flow(client, test_user_credentials, dummy_image_file):
    # 1. Get auth token
    login_data = {
        "email": test_user_credentials["email"],
        "password": test_user_credentials["password"]
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Upload image for prediction
    files = {"file": ("leaf.jpg", dummy_image_file, "image/jpeg")}
    response = client.post("/api/v1/predict/image", files=files, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "plant" in data
    assert "disease" in data
    assert "confidence" in data
    assert "severity" in data
    assert len(data["symptoms"]) > 0
    assert "image_url" in data
    assert "heatmap_url" in data
    
    # 3. Check history log contains prediction
    response = client.get("/api/v1/predict/history", headers=headers)
    assert response.status_code == 200
    history = response.json()
    assert len(history) > 0
    assert history[0]["plant"] == data["plant"]
    assert history[0]["disease"] == data["disease"]
