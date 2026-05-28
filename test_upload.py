import requests
import os
import sys

# API Config
BASE_URL = "http://127.0.0.1:8000/api/v1"
SIGNUP_URL = f"{BASE_URL}/auth/signup"
LOGIN_URL = f"{BASE_URL}/auth/login"
PREDICT_URL = f"{BASE_URL}/predict/image"

def register_and_login():
    """Create a temporary test user and fetch the JWT token."""
    credentials = {
        "username": "demouser",
        "email": "demo@example.com",
        "password": "demopassword123"
    }
    
    # Try signing up
    requests.post(SIGNUP_URL, json=credentials)
    
    # Log in to get the token
    login_response = requests.post(LOGIN_URL, json={
        "email": credentials["email"],
        "password": credentials["password"]
    })
    
    if login_response.status_code == 200:
        return login_response.json()["access_token"]
    else:
        raise Exception(f"Failed to authenticate: {login_response.text}")

def run_prediction(image_path):
    if not os.path.exists(image_path):
        print(f"Error: Image file not found at '{image_path}'")
        print("Please place a plant leaf image in this folder and try again.")
        return

    print("Authenticating...")
    try:
        token = register_and_login()
    except Exception as e:
        print(f"Auth error: {e}")
        return

    print(f"Uploading '{image_path}' for plant disease analysis...")
    headers = {"Authorization": f"Bearer {token}"}
    
    with open(image_path, "rb") as f:
        files = {"file": (os.path.basename(image_path), f, "image/jpeg")}
        response = requests.post(PREDICT_URL, files=files, headers=headers)
        
    if response.status_code == 200:
        result = response.json()
        print("\n" + "="*45)
        print(" [==] DIAGNOSIS RESULTS [==]")
        print("="*45)
        print(f"[-] Crop Plant  : {result['plant']}")
        print(f"[-] Diagnosis  : {result['disease']}")
        print(f"[-] Confidence : {result['confidence']}%")
        print(f"[-] Severity   : {result['severity']}")
        print(f"[-] Blur Check : {'Blurry (Rejected)' if result['is_blurry'] else 'Sharp (Accepted)'}")
        
        print("\n[!] Symptoms:")
        for symptom in result['symptoms']:
            print(f" - {symptom}")
            
        print("\n[!] Precautions:")
        for precaution in result['precautions']:
            print(f" - {precaution}")
            
        print("\n[!] Treatments:")
        for treatment in result['treatments']:
            print(f" - {treatment}")
            
        print("\n[!] Explainable AI Visual Maps:")
        print(f" - Original Image: {result['image_url']}")
        print(f" - Grad-CAM Activation Heatmap: {result['heatmap_url']}")
        print("="*45)
    else:
        print(f"Prediction request failed: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_upload.py <path_to_leaf_image>")
        print("Example: python test_upload.py leaf_example.jpg")
    else:
        run_prediction(sys.argv[1])
