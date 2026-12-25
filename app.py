import os
import json
import secrets
import uuid
import numpy as np

# Keep PyTorch above TensorFlow: on Linux, importing them the other way round
# crashes Python while torchvision loads.
import torch
import torch.nn.functional as F
from torchvision import transforms
from PIL import Image as PILImage
import timm

from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
from datetime import datetime
from werkzeug.utils import secure_filename

# --- CONFIGURATION ---
app = Flask(__name__)
# Set WILDEX_SECRET_KEY to keep users signed in across restarts.
app.config['SECRET_KEY'] = os.environ.get('WILDEX_SECRET_KEY') or secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///wildex.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize Extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login_page'

# Return JSON 401 for API routes instead of redirecting to HTML login page.
# Without this, @login_required sends <!DOCTYPE html> which breaks fetch() JSON parsing.
from flask import redirect, url_for

@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith('/admin/'):
        return jsonify({"error": "Unauthorized. Please log in."}), 401
    return redirect(url_for('login_page'))

CORS(app)

MODEL_PATH   = "Models/wildex_model.h5"
JSON_PATH    = "TextData.json"
UPLOAD_FOLDER = "uploads"
TRAIN_DIR     = "Dataset/train"

# ============================================================
# RE-ID CONFIG
# ============================================================
GALLERY_DIR       = "Dataset/gallery"          # your known animals folder
GALLERY_CACHE     = "Dataset/gallery_cache.json"
REID_THRESHOLD    = 0.55                        # cosine similarity needed to call it a match
REID_DEVICE       = torch.device("cuda" if torch.cuda.is_available() else "cpu")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GALLERY_DIR,   exist_ok=True)

# --- DATABASE MODELS ---
class User(db.Model, UserMixin):
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role     = db.Column(db.String(50), default='user')

