from flask import Flask, render_template, request, send_file, redirect, url_for, flash
import os
import json
from werkzeug.utils import secure_filename
from PIL import Image
from compressor import compress_image, compress_audio, compress_video

app = Flask(__name__)
app.secret_key = "compresso_secret_key"

UPLOAD_FOLDER = os.path.join("static", "uploads")
COMPRESSED_FOLDER = os.path.join("static", "compressed")
CONFIG_FILE = "config.json"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(COMPRESSED_FOLDER, exist_ok=True)

# Default Config
DEFAULT_CONFIG = {
    "default_roast": "medium",
    "theme": "latte",
    "download_location": "/Users/alex/Downloads/Compresso",
    "format_image": "JPG",
    "format_audio": "MP3",
    "format_video": "MP4"
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_CONFIG

def save_config(config):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        print(f"Error saving config: {e}")

def format_size(size_bytes):
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"

@app.route("/")
def landing():
    return render_template("landing.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/image", methods=["GET", "POST"])
def image():
    config = load_config()
    if request.method == "POST":
        if "image" not in request.files:
            flash("No file part", "error")
            return redirect(request.url)
            
        file = request.files["image"]
        if file.filename == "":
            flash("No selected file", "error")
            return redirect(request.url)
            
        # File Validation
        allowed_extensions = {".png", ".jpg", ".jpeg", ".webp"}
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in allowed_extensions:
            flash("Invalid format. Allowed formats: PNG, JPG, JPEG, WEBP", "error")
            return redirect(request.url)
            
        # Save original file
        filename = secure_filename(file.filename)
        input_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(input_path)
        
        # Get target roast & quality
        roast = request.form.get("roast", config.get("default_roast", "medium"))
        quality_map = {"light": 95, "medium": 75, "dark": 45}
        quality = quality_map.get(roast, 75)
        
        # Define target format and output path
        target_format = config.get("format_image", "JPG").lower()
        if target_format == "jpg":
            target_format = "jpeg"
        
        compressed_filename = "compressed_" + os.path.splitext(filename)[0] + "." + target_format
        output_path = os.path.join(COMPRESSED_FOLDER, compressed_filename)
        
        try:
            # Pillow image info before compression
            img_before = Image.open(input_path)
            width, height = img_before.size
            dimensions = f"{width} x {height} px"
            format_before = img_before.format or ext[1:].upper()
            
            # Compress
            compress_image(input_path, output_path, quality=quality)
            
            # File Info After
            original_bytes = os.path.getsize(input_path)
            compressed_bytes = os.path.getsize(output_path)
            
            original_size = format_size(original_bytes)
            compressed_size = format_size(compressed_bytes)
            
            ratio = original_bytes / compressed_bytes if compressed_bytes > 0 else 1.0
            space_saved = (original_bytes - compressed_bytes) / original_bytes * 100 if original_bytes > 0 else 0.0
            
            compression_ratio = f"{ratio:.1f}x"
            space_saved_str = f"{space_saved:.1f}%"
            
            original_url = url_for('static', filename='uploads/' + filename)
            compressed_url = url_for('static', filename='compressed/' + compressed_filename)
            
            return render_template(
                "image.html",
                filename=filename,
                format=format_before,
                original_size=original_size,
                dimensions=dimensions,
                compressed_size=compressed_size,
                compression_ratio=compression_ratio,
                space_saved=space_saved_str,
                original_url=original_url,
                compressed_url=compressed_url,
                roast=roast
            )
        except Exception as e:
                flash(f"Compression failed: {str(e)}", "error")
                return redirect(request.url)
            
    return render_template("image.html", roast=config.get("default_roast", "medium"))

@app.route("/audio", methods=["GET", "POST"])
def audio():
    config = load_config()
    if request.method == "POST":
        if "audio" not in request.files:
            flash("No file part", "error")
            return redirect(request.url)
            
        file = request.files["audio"]
        if file.filename == "":
            flash("No selected file", "error")
            return redirect(request.url)
            
        allowed_extensions = {".mp3", ".wav", ".aac", ".ogg", ".m4a"}
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in allowed_extensions:
            flash("Invalid format. Allowed formats: MP3, WAV, AAC, OGG, M4A", "error")
            return redirect(request.url)
            
        filename = secure_filename(file.filename)
        input_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(input_path)
        
        roast = request.form.get("roast", "medium")  # light/medium/dark (representing high/medium/low)
        
        target_format = config.get("format_audio", "MP3").lower()
        compressed_filename = "compressed_" + os.path.splitext(filename)[0] + "." + target_format
        output_path = os.path.join(COMPRESSED_FOLDER, compressed_filename)
        
        try:
            compress_audio(input_path, output_path, quality_roast=roast)
            
            original_bytes = os.path.getsize(input_path)
            compressed_bytes = os.path.getsize(output_path)
            
            original_size = format_size(original_bytes)
            compressed_size = format_size(compressed_bytes)
            
            ratio = original_bytes / compressed_bytes if compressed_bytes > 0 else 1.0
            space_saved = (original_bytes - compressed_bytes) / original_bytes * 100 if original_bytes > 0 else 0.0
            
            compression_ratio = f"{ratio:.1f}x"
            space_saved_str = f"{space_saved:.1f}%"
            
            compressed_url = url_for('static', filename='compressed/' + compressed_filename)
            
            return render_template(
                "audio.html",
                filename=filename,
                format=ext[1:].upper(),
                original_size=original_size,
                compressed_size=compressed_size,
                compression_ratio=compression_ratio,
                space_saved=space_saved_str,
                compressed_url=compressed_url,
                roast=roast
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            flash(f"Compression failed: {str(e)}", "error")
            return redirect(request.url)

    return render_template("audio.html")

@app.route("/video", methods=["GET", "POST"])
def video():
    config = load_config()
    if request.method == "POST":
        if "video" not in request.files:
            flash("No file part", "error")
            return redirect(request.url)
            
        file = request.files["video"]
        if file.filename == "":
            flash("No selected file", "error")
            return redirect(request.url)
            
        allowed_extensions = {".mp4", ".mov", ".avi", ".mkv"}
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in allowed_extensions:
            flash("Invalid format. Allowed formats: MP4, MOV, AVI, MKV", "error")
            return redirect(request.url)
            
        filename = secure_filename(file.filename)
        input_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(input_path)
        
        resolution = request.form.get("resolution", "720p")
        bitrate = request.form.get("bitrate", "medium")
        
        target_format = config.get("format_video", "MP4").lower()
        compressed_filename = "compressed_" + os.path.splitext(filename)[0] + "." + target_format
        output_path = os.path.join(COMPRESSED_FOLDER, compressed_filename)
        
        try:
            compress_video(input_path, output_path, resolution=resolution, bitrate_level=bitrate)
            
            original_bytes = os.path.getsize(input_path)
            compressed_bytes = os.path.getsize(output_path)
            
            original_size = format_size(original_bytes)
            compressed_size = format_size(compressed_bytes)
            
            ratio = original_bytes / compressed_bytes if compressed_bytes > 0 else 1.0
            space_saved = (original_bytes - compressed_bytes) / original_bytes * 100 if original_bytes > 0 else 0.0
            
            compression_ratio = f"{ratio:.1f}x"
            space_saved_str = f"{space_saved:.1f}%"
            
            compressed_url = url_for('static', filename='compressed/' + compressed_filename)
            
            return render_template(
                "video.html",
                filename=filename,
                format=ext[1:].upper(),
                original_size=original_size,
                compressed_size=compressed_size,
                compression_ratio=compression_ratio,
                space_saved=space_saved_str,
                compressed_url=compressed_url,
                resolution=resolution,
                bitrate=bitrate
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            flash(f"Compression failed: {str(e)}", "error")
            return redirect(request.url)

    return render_template("video.html")

@app.route("/settings", methods=["GET", "POST"])
def settings():
    config = load_config()
    if request.method == "POST":
        # Form submittals
        config["default_roast"] = request.form.get("default_roast", config["default_roast"])
        config["theme"] = request.form.get("theme", config["theme"])
        config["format_image"] = request.form.get("format_image", config["format_image"])
        config["format_audio"] = request.form.get("format_audio", config["format_audio"])
        config["format_video"] = request.form.get("format_video", config["format_video"])
        save_config(config)
        flash("Settings saved successfully!", "success")
        return redirect(url_for("settings"))
        
    return render_template("settings.html", config=config)

if __name__ == "__main__":
    app.run(debug=True)
