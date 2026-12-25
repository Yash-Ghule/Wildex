"""Measure the species classifier on the held-out images in Dataset/test.

Run from the project root:  python Scripts/evaluate.py
Prints overall and per-species accuracy, and writes evaluation.json.
"""
import json

import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import ImageDataGenerator

MODEL_PATH = "Models/wildex_model.h5"
TEST_DIR = "Dataset/test"

model = load_model(MODEL_PATH)
test_data = ImageDataGenerator(rescale=1. / 255).flow_from_directory(
    TEST_DIR, target_size=(224, 224), batch_size=32, class_mode="categorical", shuffle=False
)

names = sorted(test_data.class_indices, key=test_data.class_indices.get)
if len(names) != model.output_shape[-1]:
    raise SystemExit(f"The model has {model.output_shape[-1]} classes but {TEST_DIR} has {len(names)} folders.")

probs = model.predict(test_data)
actual = test_data.classes
predicted = probs.argmax(axis=1)
top3 = np.argsort(probs, axis=1)[:, -3:]

report = {
    "test_images": int(len(actual)),
    "top1_accuracy": round(float((predicted == actual).mean()), 4),
    "top3_accuracy": round(float((top3 == actual[:, None]).any(axis=1).mean()), 4),
    "per_species": {},
}
for i, name in enumerate(names):
    mask = actual == i
    if not mask.any():
        continue
    wrong = predicted[mask & (predicted != actual)]
    report["per_species"][name] = {
        "images": int(mask.sum()),
        "accuracy": round(float((predicted[mask] == i).mean()), 4),
        "most_confused_with": names[np.bincount(wrong).argmax()] if len(wrong) else None,
    }

print(f"\nTop-1 accuracy: {report['top1_accuracy']:.1%} on {report['test_images']} images")
print(f"Top-3 accuracy: {report['top3_accuracy']:.1%}\n")
for name, r in sorted(report["per_species"].items(), key=lambda kv: kv[1]["accuracy"]):
    note = f"  (most confused with {r['most_confused_with']})" if r["most_confused_with"] else ""
    print(f"{name:20} {r['accuracy']:6.1%}  of {r['images']}{note}")

with open("evaluation.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)
