print("=== COMPRESSOR LOADED ===")

import os
import subprocess
import shutil
from PIL import Image

import os
import shutil

def get_ffmpeg_path():
    # Kalau ada environment variable
    custom = os.getenv("FFMPEG_PATH")
    if custom and os.path.exists(custom):
        return custom

    # Cari ffmpeg di PATH (Linux / Windows)
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg

    # Fallback untuk Windows lokal
    windows = r"C:\ffmpeg-8.1.2-essentials_build\ffmpeg-8.1.2-essentials_build\bin\ffmpeg.exe"
    if os.path.exists(windows):
        return windows

    raise RuntimeError("FFmpeg tidak ditemukan.")

def compress_image(input_path, output_path, quality=75):
    img = Image.open(input_path)
    ext = os.path.splitext(output_path)[1].lower()
    
    if ext in ('.jpg', '.jpeg'):
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.save(output_path, "JPEG", optimize=True, quality=quality)
    elif ext == '.webp':
        img.save(output_path, "WEBP", quality=quality)
    elif ext == '.png':
        compress_level = 6
        if quality == 95:
            compress_level = 3
        elif quality == 45:
            compress_level = 9
        img.save(output_path, "PNG", optimize=True, compress_level=compress_level)
    else:
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.save(output_path, "JPEG", optimize=True, quality=quality)
    return output_path

def compress_audio(input_path, output_path, quality_roast="medium"):
    # Map quality roast/bitrate levels
    # light/high -> 192k, medium -> 128k, dark/low -> 64k
    bitrate = "128k"
    if quality_roast in ("light", "high"):
        bitrate = "192k"
    elif quality_roast in ("dark", "low"):
        bitrate = "64k"
        
    ffmpeg_exe = get_ffmpeg_path()
    
    # Determine appropriate audio codec based on output type
    ext = os.path.splitext(output_path)[1].lower()
    if ext == '.mp3':
        codec = "libmp3lame"
    elif ext in ('.aac', '.m4a'):
        codec = "aac"
    elif ext == '.ogg':
        codec = "libvorbis"
    else:
        codec = None

    cmd = [ffmpeg_exe, "-y", "-i", input_path]
    if codec:
        cmd.extend(["-acodec", codec])
    
    # Apply bitrate only for non-lossless (like WAV)
    if ext != '.wav':
        cmd.extend(["-b:a", bitrate])
        
    cmd.append(output_path)

    print("FFmpeg:", ffmpeg_exe)
    print("CMD:", cmd)
    
    # Exec
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return output_path

def compress_video(input_path, output_path, resolution="720p", bitrate_level="medium"):
    # Map resolution scale
    scale = None
    if resolution == "1080p":
        scale = "scale=1920:-2"
    elif resolution == "720p":
        scale = "scale=1280:-2"
    elif resolution == "480p":
        scale = "scale=854:-2"
        
    # Map bitrate levels
    video_bitrate = None
    if bitrate_level == "medium":
        video_bitrate = "1500k"
    elif bitrate_level == "low":
        video_bitrate = "800k"
        
    ffmpeg_exe = get_ffmpeg_path()
    cmd = [ffmpeg_exe, "-y", "-i", input_path]
    
    if scale:
        cmd.extend(["-vf", scale])
        
    if video_bitrate:
        cmd.extend(["-b:v", video_bitrate])
        # simple constraints
        cmd.extend(["-maxrate", video_bitrate, "-bufsize", f"{int(video_bitrate[:-1])*2}k"])
        
    # Ensure H.264 video tracking and AAC audio compression
    cmd.extend(["-c:v", "libx264", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", output_path])
    
    print("FFmpeg:", ffmpeg_exe)
    print("CMD:", cmd)

    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return output_path
