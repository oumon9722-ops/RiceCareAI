import os
import json
import uuid
from pathlib import Path
import numpy as np
from PIL import Image, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent
# Set local Keras cache directory to ensure permissions within workspace
os.environ["KERAS_HOME"] = str(BASE_DIR / ".keras")

import tensorflow as tf
# pyrefly: ignore[missing-import]
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
)

import database as db

# Initialize Flask application
app = Flask(__name__)
app.secret_key = "ricecare-ai-graduation-key-2026-secure-session"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB limit
app.config["UPLOAD_FOLDER"] = BASE_DIR / "static" / "uploads"
app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)

# Configuration & Paths
MODEL_PATH = BASE_DIR / "models" / "ricecare_model.keras"
CLASS_NAMES_PATH = BASE_DIR / "models" / "class_names.json"
IMAGE_SIZE = (224, 224)
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Initialize database and seed default tables if needed
db.init_db()
db.seed_default_data()

# Load trained deep learning model and class labels
print("⏳ Loading RiceCare AI MobileNetV2 Deep Learning model...")
model = tf.keras.models.load_model(MODEL_PATH)
with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
    class_names = json.load(f)
print(f"✅ Model loaded successfully! Classes: {class_names}")


# ==========================================
# CONTEXT PROCESSOR & SESSION HOOKS
# ==========================================
@app.before_request
def ensure_session_defaults():
    """Ensures language and theme are set in session."""
    if "lang" not in session:
        session["lang"] = "km"  # Default Khmer
    if "theme" not in session:
        session["theme"] = "light"


@app.context_processor
def inject_global_data():
    """Provides common data to all templates."""
    return {
        "supported_diseases": db.get_all_diseases(),
    }


