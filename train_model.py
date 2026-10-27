
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras import layers, models


# =========================
# 1. CONFIGURATION
# =========================
DATASET_DIR = Path("dataset")
MODEL_DIR = Path("models")

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 10
SEED = 42

MODEL_DIR.mkdir(parents=True, exist_ok=True)

tf.keras.utils.set_random_seed(SEED)


# =========================
# 2. LOAD DATASET
# =========================
image_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

if not DATASET_DIR.exists():
    raise FileNotFoundError("Dataset folder was not found!")

class_names = sorted(
    folder.name
    for folder in DATASET_DIR.iterdir()
    if folder.is_dir()
)

if len(class_names) != 6:
    raise ValueError(
        f"Expected 6 classes, but found {len(class_names)}: "
        f"{class_names}"
    )

file_paths = []
labels = []

for label, class_name in enumerate(class_names):
    class_folder = DATASET_DIR / class_name

    files = [
        path for path in class_folder.rglob("*")
        if path.is_file()
        and path.suffix.lower() in image_extensions
    ]

    if len(files) < 10:
        raise ValueError(
            f"Not enough images in '{class_name}': {len(files)}"
        )

    print(f"{class_name}: {len(files)} images")

    for path in files:
        file_paths.append(str(path))
        labels.append(label)

file_paths = np.array(file_paths)
labels = np.array(labels)

print(f"\nTotal images: {len(file_paths)}")
print(f"Classes: {class_names}")


# =========================
# 3. SPLIT DATASET
# Train 70%, Validation 15%, Test 15%
# =========================
train_paths, temp_paths, train_labels, temp_labels = (
    train_test_split(
        file_paths,
        labels,
        test_size=0.30,
        random_state=SEED,
        stratify=labels,
    )
)

val_paths, test_paths, val_labels, test_labels = (
    train_test_split(
        temp_paths,
        temp_labels,
        test_size=0.50,
        random_state=SEED,
        stratify=temp_labels,
    )
)

print("\nDataset split:")
print(f"Training:   {len(train_paths)} images")
print(f"Validation: {len(val_paths)} images")
print(f"Testing:    {len(test_paths)} images")


# =========================
# 4. CREATE TF.DATA PIPELINE
# =========================
AUTOTUNE = tf.data.AUTOTUNE


def load_image(path, label):
    image_bytes = tf.io.read_file(path)

    image = tf.io.decode_image(
        image_bytes,
        channels=3,
        expand_animations=False,
    )

    image.set_shape([None, None, 3])

    image = tf.image.resize(image, IMAGE_SIZE)
    image = preprocess_input(image)

    return image, label


def create_dataset(paths, dataset_labels, training=False):
    dataset = tf.data.Dataset.from_tensor_slices(
        (paths, dataset_labels)
    )

    if training:
        dataset = dataset.shuffle(
            buffer_size=len(paths),
            seed=SEED,
        )

    dataset = dataset.map(
        load_image,
        num_parallel_calls=AUTOTUNE,
    )

    dataset = dataset.batch(BATCH_SIZE)
    dataset = dataset.prefetch(AUTOTUNE)

    return dataset


train_ds = create_dataset(
    train_paths, train_labels, training=True
)

val_ds = create_dataset(
    val_paths, val_labels
)

test_ds = create_dataset(
    test_paths, test_labels
)


# =========================
# 5. BUILD AI MODEL
# =========================
augmentation = models.Sequential([
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.08),
    layers.RandomZoom(0.10),
], name="data_augmentation")

base_model = MobileNetV2(
    input_shape=(224, 224, 3),
    include_top=False,
    weights="imagenet",
)

# Freeze pretrained layers for initial training
base_model.trainable = False

inputs = layers.Input(shape=(224, 224, 3))

x = augmentation(inputs)

x = base_model(x, training=False)

x = layers.GlobalAveragePooling2D()(x)

x = layers.Dropout(0.30)(x)

outputs = layers.Dense(
    len(class_names),
    activation="softmax",
)(x)

model = models.Model(inputs, outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=0.001
    ),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"],
)

model.summary()


# =========================
# 6. TRAIN MODEL
# =========================
model_path = MODEL_DIR / "ricecare_model.keras"

callbacks = [
    tf.keras.callbacks.ModelCheckpoint(
        filepath=str(model_path),
        monitor="val_accuracy",
        save_best_only=True,
        verbose=1,
    ),
    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
        restore_best_weights=True,
        verbose=1,
    ),
]

history = model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    callbacks=callbacks,
)


# =========================
# 7. SAVE CLASS NAMES
# =========================
with open(
    MODEL_DIR / "class_names.json",
    "w",
    encoding="utf-8",
) as file:
    json.dump(class_names, file, ensure_ascii=False, indent=4)


# Save the final model state after early stopping
model.save(model_path)


# =========================
# 8. EVALUATE ON TEST DATA
# =========================
print("\nEvaluating on unseen test images...")

test_loss, test_accuracy = model.evaluate(
    test_ds,
    verbose=1,
)

print(f"\nTest Loss: {test_loss:.4f}")
print(f"Test Accuracy: {test_accuracy * 100:.2f}%")


# =========================
# 9. CLASSIFICATION REPORT
# =========================
y_true = []
y_pred = []

for images, batch_labels in test_ds:
    predictions = model.predict(images, verbose=0)

    y_true.extend(batch_labels.numpy().tolist())
    y_pred.extend(
        np.argmax(predictions, axis=1).tolist()
    )

print("\nClassification Report:")
print(
    classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
        target_names=class_names,
        zero_division=0,
    )
)

print("Confusion Matrix:")
print(
    confusion_matrix(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
    )
)


# =========================
# 10. SAVE TRAINING CHART
# =========================
plt.figure(figsize=(10, 4))

plt.subplot(1, 2, 1)
plt.plot(history.history["accuracy"], label="Training")
plt.plot(history.history["val_accuracy"], label="Validation")
plt.title("Model Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history["loss"], label="Training")
plt.plot(history.history["val_loss"], label="Validation")
plt.title("Model Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.legend()

plt.tight_layout()
plt.savefig(
    MODEL_DIR / "training_history.png",
    dpi=150,
)
plt.close()

print("\nTraining completed!")
print(f"Model saved to: {model_path}")
print(f"Class names saved to: {MODEL_DIR / 'class_names.json'}")
print(f"Chart saved to: {MODEL_DIR / 'training_history.png'}")
