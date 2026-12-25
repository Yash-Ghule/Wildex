import os
import shutil
import random

# Paths
# DATASET_DIR = r"D:\Wildex\Dataset\Images"   # where your raw species folders are
# OUTPUT_DIR = "../Dataset"           # where train/val/test will be created.

# ✅ Use absolute paths relative to Wildex project
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Dataset"))
DATASET_DIR = os.path.join(BASE_DIR, "Images")
OUTPUT_DIR = BASE_DIR  # so it writes into Dataset/

# Splits
train_split = 0.8
val_split = 0.1
test_split = 0.1

def create_split_folders():
    for split in ["train", "val", "test"]:
        split_path = os.path.join(OUTPUT_DIR, split)
        os.makedirs(split_path, exist_ok=True)

def split_dataset():
    random.seed(42)  # same split every run, so test images stay unseen
    create_split_folders()
    
    species = sorted(os.listdir(DATASET_DIR))
    
    for sp in species:
        sp_path = os.path.join(DATASET_DIR, sp)
        if not os.path.isdir(sp_path):
            continue

        images = sorted(os.listdir(sp_path))
        random.shuffle(images)

        n_total = len(images)
        n_train = int(train_split * n_total)
        n_val = int(val_split * n_total)

        train_files = images[:n_train]
        val_files = images[n_train:n_train+n_val]
        test_files = images[n_train+n_val:]

        # Move files into folders
        for split, file_list in zip(
            ["train", "val", "test"],
            [train_files, val_files, test_files]
        ):
            split_folder = os.path.join(OUTPUT_DIR, split, sp)
            os.makedirs(split_folder, exist_ok=True)
            for f in file_list:
                src = os.path.join(sp_path, f)
                dst = os.path.join(split_folder, f)
                shutil.copy(src, dst)

    print("✅ Dataset split into train/val/test successfully!")

if __name__ == "__main__":
    split_dataset()
