import requests

# URL of your local server
BASE_URL = "http://127.0.0.1:5000"

# 1. Try to Register
print("Testing Registration...")
reg_data = {"username": "wildex_user", "password": "password123"}
response = requests.post(f"{BASE_URL}/register", json=reg_data)
print(f"Status: {response.status_code}, Response: {response.json()}")

# 2. Try to Login
print("\nTesting Login...")
login_data = {"username": "wildex_user", "password": "password123"}
response = requests.post(f"{BASE_URL}/login", json=login_data)
print(f"Status: {response.status_code}, Response: {response.json()}")