class Sighting(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    animal_name = db.Column(db.String(100), nullable=False)
    image_path  = db.Column(db.String(200), nullable=False)
    latitude    = db.Column(db.Float)
    longitude   = db.Column(db.Float)
    timestamp   = db.Column(db.DateTime, default=datetime.utcnow)
    status      = db.Column(db.String(50), default='unverified')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- LOAD RESOURCES ---
try:
    print("⏳ Loading Species Model (MobileNetV2/Keras)...")
    keras_model = load_model(MODEL_PATH)
    print("✅ Species Model Loaded!")

    print("⏳ Loading Animal Data...")
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        animal_data = json.load(f)
    print("✅ Animal Data Loaded!")

    if os.path.exists(TRAIN_DIR):
        CLASS_NAMES = sorted(os.listdir(TRAIN_DIR))
    else:
        CLASS_NAMES = []
except Exception as e:
    print(f"⚠️ Warning: Keras resources could not be loaded. {e}")
    keras_model = None
    CLASS_NAMES = []

# ============================================================
# RE-ID: LOAD MEGADESCRIPTOR
# Downloads ~300MB on first run from HuggingFace
# ============================================================
print("⏳ Loading MegaDescriptor for Re-ID (downloads on first run ~300MB)...")
try:
    reid_model = timm.create_model(
        "hf-hub:BVRA/MegaDescriptor-L-384",
        pretrained=True,
        num_classes=0       # raw embeddings, no classifier head
    )
    reid_model.to(REID_DEVICE)
    reid_model.eval()
    print("✅ MegaDescriptor Loaded!")
    REID_AVAILABLE = True
except Exception as e:
    print(f"⚠️ MegaDescriptor could not be loaded: {e}")
    reid_model     = None
    REID_AVAILABLE = False

# Transform for MegaDescriptor (384x384)
reid_transform = transforms.Compose([
    transforms.Resize((384, 384)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std= [0.229, 0.224, 0.225])
])

# ============================================================
# RE-ID: GALLERY HELPERS
# ============================================================

def extract_embedding(image_path):
    """Run MegaDescriptor on one image → returns a normalized numpy vector."""
    img    = PILImage.open(image_path).convert("RGB")
    tensor = reid_transform(img).unsqueeze(0).to(REID_DEVICE)
    with torch.no_grad():
        emb = reid_model(tensor)
    emb = F.normalize(emb, p=2, dim=1)
    return emb.squeeze(0).cpu().numpy()


def load_gallery():
    """
    Load or build the gallery of known animal embeddings.

    Gallery folder structure expected:
        Dataset/gallery/
            tiger/
                Tiger_001_Raja/
                    front.jpg
                    left.jpg
                Tiger_002_Shera/
                    front.jpg
            lion/
                Lion_001_Simba/
                    front.jpg

    Returns dict:
        { "tiger": { "Tiger_001_Raja": np.array, ... }, "lion": { ... } }
    """
    # ── Use cache if it exists ──
    if os.path.exists(GALLERY_CACHE):
        with open(GALLERY_CACHE, "r") as f:
            raw = json.load(f)
        gallery = {
            species: {ind: np.array(emb) for ind, emb in individuals.items()}
            for species, individuals in raw.items()
        }
        total = sum(len(v) for v in gallery.values())
        print(f"[Re-ID] Gallery loaded from cache: {total} individuals")
        return gallery

    # ── Build from scratch ──
    gallery = {}
    if not os.path.exists(GALLERY_DIR):
        return gallery

    for species_folder in sorted(os.listdir(GALLERY_DIR)):
        species_path = os.path.join(GALLERY_DIR, species_folder)
        if not os.path.isdir(species_path):
            continue
        gallery[species_folder] = {}

        for ind_folder in sorted(os.listdir(species_path)):
            ind_path = os.path.join(species_path, ind_folder)
            if not os.path.isdir(ind_path):
                continue

            embeddings = []
            for fname in os.listdir(ind_path):
                if fname.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    try:
                        emb = extract_embedding(os.path.join(ind_path, fname))
                        embeddings.append(emb)
                    except Exception as ex:
                        print(f"[Re-ID] Warning: could not process {fname}: {ex}")

            if embeddings:
                avg = np.mean(embeddings, axis=0)
                avg = avg / np.linalg.norm(avg)
                gallery[species_folder][ind_folder] = avg
                print(f"[Re-ID] ✅ {species_folder}/{ind_folder} ({len(embeddings)} photos)")

    # ── Save cache ──
    raw = {
        sp: {ind: emb.tolist() for ind, emb in inds.items()}
        for sp, inds in gallery.items()
    }
    with open(GALLERY_CACHE, "w") as f:
        json.dump(raw, f)
    print(f"[Re-ID] Gallery cached → {GALLERY_CACHE}")
    return gallery


def query_gallery(gallery, species, query_emb, threshold=REID_THRESHOLD):
    """
    Compare query_emb against all known individuals of the given species.

    Returns:
        matched_id  (str or None)  : individual ID if score ≥ threshold
        best_score  (float)        : highest cosine similarity found
        all_scores  (dict)         : { individual_id: score }
    """
    species_lower = species.lower()
    matched_key   = next((k for k in gallery if k.lower() == species_lower), None)

    if not matched_key or not gallery[matched_key]:
        return None, 0.0, {}

    all_scores = {
        ind: round(float(np.dot(query_emb, emb)), 4)
        for ind, emb in gallery[matched_key].items()
    }
    best_match = max(all_scores, key=all_scores.get)
    best_score = all_scores[best_match]

    if best_score >= threshold:
        return best_match, best_score, all_scores
    return None, best_score, all_scores


# ── Build gallery at startup ──
if REID_AVAILABLE:
    GALLERY = load_gallery()
else:
    GALLERY = {}

# ============================================================
# HELPERS
# ============================================================

def save_upload(file):
    """Save an uploaded file under a safe, unique name and return its path."""
    filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    return filepath


def prepare_image(img_path):
    img = image.load_img(img_path, target_size=(224, 224))
    x   = image.img_to_array(img)
    x   = np.expand_dims(x, axis=0) / 255.0
    return x

# =========================================
#  FRONTEND ROUTES
# =========================================

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login-page')
def login_page():
    return render_template('login.html')

@app.route('/register-page')
def register_page():
    return render_template('register.html')

@app.route('/app')
@login_required
def main_app():
    return render_template('app.html', user=current_user)

@app.route('/admin-dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return "Access Denied", 403
    return render_template('admin.html')

# =========================================
#  BACKEND API
# =========================================

@app.route('/register', methods=['POST'])
def register():
    data     = request.json
    username = data.get('username')
    password = data.get('password')
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists"}), 400
    hashed = bcrypt.generate_password_hash(password).decode('utf-8')
    db.session.add(User(username=username, password=hashed))
    db.session.commit()
    return jsonify({"message": "User registered successfully!"}), 201

@app.route('/login', methods=['POST'])
def login():
    data     = request.json
    username = data.get('username')
    password = data.get('password')
    user     = User.query.filter_by(username=username).first()
    if user and bcrypt.check_password_hash(user.password, password):
        login_user(user)
        return jsonify({"message": "Login successful", "role": user.role}), 200
    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/logout', methods=['GET'])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logged out successfully"}), 200

@app.route('/predict', methods=['POST'])
def predict():
    if keras_model is None or not CLASS_NAMES:
        return jsonify({"error": "The species model is not set up. See the README."}), 503
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    filepath = save_upload(file)

    try:
        processed_img = prepare_image(filepath)
        preds         = keras_model.predict(processed_img)
        class_idx     = np.argmax(preds[0])
        confidence    = float(preds[0][class_idx])
        predicted_name = CLASS_NAMES[class_idx]

        if confidence < 0.4:
            result = {
                "status": "uncertain", "prediction": "Unknown",
                "confidence": f"{confidence*100:.2f}%", "message": "Confidence too low."
            }
        else:
            try:
                with open(JSON_PATH, 'r', encoding='utf-8') as f:
                    fresh_data = json.load(f)
                info = next((item for item in fresh_data if item["Name"] == predicted_name), None)
            except Exception as e:
                print(f"Error reloading JSON: {e}")
                info = None

            if info is None:
                info = {"error": "Details not found in database."}
            result = {
                "status": "success", "prediction": predicted_name,
                "confidence": f"{confidence*100:.2f}%", "data": info
            }
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify(result)

@app.route('/tag_sighting', methods=['POST'])
@login_required
def tag_sighting():
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file        = request.files['file']
        animal_name = request.form.get('animal_name')

        try:
            lat_data  = request.form.get('latitude')
            long_data = request.form.get('longitude')
            latitude  = float(lat_data)  if lat_data  else 0.0
            longitude = float(long_data) if long_data else 0.0
        except ValueError:
            latitude = longitude = 0.0

        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        filepath = save_upload(file)

        new_sighting = Sighting(
            user_id=current_user.id, animal_name=animal_name,
            image_path=filepath, latitude=latitude, longitude=longitude,
            status='unverified'
        )
        db.session.add(new_sighting)
        db.session.commit()

        return jsonify({
            "message": "Sighting tagged successfully!",
            "sighting_id": new_sighting.id, "status": "unverified"
        }), 201

    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return jsonify({"error": "Server Error"}), 500

# =========================================
#  ADMIN API
# =========================================

@app.route('/admin/sightings', methods=['GET'])
@login_required
def get_all_sightings():
    if current_user.role != 'admin':
        return jsonify({"error": "Unauthorized"}), 403

    sightings = Sighting.query.order_by(Sighting.timestamp.desc()).all()
    results   = []
    for s in sightings:
        user     = User.query.get(s.user_id)
        username = user.username if user else "Unknown"
        filename = os.path.basename(s.image_path)
        results.append({
            "id": s.id, "animal": s.animal_name,
            "image": f"/uploads/{filename}", "status": s.status,
            "date": s.timestamp.strftime("%Y-%m-%d %H:%M"),
            "user": username, "latitude": s.latitude, "longitude": s.longitude
        })
    return jsonify(results)

@app.route('/admin/verify/<int:sighting_id>', methods=['POST'])
@login_required
def verify_sighting(sighting_id):
    if current_user.role != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    data       = request.json
    new_status = data.get('status')
    sighting   = Sighting.query.get(sighting_id)
    if sighting:
        sighting.status = new_status
        db.session.commit()
        return jsonify({"message": f"Status updated to {new_status}"})
    return jsonify({"error": "Sighting not found"}), 404

from flask import send_from_directory

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/admin-data')
@login_required
def admin_data_page():
    if current_user.role != 'admin':
        return "Access Denied", 403
    return render_template('admin_data.html')

@app.route('/admin/text-data', methods=['GET', 'POST'])
@login_required
def manage_text_data():
    if current_user.role != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    if request.method == 'GET':
        with open(JSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    if request.method == 'POST':
        new_entry = request.json
        with open(JSON_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        data = [item for item in data if item['Name'] != new_entry['Name']]
        data.append(new_entry)
        data.sort(key=lambda x: x['Name'])
        with open(JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        return jsonify({"message": "Data saved successfully!"})

@app.route('/admin/text-data/delete', methods=['POST'])
@login_required
def delete_text_data():
    if current_user.role != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    target_name = request.json.get('name')
    with open(JSON_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    data = [item for item in data if item['Name'] != target_name]
    with open(JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    return jsonify({"message": "Entry deleted."})

@app.route('/profile')
@login_required
def profile():
    user_sightings = Sighting.query.filter_by(user_id=current_user.id).order_by(Sighting.timestamp.desc()).all()
    sightings_data = []
    for s in user_sightings:
        filename = os.path.basename(s.image_path)
        sightings_data.append({
            "animal": s.animal_name,
            "image": f"/uploads/{filename}",
            "date": s.timestamp.strftime("%Y-%m-%d"),
            "status": s.status
        })
    return render_template('profile.html', user=current_user, sightings=sightings_data)

# ============================================================
# ROUTE: RE-ID COMPARE
# Called when admin clicks the "Compare" button
# ============================================================

@app.route('/admin/compare/<int:sighting_id>', methods=['POST'])
@login_required
def compare_sighting(sighting_id):
    """
    Re-ID pipeline for a sighting already in the database.

    Flow:
      1. Load the sighting's saved image from disk
      2. Use the sighting's animal_name as the species (no re-prediction needed)
      3. Extract MegaDescriptor fingerprint
      4. Compare against gallery
      5. Return match result

    Returns JSON:
      {
        "reid_available": true,
        "species": "tiger",
        "is_known": true,
        "matched_id": "Tiger_001_Raja",
        "match_score": 0.91,
        "all_scores": { "Tiger_001_Raja": 0.91, "Tiger_002_Shera": 0.43 },
        "threshold": 0.80
      }
    """
    if current_user.role != 'admin':
        return jsonify({"error": "Unauthorized"}), 403

    if not REID_AVAILABLE:
        return jsonify({
            "reid_available": False,
            "error": "MegaDescriptor not loaded. Check server logs."
        }), 503

    sighting = Sighting.query.get(sighting_id)
    if not sighting:
        return jsonify({"error": "Sighting not found"}), 404

    # ── Resolve image path ──
    image_path = sighting.image_path
    if not os.path.isabs(image_path):
        image_path = os.path.join(os.getcwd(), image_path)

    if not os.path.exists(image_path):
        return jsonify({"error": f"Image file not found: {sighting.image_path}"}), 404

    try:
        species    = sighting.animal_name.lower()
        query_emb  = extract_embedding(image_path)
        matched_id, best_score, all_scores = query_gallery(
            GALLERY, species, query_emb, threshold=REID_THRESHOLD
        )

        return jsonify({
            "reid_available" : True,
            "species"        : species,
            "is_known"       : matched_id is not None,
            "matched_id"     : matched_id,
            "match_score"    : round(best_score, 4),
            "all_scores"     : all_scores,
            "threshold"      : REID_THRESHOLD
        })

    except Exception as e:
        print(f"❌ Re-ID Error: {str(e)}")
        return jsonify({"error": str(e)}), 500


# ============================================================
# ROUTE: RELOAD GALLERY (admin utility)
# Deletes cache and rebuilds gallery from disk.
# Use when you add new animals to the gallery folder.
# ============================================================

@app.route('/admin/reload-gallery', methods=['POST'])
@login_required
def reload_gallery():
    if current_user.role != 'admin':
        return jsonify({"error": "Unauthorized"}), 403

    global GALLERY
    if os.path.exists(GALLERY_CACHE):
        os.remove(GALLERY_CACHE)
        print("[Re-ID] Cache deleted, rebuilding gallery...")

    GALLERY = load_gallery()
    total   = sum(len(v) for v in GALLERY.values())
    return jsonify({
        "message"     : f"Gallery reloaded successfully.",
        "total_animals": total,
        "species"     : {sp: list(inds.keys()) for sp, inds in GALLERY.items()}
    })


# ============================================================
# RUN
# ============================================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=False, port=8081)
