
from pathlib import Path

dataset_path = Path("dataset")
image_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

total_images = 0

for folder in sorted(dataset_path.iterdir()):
    if folder.is_dir():
        count = sum(
            1
            for file in folder.rglob("*")
            if file.is_file()
            and file.suffix.lower() in image_extensions
        )

        total_images += count
        print(f"{folder.name}: {count} images")

print("-" * 40)
print(f"Total images: {total_images}")
