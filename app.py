
import json
from pathlib import Path

import numpy as np
import tensorflow as tf

from flask import Flask, render_template, request
from PIL import Image, UnidentifiedImageError
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "ricecare_model.keras"
CLASS_NAMES_PATH = BASE_DIR / "models" / "class_names.json"

IMAGE_SIZE = (224, 224)
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Load the trained model and class names
model = tf.keras.models.load_model(MODEL_PATH)

with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as file:
    class_names = json.load(file)


# Basic information for the website
disease_info = {
    "Bacterial Leaf Blight": {
        "khmer": "ជំងឺបាក់តេរីស្លឹកស្រូវ",
        "symptoms": "ស្លឹកអាចមានស្នាមលឿងចាប់ពីចុង ឬគែមស្លឹក ហើយស្ងួតបន្តិចម្តងៗ។",
        "prevention": "ប្រើពូជធន់នឹងជំងឺ គ្រប់គ្រងជីអាសូត និងទឹកឱ្យសមស្រប ហើយប្រើវិធីគ្រប់គ្រងដែលបានណែនាំក្នុងតំបន់។",
    },
    "Brown Spot": {
        "khmer": "ជំងឺអុចត្នោត",
        "symptoms": "មានស្នាមអុចពណ៌ត្នោតលើស្លឹក ដែលអាចមានរាងមូល ឬរាងពងក្រពើ។",
        "prevention": "ប្រើពូជមានសុខភាពល្អ កែលម្អជីជាតិដី និងគ្រប់គ្រងជីឱ្យមានតុល្យភាព។",
    },
    "Healthy Rice Leaf": {
        "khmer": "ស្លឹកស្រូវមានសុខភាពល្អ",
        "symptoms": "ស្លឹកមើលទៅមានពណ៌បៃតង និងមិនឃើញស្នាមជំងឺច្បាស់លាស់ក្នុងរូបភាព។",
        "prevention": "បន្តថែទាំស្រូវឱ្យបានត្រឹមត្រូវ និងតាមដានសញ្ញាជំងឺជាប្រចាំ។",
    },
    "Leaf Blast": {
        "khmer": "ជំងឺអុចស្លឹកស្រូវ (Blast)",
        "symptoms": "អាចមានស្នាមដំបៅរាងវែង ដូចគ្រាប់ភ្នែក និងមានពណ៌ប្រផេះនៅកណ្ដាល។",
        "prevention": "ប្រើពូជធន់នឹងជំងឺ គ្រប់គ្រងជីអាសូត និងអនុវត្តវិធីការពារដែលសមស្របតាមការណែនាំកសិកម្មក្នុងតំបន់។",
    },
    "Leaf scald": {
        "khmer": "ជំងឺស្លឹកស្រូវរលាកស្ងួត (Leaf scald)",
        "symptoms": "អាចមានស្នាមរលាកពណ៌ស្លេក ឬត្នោតចាប់ពីចុងស្លឹក និងរាលដាលតាមស្លឹក។",
        "prevention": "ប្រើពូជមានសុខភាពល្អ គ្រប់គ្រងជីឱ្យសមស្រប និងតាមដានស្រូវនៅពេលមានលក្ខខណ្ឌអំណោយផលដល់ជំងឺ។",
    },
    "Sheath Blight": {
        "khmer": "ជំងឺរលួយស្រទាប់ស្រោបដើមស្រូវ",
        "symptoms": "អាចមានស្នាមពណ៌បៃតងប្រផេះ ឬត្នោតលើស្រទាប់ស្រោបដើម និងអាចរាលដាលទៅស្លឹក។",
        "prevention": "កុំប្រើជីអាសូតលើសកម្រិត គ្រប់គ្រងដង់ស៊ីតេដំណាំ និងតាមដានស្រទាប់ស្រោបដើមស្រូវ។",
    },
}


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None

    if request.method == "POST":
        uploaded_file = request.files.get("image")

        if not uploaded_file or not uploaded_file.filename:
            error = "សូមជ្រើសរើសរូបភាពស្លឹកស្រូវជាមុនសិន។"

        elif Path(uploaded_file.filename).suffix.lower() not in ALLOWED_EXTENSIONS:
            error = "សូមប្រើរូបភាព JPG, JPEG, PNG, BMP ឬ WEBP។"

        else:
            try:
                with Image.open(uploaded_file.stream) as source_image:
                    image = source_image.convert("RGB")
                    image = image.resize(IMAGE_SIZE)

                image_array = np.asarray(image, dtype=np.float32)
                image_array = preprocess_input(image_array)
                image_array = np.expand_dims(image_array, axis=0)

                predictions = model.predict(image_array, verbose=0)[0]
                predicted_index = int(np.argmax(predictions))
                predicted_class = class_names[predicted_index]

                result = {
                    "class_name": predicted_class,
                    "confidence": float(predictions[predicted_index]) * 100,
                    "info": disease_info.get(predicted_class, {}),
                }

            except (UnidentifiedImageError, OSError, ValueError):
                error = "មិនអាចអានរូបភាពនេះបានទេ។ សូមសាកល្បងរូបភាពផ្សេង។"

    return render_template(
        "index.html",
        result=result,
        error=error,
    )


@app.errorhandler(413)
def file_too_large(error):
    return (
        "រូបភាពធំពេក។ សូមប្រើរូបភាពដែលមានទំហំតិចជាង 10 MB។",
        413,
    )


if __name__ == "__main__":
    app.run(debug=True)
