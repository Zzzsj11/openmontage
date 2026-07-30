"""Compose video using Pillow text overlays + ffmpeg overlay."""
import os, sys, subprocess, json, math
from PIL import Image, ImageDraw, ImageFont
os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')

FFMPEG = r'C:\Python314\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'
ASSETS = r'projects\taiyang-30s-explainer\assets'
IMAGES = os.path.join(ASSETS, 'images')
OUTPUT = r'projects\taiyang-30s-explainer\output.mp4'
TMP = r'projects\taiyang-30s-explainer\tmp'
os.makedirs(TMP, exist_ok=True)

# Find a font that supports Chinese
font_paths = [
    r'C:\Windows\Fonts\msyh.ttc',      # Microsoft YaHei
    r'C:\Windows\Fonts\msyhbd.ttc',     # Microsoft YaHei Bold
    r'C:\Windows\Fonts\simhei.ttf',     # SimHei
    r'C:\Windows\Fonts\simsun.ttc',     # SimSun
    r'C:\Windows\Fonts\yahei.ttf',      # YaHei
]
FONT = None
for fp in font_paths:
    if os.path.exists(fp):
        FONT = fp
        print(f"Using font: {fp}")
        break

if not FONT:
    print("ERROR: No Chinese font found!")
    sys.exit(1)

