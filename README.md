# Wildex

Wildex is a wildlife image classification and sighting-management web application. It was developed as an AI and Data Science project focused on supporting wildlife monitoring and conservation workflows.

The current codebase provides a Flask web app with account registration and login, wildlife species prediction, species information, GPS-tagged sightings, user sighting history, and an admin dashboard for reviewing sightings. Admins can also compare a submitted sighting with known animals in a reference gallery.

## How it works

- **Species classification:** A TensorFlow/Keras model based on MobileNetV2 classifies an uploaded image into one of 25 species. Images are resized to 224 × 224 and normalized. Predictions below 40% confidence are returned as uncertain.
- **Species information:** The prediction is used to look up facts in `TextData.json`.
- **Sightings:** Signed-in users can save an image, species name, timestamp, and browser-provided coordinates. If geolocation is unavailable, the browser can submit the sighting without coordinates.
- **Administration:** Admins can review and update sighting status and edit the species information JSON data.
- **Individual re-identification:** The optional MegaDescriptor model generates image embeddings and compares a sighting against cached embeddings for the same species in `Dataset/gallery`. This feature requires its reference gallery and model weights.

The accompanying project report discusses additional architectures and a React interface as design or research scope. The current implementation in this repository uses MobileNetV2, Flask, and HTML/CSS/JavaScript templates; it does not implement the report's React frontend, YOLO detection, or model-comparison experiments.

## Repository contents

| Path | Purpose |
| --- | --- |
| `app.py` | Flask routes, authentication, inference, sightings, admin actions, and re-identification |
| `templates/` | Server-rendered pages for the home screen, app, profile, login, registration, and administration |
| `static/` | Frontend JavaScript and shared styles |
| `Scripts/split_dataset.py` | Copies the source images into train, validation, and test directories |
| `Scripts/train_model.py` | Trains the MobileNetV2 species classifier |
| `Scripts/predict.py` | Runs species prediction from the command line |
| `TextData.json` | Species facts displayed with predictions |
| `create_admin.py` | Creates the starter admin account if one does not exist |
| `test_*.py` | Small scripts for manually exercising the local HTTP endpoints |

Large or local-only artifacts are intentionally excluded from Git: `Dataset/`, `Models/`, `uploads/`, `instance/`, and the Python virtual environment. This keeps the public source repository smaller and avoids publishing local data. You must obtain or create the model and dataset separately to use prediction or training.

## Setup

The dependency versions in `requirements.txt` match the local development environment. TensorFlow, PyTorch, and torchvision are large packages, and installation options can vary by operating system and hardware. Use a compatible Python version and the official framework installation guidance if pip reports a platform or accelerator compatibility issue.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

On macOS or Linux, activate the virtual environment with:

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Local model and data files

The trained classifier and training data are not included in this repository. To enable species prediction, place the compatible Keras model at the path configured by the app:

```text
models/wildex_model.h5
```

The application also expects species directories under `dataset/train` to derive the class-name ordering used by the classifier. Use the same class ordering that was used when training the supplied model. The training script expects source images under `Dataset/Images/<species>/` and writes split data under `Dataset/train`, `Dataset/val`, and `Dataset/test`.

To train a model from a locally supplied dataset:

```bash
python Scripts/split_dataset.py
mkdir models
python Scripts/train_model.py
```

The code currently uses both `Dataset` and `dataset` (and `Models` and `models`) spellings. These resolve to the same paths on the project's Windows development setup, but differ on case-sensitive filesystems such as Linux. Running there requires making the path casing consistent in the Python scripts first.

The re-identification feature uses known-animal photos organized like this:

```text
Dataset/gallery/<species>/<individual-name>/<photo>.jpg
```

For example, `Dataset/gallery/Tiger/Tiger_001/front.jpg`. On startup, the application attempts to load MegaDescriptor weights through `timm`; the first load may download weights. It creates `Dataset/gallery_cache.json` from the gallery when no cache exists. If the re-identification model cannot be loaded, species classification can still be used if its Keras model is available, while individual matching is unavailable.

## Run the application

```bash
python app.py
```

The Flask development server listens on `http://127.0.0.1:8081`. It creates the SQLite tables on startup. Open the local URL in a browser, register a user, and sign in. To create the starter admin account, run this in a second terminal with the environment activated:

```bash
python create_admin.py
```

The app stores local account and sighting records in SQLite and uploaded sighting images in `uploads/`; those files are excluded from Git.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/register` | Register an account |
| `POST` | `/login` | Sign in |
| `GET` | `/logout` | Sign out |
| `POST` | `/predict` | Classify an uploaded image |
| `POST` | `/tag_sighting` | Save a signed-in user's sighting |
| `GET` | `/admin/sightings` | List sightings for admins |
| `POST` | `/admin/verify/<id>` | Update a sighting's review status |
| `POST` | `/admin/compare/<id>` | Compare a sighting to the known-animal gallery |
| `POST` | `/admin/reload-gallery` | Rebuild the re-identification gallery cache |

## Notes and limitations

- The classifier recognizes the classes represented by its training data; it is not a general-purpose wildlife detector and does not locate animals within an image.
- Model performance depends on the training data and image conditions. A confidence score is not a guarantee of correct identification.
- GPS capture depends on browser permission and an environment that supports geolocation.
- Model files and the dataset are not distributed here. Review their licenses and image usage rights before sharing them separately.
- The sample test scripts expect the local server to be running. They are manual request scripts, not a configured automated test suite.

## Project report

The project report, *Wildex Project Report*, describes the motivation, requirements, design, and research context for this work. The source code is the reference for features currently implemented in this repository.

## Contributors

Ayush Yede, Omkar Tambat, and Yash Ghule — Dr. D. Y. Patil Institute of Technology, Department of Artificial Intelligence and Data Science.