# ==========================================
# 1. CORE DETECTION & SCANNER ROUTE
# ==========================================
@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        uploaded_file = request.files.get("image")

        if not uploaded_file or not uploaded_file.filename:
            flash(
                "សូមជ្រើសរើសរូបភាពស្លឹកស្រូវជាមុនសិន។"
                if session.get("lang") != "en"
                else "Please select a rice leaf image first.",
                "warning",
            )
            return redirect(url_for("index"))

        file_ext = Path(uploaded_file.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            flash(
                "សូមប្រើរូបភាព JPG, JPEG, PNG, BMP ឬ WEBP។"
                if session.get("lang") != "en"
                else "Supported file types are JPG, JPEG, PNG, BMP, WEBP.",
                "danger",
            )
            return redirect(url_for("index"))

        try:
            # Generate unique safe filename and save to static/uploads/
            unique_filename = f"leaf_{uuid.uuid4().hex[:12]}{file_ext}"
            save_path = app.config["UPLOAD_FOLDER"] / unique_filename

            with Image.open(uploaded_file.stream) as source_image:
                image_rgb = source_image.convert("RGB")
                # Save original for user display & history record
                image_rgb.save(save_path, quality=95)

                # Preprocess for MobileNetV2
                resized = image_rgb.resize(IMAGE_SIZE)
                image_array = np.asarray(resized, dtype=np.float32)
                image_array = preprocess_input(image_array)
                image_array = np.expand_dims(image_array, axis=0)

            # Predict with neural network
            predictions = model.predict(image_array, verbose=0)[0]
            predicted_index = int(np.argmax(predictions))
            predicted_class = class_names[predicted_index]
            confidence = float(predictions[predicted_index]) * 100

            # Match with disease knowledge base
            disease_record = db.get_disease_by_name(predicted_class)
            disease_id = disease_record["id"] if disease_record else 1

            # Save to Table 3: detection_history
            user_id = session.get("user_id")
            relative_image_path = f"uploads/{unique_filename}"
            db.save_detection(
                disease_id=disease_id,
                image_path=relative_image_path,
                confidence=confidence,
                user_id=user_id,
            )

            result = {
                "class_name": predicted_class,
                "confidence": confidence,
                "disease": disease_record,
                "image_url": url_for("static", filename=relative_image_path),
            }

            flash(
                "ការវិភាគ AI ត្រូវបានបញ្ចប់ដោយជោគជ័យ!"
                if session.get("lang") != "en"
                else "AI analysis completed successfully!",
                "success",
            )

        except (UnidentifiedImageError, OSError, ValueError) as err:
            flash(
                f"មិនអាចអានរូបភាពបានឡើយ៖ {str(err)}"
                if session.get("lang") != "en"
                else f"Could not process image: {str(err)}",
                "danger",
            )

    return render_template("index.html", result=result)


@app.route("/detect")
def detect():
    """Redirect to homepage scanner section."""
    return redirect(url_for("index", _anchor="scanner"))


# ==========================================
# 2. ENCYCLOPEDIA & DISEASE DETAILS
# ==========================================
@app.route("/diseases")
def diseases_list():
    diseases = db.get_all_diseases()
    return render_template("diseases.html", diseases=diseases)


@app.route("/disease/<int:disease_id>")
def disease_detail(disease_id):
    disease = db.get_disease_by_id(disease_id)
    if not disease:
        flash("រកមិនឃើញព័ត៌មានជំងឺនេះឡើយ។", "warning")
        return redirect(url_for("diseases_list"))
    return render_template("disease_detail.html", disease=disease)


# ==========================================
# 3. DETECTION HISTORY MANAGEMENT
# ==========================================
@app.route("/history")
def history():
    user_id = session.get("user_id")
    is_admin = session.get("role") == "admin"

    # Admin sees all detections; logged-in user sees their own; guest sees recent public/guest scans
    if is_admin:
        detections = db.get_detections()
    elif user_id:
        detections = db.get_detections(user_id=user_id)
    else:
        detections = db.get_detections(limit=15)

    return render_template("history.html", detections=detections)


@app.route("/history/<int:detection_id>")
def history_detail(detection_id):
    item = db.get_detection_by_id(detection_id)
    if not item:
        flash("រកមិនឃើញកំណត់ត្រានេះឡើយ។", "warning")
        return redirect(url_for("history"))
    return render_template("history_detail.html", item=item)


@app.route("/history/delete/<int:detection_id>", methods=["POST"])
def delete_history_item(detection_id):
    user_id = session.get("user_id")
    is_admin = session.get("role") == "admin"

    if not user_id and not is_admin:
        flash("សូមចូលគណនីជាមុនសិន។", "warning")
        return redirect(url_for("login"))

    success = db.delete_detection(detection_id, user_id=user_id, is_admin=is_admin)
    if success:
        flash("បានលុបកំណត់ត្រាដោយជោគជ័យ។", "success")
    else:
        flash("មិនមានសិទ្ធិលុបកំណត់ត្រានេះឡើយ។", "danger")

    return redirect(url_for("history"))


# ==========================================
# 4. RESEARCH & MODEL EVALUATIONS (Table 5)
# ==========================================
@app.route("/evaluations")
def evaluations():
    evals = db.get_evaluations()
    stats = db.get_detection_stats()
    return render_template("evaluations.html", evaluations=evals, stats=stats)


# ==========================================
# 5. USER SETTINGS & ACCESSIBILITY (Table 4)
# ==========================================
@app.route("/settings", methods=["GET", "POST"])
def settings():
    user_id = session.get("user_id")

    if request.method == "POST":
        new_lang = request.form.get("language", "km")
        new_theme = request.form.get("theme", "light")
        new_voice = 1 if request.form.get("voice_enabled") else 0

        session["lang"] = new_lang
        session["theme"] = new_theme

        if user_id:
            db.update_user_settings(
                user_id=user_id,
                language=new_lang,
                theme=new_theme,
                voice_enabled=new_voice,
            )

        flash(
            "បានរក្សាទុកការកំណត់ដោយជោគជ័យ!"
            if new_lang != "en"
            else "Preferences updated successfully!",
            "success",
        )
        return redirect(url_for("settings"))

    # Load current preferences
    if user_id:
        user_settings = db.get_user_settings(user_id)
    else:
        user_settings = {
            "language": session.get("lang", "km"),
            "theme": session.get("theme", "light"),
            "voice_enabled": 1,
        }

    return render_template("settings.html", settings=user_settings)


@app.route("/switch-language/<lang>")
def switch_language(lang):
    """Quick 1-click language switcher in navbar."""
    if lang in ("km", "en"):
        session["lang"] = lang
        user_id = session.get("user_id")
        if user_id:
            db.update_user_settings(user_id=user_id, language=lang)
    referrer = request.referrer or url_for("index")
    return redirect(referrer)


@app.route("/api/set-preference", methods=["POST"])
def api_set_preference():
    """Asynchronous preference update for theme & voice."""
    data = request.get_json(silent=True) or {}
    user_id = session.get("user_id")

    theme = data.get("theme")
    if theme in ("light", "dark"):
        session["theme"] = theme

    if user_id and theme:
        db.update_user_settings(user_id=user_id, theme=theme)

    return jsonify({"status": "success"})


# ==========================================
# 6. USER AUTHENTICATION (Table 1)
# ==========================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if len(username) < 3:
            flash("ឈ្មោះគណនីត្រូវមានយ៉ាងតិច ៣ តួ។", "warning")
            return redirect(url_for("register"))

        if "@" not in email:
            flash("សូមបញ្ចូលអ៊ីមែលឱ្យបានត្រឹមត្រូវ។", "warning")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("ពាក្យសម្ងាត់ត្រូវមានយ៉ាងតិច ៦ តួ។", "warning")
            return redirect(url_for("register"))

        if password != confirm:
            flash("ពាក្យសម្ងាត់ទាំងពីរមិនដូចគ្នាឡើយ។", "warning")
            return redirect(url_for("register"))

        if db.get_user_by_username(username):
            flash("ឈ្មោះគណនីនេះត្រូវបានប្រើប្រាស់រួចហើយ។", "danger")
            return redirect(url_for("register"))

        if db.get_user_by_email(email):
            flash("អ៊ីមែលនេះត្រូវបានចុះឈ្មោះរួចហើយ។", "danger")
            return redirect(url_for("register"))

        # Create user and default settings
        user_id = db.create_user(username, email, password, role="user")

        # Auto login
        session["user_id"] = user_id
        session["username"] = username
        session["role"] = "user"
        session["lang"] = "km"
        session["theme"] = "light"

        flash("ចុះឈ្មោះគណនីថ្មីដោយជោគជ័យ! សូមស្វាគមន៍មកកាន់ RiceCare AI។", "success")
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("index"))

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        user = db.authenticate_user(identifier, password)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            # Load persistent settings
            settings = db.get_user_settings(user["id"])
            if settings:
                session["lang"] = settings["language"]
                session["theme"] = settings["theme"]

            flash(f"សូមស្វាគមន៍មកវិញ, {user['username']}!", "success")
            return redirect(url_for("index"))
        else:
            flash("ឈ្មោះគណនី ឬពាក្យសម្ងាត់មិនត្រឹមត្រូវឡើយ។", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("លោកអ្នកបានចាកចេញពីគណនីដោយជោគជ័យ។", "info")
    return redirect(url_for("index"))


@app.route("/api/upload-audio/<int:disease_id>", methods=["POST"])
def upload_audio(disease_id):
    """Uploads or saves a recorded voice file for a disease class."""
    if "audio" not in request.files:
        return jsonify({"success": False, "error": "No audio file provided"}), 400

    audio_file = request.files["audio"]
    audio_dir = BASE_DIR / "static" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    target_path = audio_dir / f"disease_{disease_id}.mp3"
    audio_file.save(str(target_path))

    return jsonify({
        "success": True,
        "message": f"Audio saved for disease #{disease_id}",
        "url": url_for("static", filename=f"audio/disease_{disease_id}.mp3"),
    })


# ==========================================
# 7. REST API ENDPOINT (For Mobile or AJAX)
# ==========================================
@app.route("/api/predict", methods=["POST"])
def api_predict():
    uploaded_file = request.files.get("image")
    if not uploaded_file:
        return jsonify({"error": "No image provided"}), 400

    try:
        with Image.open(uploaded_file.stream) as source_image:
            image_rgb = source_image.convert("RGB")
            resized = image_rgb.resize(IMAGE_SIZE)
            image_array = np.asarray(resized, dtype=np.float32)
            image_array = preprocess_input(image_array)
            image_array = np.expand_dims(image_array, axis=0)

        predictions = model.predict(image_array, verbose=0)[0]
        predicted_index = int(np.argmax(predictions))
        predicted_class = class_names[predicted_index]
        confidence = float(predictions[predicted_index]) * 100

        disease_record = db.get_disease_by_name(predicted_class)

        return jsonify({
            "success": True,
            "predicted_class": predicted_class,
            "confidence": round(confidence, 2),
            "disease_info": dict(disease_record) if disease_record else None,
        })
    except Exception as err:
        return jsonify({"error": str(err)}), 500


# ==========================================
# ERROR HANDLERS
# ==========================================
@app.errorhandler(413)
def file_too_large(error):
    flash("រូបភាពធំពេក។ សូមប្រើរូបភាពដែលមានទំហំតិចជាង 10 MB។", "warning")
    return redirect(url_for("index"))


@app.errorhandler(404)
def not_found(error):
    return (
        render_template(
            "base.html",
        ),
        404,
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
