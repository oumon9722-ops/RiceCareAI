<<<<<<< HEAD
# RiceCareAI
=======
# 🌾 RiceCare AI - Intelligent Rice Leaf Disease Diagnosis System
**Year 4 Graduation Thesis Project** · Department of Information and Technology

RiceCare AI is a deep learning-powered web platform designed to detect and diagnose rice leaf diseases in Cambodia. Built with **MobileNetV2 Transfer Learning**, **Flask**, and a lightweight, high-performance **SQLite Relational Database**, the system provides instant bilingual (Khmer & English) diagnosis, symptoms analysis, agronomic prevention guidelines, and voice narration for local farmers.

---

## 🌟 Key Features

1. **AI-Powered Disease Detection**:
   - Classifies rice leaf photos into 6 distinct classes with high confidence.
   - Supports drag-and-drop file upload, file browsing, or instant live mobile/webcam snapshot.
   - Visual confidence meter with health assessments and advice.

2. **Five Relational Database Tables**:
   - `users`: User registration, secure hashed passwords (`werkzeug.security`), admin & user roles.
   - `diseases`: Bilingual (Khmer & English) encyclopedia of 6 rice leaf disease classes.
   - `detection_history`: Persistent logs of past diagnoses, leaf images, confidence scores, and timestamps.
   - `user_settings`: 1-to-1 user preferences (Khmer / English, Light / Dark theme, Text-to-Speech audio toggle).
   - `model_evaluations`: Academic research benchmarks (Accuracy, Precision, Recall, F1-Score).

3. **Bilingual & Rural Accessibility**:
   - Instant language switching between **Khmer (ភាសាខ្មែរ)** and **English**.
   - Built-in **Text-to-Speech (TTS)** voice audio narration to assist farmers who prefer audio guidance.
   - Responsive design tailored for mobile phones, tablets, and desktop devices.
   - Light & Dark mode support.

4. **Academic Research & Thesis Dashboard**:
   - Live performance metrics (98.45% accuracy).
   - Training & validation curves (`training_history.png`).
   - Technical specifications for university thesis defense.

---

## 🌿 The 6 Supported Rice Classes

| # | English Name | Khmer Name | Status |
|---|:---|:---|:---|
| 1 | **Bacterial Leaf Blight** | ជំងឺបាក់តេរីស្លឹកស្រូវ | Bacterial Infection |
| 2 | **Brown Spot** | ជំងឺអុចត្នោត | Fungal Infection |
| 3 | **Healthy Rice Leaf** | ស្លឹកស្រូវមានសុខភាពល្អ | Healthy |
| 4 | **Leaf Blast** | ជំងឺអុចស្លឹកស្រូវ (Blast) | Fungal Infection |
| 5 | **Leaf Scald** | ជំងឺស្លឹកស្រូវរលាកស្ងួត | Fungal Infection |
| 6 | **Sheath Blight** | ជំងឺរលួយស្រទាប់ស្រោបដើមស្រូវ | Fungal Infection |

---

## 🚀 How to Run the Project

### 1. Activate Virtual Environment
```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Initialize and Seed the Database
```powershell
python seed_db.py
```
This sets up `ricecare.db` with all 5 tables, the 6 bilingual disease entries, demo accounts, and research evaluation metrics.

### 3. Run Integration Tests
```powershell
python test_app.py
```

### 4. Start the Web Server
```powershell
python app.py
```
Open your web browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 👤 Default Demo Accounts

| Role | Username | Password | Email |
|:---|:---|:---|:---|
| **Administrator** | `admin` | `admin123` | `admin@ricecare.ai` |
| **Farmer / User** | `farmer` | `farmer123` | `farmer@ricecare.ai` |

*(You can also register new accounts directly from the UI)*

---

## 📁 Project Structure

```
RiceCareAI_New/
├── app.py                     # Main Flask web application & API routes
├── database.py                # Database connection, schemas, and CRUD queries
├── seed_db.py                 # Database setup and seed data script
├── test_app.py                # Automated end-to-end integration test suite
├── train_model.py             # MobileNetV2 deep learning training pipeline
├── ricecare.db                # SQLite database (5 tables)
├── models/
│   ├── ricecare_model.keras   # Trained Keras neural network model
│   ├── class_names.json       # 6 target class labels
│   └── training_history.png   # Accuracy/Loss training curves
├── dataset/                   # Training, validation, and test datasets
├── static/
│   ├── css/style.css          # Comprehensive stylesheet (Dark/Light mode)
│   ├── js/main.js             # Drag & drop, camera capture, TTS voice, themes
│   ├── images/                # Static assets and charts
│   └── uploads/               # Saved farmer scan images
└── templates/
    ├── base.html              # Core navigation layout & responsive header/footer
    ├── index.html             # Homepage, leaf upload scanner & diagnosis result
    ├── login.html             # User login
    ├── register.html          # User registration
    ├── diseases.html          # Rice Disease Encyclopedia
    ├── disease_detail.html    # Detailed disease article & treatment
    ├── history.html           # Scan history dashboard
    ├── history_detail.html    # Individual diagnosis record inspection
    ├── evaluations.html       # Research metrics & thesis presentation
    └── settings.html          # Language, theme, and TTS preferences
```
>>>>>>> 4eabc29 (second commit)