def create_frame(base_img_path, texts, frame_size=(1280, 720)):
    """Create a frame with text overlays on the base image."""
    img = Image.open(base_img_path).convert("RGBA")
    img = img.resize(frame_size, Image.LANCZOS)
    
    overlay = Image.new("RGBA", frame_size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    for txt in texts:
        if not txt.get("text"):
            continue
        content = txt["text"]
        size = txt.get("size", 36)
        color = txt.get("color", "white")
        x_expr = txt.get("x", "(w-text_w)/2")
        y = txt.get("y", 0.5)
        
        # Parse position
        font = ImageFont.truetype(FONT, size)
        bbox = draw.textbbox((0, 0), content, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        
        if x_expr == "(w-text_w)/2":
            x = (frame_size[0] - tw) // 2
        elif x_expr.startswith("w*"):
            x = int(frame_size[0] * float(x_expr[2:]))
        elif x_expr.startswith("w*0."):
            x = int(frame_size[0] * float(x_expr[2:]))
        else:
            try:
                x = int(x_expr)
            except:
                x = frame_size[0] // 2 - tw // 2
        
        if isinstance(y, str):
            if y.startswith("h*"):
                y = int(frame_size[1] * float(y[2:]))
            else:
                try:
                    y = int(y)
                except:
                    y = frame_size[1] // 2
        else:
            y = int(frame_size[1] * y)
        
        # Parse color
        color_map = {
            "white": (255, 255, 255, 255),
            "gold": (255, 215, 0, 255),
            "orange": (255, 165, 0, 255),
            "red": (255, 0, 0, 255),
        }
        rgba = color_map.get(color, (255, 255, 255, 255))
        
        # Add semi-transparent background for readability
        bg_box = (x - 10, y - 5, x + tw + 10, y + th + 5)
        draw.rectangle(bg_box, fill=(0, 0, 0, 160))
        draw.text((x, y), content, font=font, fill=rgba)
    
    result = Image.alpha_composite(img, overlay)
    return result.convert("RGB")

def make_scene_clip(scene, fps=30):
    """Create a video clip from a scene definition."""
    clip_id = scene["id"]
    dur = scene["dur"]
    total_frames = int(dur * fps)
    clip_dir = os.path.join(TMP, f"{clip_id}_frames")
    os.makedirs(clip_dir, exist_ok=True)
    
    base_img = scene["img"]
    texts = scene.get("texts", [])
    fade_in = scene.get("fade_in", 0)
    fade_out = scene.get("fade_out", 0)
    
    print(f"  Rendering {clip_id}: {dur}s = {total_frames} frames...", end="", flush=True)
    
    for frame_idx in range(total_frames):
        t = frame_idx / fps
        
        # Filter texts visible at this time
        visible_texts = []
        for txt in texts:
            t_start = txt.get("t_start", 0)
            t_end = txt.get("t_end", dur)
            if t_start <= t <= t_end:
                visible_texts.append(txt)
        
        frame = create_frame(base_img, visible_texts)
        
        # Apply fade
        alpha = 1.0
        if fade_in > 0 and t < fade_in:
            alpha = t / fade_in
        if fade_out > 0 and t > dur - fade_out:
            alpha = (dur - t) / fade_out
        
        if alpha < 1.0:
            # Blend with black
            black = Image.new("RGB", frame.size, (0, 0, 0))
            frame = Image.blend(black, frame, alpha)
        
        frame.save(os.path.join(clip_dir, f"frame_{frame_idx:06d}.png"), "PNG")
    
    # Encode frames to video
    clip_out = os.path.join(TMP, f"{clip_id}.mp4")
    cmd = [FFMPEG, "-y", "-framerate", str(fps),
           "-i", os.path.join(clip_dir, "frame_%06d.png"),
           "-c:v", "libx264", "-preset", "fast", "-crf", "22",
           "-pix_fmt", "yuv420p", "-r", str(fps),
           clip_out]
    
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    if result.returncode != 0:
        err = result.stderr.decode('utf-8', errors='replace')[-300:]
        print(f" FAILED\n  Error: {err}")
        return None
    
    size = os.path.getsize(clip_out)
    print(f" OK ({size/1024:.0f}KB)")
    return clip_out

# === Define scenes ===
scenes = [
    {"id": "scene1", "img": os.path.join(IMAGES, "scene1_sun.png"), "dur": 6,
     "fade_in": 0.8, "fade_out": 0.5,
     "texts": [
         {"text": "太阳一秒钟的能量", "x": "(w-text_w)/2", "y": 0.15, "size": 48, "color": "orange", "t_start": 1.0, "t_end": 6.0},
         {"text": "= 90亿颗氢弹", "x": "(w-text_w)/2", "y": 0.60, "size": 64, "color": "gold", "t_start": 3.0, "t_end": 6.0},
         {"text": "每秒", "x": "w*0.7", "y": 0.60, "size": 28, "color": "white", "t_start": 4.5, "t_end": 6.0}
     ]},
    {"id": "scene2", "img": os.path.join(IMAGES, "scene2_earth_nuke.png"), "dur": 6.5,
     "fade_in": 0.3, "fade_out": 0.5,
     "texts": [
         {"text": "人类所有核武器同时引爆", "x": "w*0.05", "y": 0.05, "size": 28, "color": "white", "t_start": 1.0, "t_end": 6.5},
         {"text": "< 太阳1秒的 1/1000", "x": "(w-text_w)/2", "y": 0.65, "size": 56, "color": "gold", "t_start": 3.5, "t_end": 6.5},
         {"text": "差距: 1000+倍", "x": "(w-text_w)/2", "y": 0.88, "size": 32, "color": "red", "t_start": 5.0, "t_end": 6.5}
     ]},
    {"id": "scene3", "img": os.path.join(IMAGES, "scene3_solar_system.png"), "dur": 6.0,
     "fade_in": 0.3, "fade_out": 0.5,
     "texts": [
         {"text": "地球接收:", "x": "w*0.05", "y": 0.80, "size": 32, "color": "white", "t_start": 2.5, "t_end": 6.0},
         {"text": "22亿分之一", "x": "(w-text_w)/2", "y": 0.35, "size": 72, "color": "gold", "t_start": 3.0, "t_end": 6.0},
         {"text": "仅此而已", "x": "w*0.70", "y": 0.80, "size": 28, "color": "white", "t_start": 4.5, "t_end": 6.0}
     ]},
    {"id": "scene4a", "img": os.path.join(IMAGES, "scene4_clouds.png"), "dur": 1.5,
     "fade_in": 0.3, "fade_out": 0.0, "texts": [
         {"text": "风", "x": "w*0.05", "y": 0.85, "size": 36, "color": "white", "t_start": 0, "t_end": 1.5}
     ]},
    {"id": "scene4b", "img": os.path.join(IMAGES, "scene4_ocean.png"), "dur": 1.5,
     "fade_in": 0.2, "fade_out": 0.0, "texts": [
         {"text": "洋流", "x": "w*0.05", "y": 0.85, "size": 36, "color": "white", "t_start": 0, "t_end": 1.5}
     ]},
    {"id": "scene4c", "img": os.path.join(IMAGES, "scene4_forest.png"), "dur": 1.5,
     "fade_in": 0.2, "fade_out": 0.0, "texts": [
         {"text": "降雨", "x": "w*0.05", "y": 0.85, "size": 36, "color": "white", "t_start": 0, "t_end": 1.5}
     ]},
    {"id": "scene4d", "img": os.path.join(IMAGES, "scene4_sunlight.png"), "dur": 1.5,
     "fade_in": 0.2, "fade_out": 0.5, "texts": [
         {"text": "生命", "x": "w*0.05", "y": 0.85, "size": 36, "color": "white", "t_start": 0, "t_end": 0.5},
         {"text": "你所见的每一缕风，都来自太阳", "x": "(w-text_w)/2", "y": 0.88, "size": 28, "color": "gold", "t_start": 0.5, "t_end": 1.5}
     ]},
    {"id": "scene5", "img": os.path.join(IMAGES, "scene5_sunrise.png"), "dur": 5.5,
     "fade_in": 0.5, "fade_out": 1.0,
     "texts": [
         {"text": "太阳一秒钟的能量", "x": "(w-text_w)/2", "y": 0.15, "size": 44, "color": "orange", "t_start": 0.5, "t_end": 5.5},
         {"text": "是宇宙最慷慨的馈赠", "x": "(w-text_w)/2", "y": 0.50, "size": 36, "color": "gold", "t_start": 2.0, "t_end": 5.5},
         {"text": "下个日出见", "x": "(w-text_w)/2", "y": 0.80, "size": 28, "color": "white", "t_start": 3.5, "t_end": 5.5}
     ]}
]

# === Render each scene ===
clip_files = []
for sc in scenes:
    clip = make_scene_clip(sc)
    if clip:
        clip_files.append(clip)

if len(clip_files) < len(scenes):
    print(f"\nWARNING: Only {len(clip_files)}/{len(scenes)} scenes rendered successfully")

# === Concat all clips ===
print("\nConcatenating scenes...")
concat_file = os.path.join(TMP, "concat_list.txt")
with open(concat_file, "w", encoding="utf-8") as f:
    for cf in clip_files:
        abs_path = os.path.abspath(cf)
        f.write(f"file '{abs_path}'\n")

concat_out = os.path.join(TMP, "concat_video.mp4")
cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_file,
       "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-pix_fmt", "yuv420p", concat_out]
result = subprocess.run(cmd, capture_output=True, timeout=120)
if result.returncode != 0:
    print(f"FAILED: {result.stderr.decode('utf-8','replace')[-300:]}")
    # Try alternative concat method
    print("Trying alternative concat...")
    # Create a concat with demuxer
    cmd = [FFMPEG, "-y"]
    for cf in clip_files:
        cmd.extend(["-i", cf])
    
    # Build concat filter
    n = len(clip_files)
    filter_inputs = ''.join([f'[{i}:v]' for i in range(n)])
    cmd.extend(['-filter_complex', f'{filter_inputs}concat=n={n}:v=1:a=0[outv]',
                '-map', '[outv]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                '-pix_fmt', 'yuv420p', concat_out])
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    if result.returncode != 0:
        print(f"Still FAILED: {result.stderr.decode('utf-8','replace')[-300:]}")
        sys.exit(1)

print("Concatenation OK")

# === Add audio ===
print("\nAdding audio...")
audio_narration = os.path.join(ASSETS, 'audio', 'narration_full.mp3')
audio_music = os.path.join(ASSETS, 'music', 'space_ambient.mp3')

cmd = [FFMPEG, "-y", "-i", concat_out,
       "-i", audio_narration, "-i", audio_music,
       "-filter_complex",
       "[1:a]adelay=0[a1];[2:a]volume=0.15[a2];[a1][a2]amix=inputs=2:duration=first[outa]",
       "-map", "0:v", "-map", "[outa]",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-shortest", OUTPUT]
result = subprocess.run(cmd, capture_output=True, timeout=120)

if result.returncode == 0 and os.path.exists(OUTPUT):
    size = os.path.getsize(OUTPUT)
    print(f"\n{'='*60}")
    print(f"SUCCESS! -> {OUTPUT}")
    print(f"File size: {size/1024/1024:.1f} MB")

    # Get duration
    dur_result = subprocess.run([FFMPEG, "-i", OUTPUT], capture_output=True, timeout=15)
    for line in dur_result.stderr.decode('utf-8', errors='replace').split('\n'):
        if 'Duration' in line:
            print(f"Duration: {line.strip()}")
    print(f"{'='*60}")
else:
    err = result.stderr.decode('utf-8', errors='replace')[-500:]
    print(f"FAILED: {err}")
