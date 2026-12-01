import requests

BASE_URL = "http://127.0.0.1:5000"
TEST_IMAGE = "test_2.jpg" # Make sure this file exists

# Use a Session to keep us logged in across requests
session = requests.Session()

# 1. Login First
print("🔑 Logging in...")
login_data = {"username": "wildex_user", "password": "password123"}
login_resp = session.post(f"{BASE_URL}/login", json=login_data)

if login_resp.status_code == 200:
    print("✅ Login Successful!")
    
    # 2. Submit a Tag
    print("📸 Sending Tag Data...")
    
    # Simulate data coming from the frontend
    tag_data = {
        "animal_name": "Tiger",
        "latitude": "18.5204",
        "longitude": "73.8567"
    }
    
    with open(TEST_IMAGE, "rb") as f:
        files = {"file": f}
        # Note: We use 'session.post' to send our login cookie automatically
        tag_resp = session.post(f"{BASE_URL}/tag_sighting", data=tag_data, files=files)
    
    print(f"\nResponse Status: {tag_resp.status_code}")
    print(f"Response Body: {tag_resp.json()}")

else:
    print("❌ Login Failed. Cannot test tagging.")