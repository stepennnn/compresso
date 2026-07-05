from PIL import Image
import os

def compress_image(input_path, output_path, quality=40):
    img = Image.open(input_path)

    # Convert RGBA menjadi RGB supaya JPEG tidak error
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    img.save(
        output_path,
        "JPEG",
        optimize=True,
        quality=quality
    )

    return output_path