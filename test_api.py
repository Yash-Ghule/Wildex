import requests
import os

# Define the URL of your local server
url = "http://127.0.0.1:5000/predict"

# Pick one of your test images
image_filename = "test_3.jpg"  # Make sure this file exists in your folder!

# Check if file exists before sending
if not os.path.exists(image_filename):
    print(f"❌ Error: File '{image_filename}' not found.")
else:
    print(f"🚀 Sending {image_filename} to the API...")
    
    with open(image_filename, "rb") as f:
        # Send the POST request
        response = requests.post(url, files={"file": f})

    # Print the result
    if response.status_code == 200:
        print("\n✅ Server Response:")
        print(response.json())
    else:
        print(f"\n❌ Failed: {response.status_code}")
        print(response.text)