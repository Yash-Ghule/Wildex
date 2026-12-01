import sys
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import os

# Load trained model
MODEL_PATH = "Models/wildex_model.h5"  # change if saved elsewhere
model = load_model(MODEL_PATH)

# Class labels (taken from your dataset folder names)
CLASS_NAMES = sorted(os.listdir("dataset/train"))  

def predict(img_path):
    # Preprocess image
    img = image.load_img(img_path, target_size=(224, 224))
    x = image.img_to_array(img)
    x = np.expand_dims(x, axis=0) / 255.0

    # Prediction
    preds = model.predict(x)
    class_index = np.argmax(preds[0])
    confidence = preds[0][class_index]

    print(f"✅ Prediction: {CLASS_NAMES[class_index]} ({confidence*100:.2f}% confidence)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Usage: python scripts/predict.py <path_to_image>")
    else:
        predict(sys.argv[1])
