"""Compose the 30-second sun explainer video using ffmpeg."""
import os, sys, subprocess, json
sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')

FFMPEG = r'C:\Python314\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'
OUTPUT = r'projects\taiyang-30s-explainer\output.mp4'
ASSETS = r'projects\taiyang-30s-explainer\assets'
TMP = r'projects\taiyang-30s-explainer\tmp'

os.makedirs(TMP, exist_ok=True)

# Asset paths
img = lambda name: f'{ASSETS}\\images\\{name}'
audio_narration = f'{ASSETS}\\audio\\narration_full.mp3'
audio_music = f'{ASSETS}\\music\\space_ambient.mp3'

def run(cmd, desc=""):
    print(f"  [{desc}]")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"  FAILED: {result.stderr[-500:] if result.stderr else 'no stderr'}")
        return False
    print(f"  OK")
    return True

# === Step 1: Create individual scene clips ===

# Scene 1: Sun (0-6s) - 6s duration
# Add text overlays: "太阳一秒钟的能量" (1-3s), "= 90亿颗氢弹" (3-5.5s)
# We'll use drawtext with timeline
scenes = [
    {
        "id": "scene1",
        "image": img("scene1_sun.png"),
        "start": 0, "end": 6, "duration": 6,
        "texts": [
            {"text": "太阳一秒钟的能量", "x": "(w-text_w)/2", "y": "h*0.15", 
             "fontsize": 48, "fontcolor": "orange", 
             "enable": "between(t,1.0,5.5)"},
            {"text": "= 90亿颗氢弹", "x": "(w-text_w)/2", "y": "h*0.60",
             "fontsize": 64, "fontcolor": "gold",
             "enable": "between(t,3.0,5.5)"},
            {"text": "每秒", "x": "(w-text_w)/2+200", "y": "h*0.60+70",
             "fontsize": 28, "fontcolor": "white",
             "enable": "between(t,4.5,5.5)"}
        ],
        "fade_in": 0.8, "fade_out": 0.5
    },
    {
        "id": "scene2",
        "image": img("scene2_earth_nuke.png"),
        "start": 6, "end": 12.5, "duration": 6.5,
        "texts": [
            {"text": "人类所有核武器同时引爆", "x": "w*0.05", "y": "h*0.05",
             "fontsize": 28, "fontcolor": "white",
             "enable": "between(t,1.0,6.0)"},
            {"text": "< 太阳1秒的 1/1000", "x": "(w-text_w)/2", "y": "h*0.70",
             "fontsize": 56, "fontcolor": "gold",
             "enable": "between(t,3.5,6.0)"},
            {"text": "差距：1000+倍", "x": "(w-text_w)/2", "y": "h*0.90",
             "fontsize": 32, "fontcolor": "red",
             "enable": "between(t,5.0,6.0)"}
        ],
        "fade_in": 0.3, "fade_out": 0.5
    },
    {
        "id": "scene3",
        "image": img("scene3_solar_system.png"),
        "start": 12.5, "end": 18.5, "duration": 6.0,
        "texts": [
            {"text": "地球接收：", "x": "w*0.05", "y": "h*0.80",
             "fontsize": 32, "fontcolor": "white",
             "enable": "between(t,2.5,5.5)"},
            {"text": "22亿分之一", "x": "(w-text_w)/2", "y": "h*0.45",
             "fontsize": 72, "fontcolor": "gold",
             "enable": "between(t,3.0,5.5)"},
            {"text": "仅此而已", "x": "w*0.70", "y": "h*0.80",
             "fontsize": 28, "fontcolor": "white",
             "enable": "between(t,4.5,5.5)"}
        ],
        "fade_in": 0.3, "fade_out": 0.5
    },
    {
        "id": "scene4",
        "image": img("scene4_clouds.png"),  # Will be overridden in filter
        "start": 18.5, "end": 24.5, "duration": 6.0,
        "texts": [
            {"text": "风", "x": "w*0.05", "y": "h*0.85",
             "fontsize": 36, "fontcolor": "white",
             "enable": "between(t,0.5,1.5)"},
            {"text": "洋流", "x": "w*0.05", "y": "h*0.85",
             "fontsize": 36, "fontcolor": "white",
             "enable": "between(t,1.5,2.5)"},
            {"text": "降雨", "x": "w*0.05", "y": "h*0.85",
             "fontsize": 36, "fontcolor": "white",
             "enable": "between(t,2.5,3.5)"},
            {"text": "生命", "x": "w*0.05", "y": "h*0.85",
             "fontsize": 36, "fontcolor": "white",
             "enable": "between(t,3.5,5.5)"},
            {"text": "你所见的每一缕风，都来自太阳", 
             "x": "(w-text_w)/2", "y": "h*0.90",
             "fontsize": 28, "fontcolor": "gold",
             "enable": "between(t,4.0,5.5)"}
        ],
        "fade_in": 0.3, "fade_out": 0.5
    },
    {
        "id": "scene5",
        "image": img("scene5_sunrise.png"),
        "start": 24.5, "end": 30.0, "duration": 5.5,
        "texts": [
            {"text": "太阳一秒钟的能量", "x": "(w-text_w)/2", "y": "h*0.15",
             "fontsize": 44, "fontcolor": "orange",
             "enable": "between(t,0.5,5.0)"},
            {"text": "是宇宙最慷慨的馈赠", "x": "(w-text_w)/2", "y": "h*0.50",
             "fontsize": 36, "fontcolor": "gold",
             "enable": "between(t,2.0,5.0)"},
            {"text": "下个日出见", "x": "(w-text_w)/2", "y": "h*0.80",
             "fontsize": 28, "fontcolor": "white",
             "enable": "between(t,3.5,5.0)"}
        ],
        "fade_in": 0.5, "fade_out": 1.0
    }
]

# For simplicity, generate scene4 as a montage using scene4_clouds as base
# Actually let me handle the montage separately

# Build filter_complex for each scene
filter_parts = []
prev_label = None
concat_inputs = []

for i, sc in enumerate(scenes):
    img_path = sc["image"]
    dur = sc["duration"]
    
    # Input label for this image
    in_label = f"img{i}"
    
    # Base filter: scale and set duration
    filter_chain = f"[{i}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:black,setpts=PTS-STARTPTS,format=yuv420p,fps=30"
    
    # Fade in
    fi = sc.get("fade_in", 0)
    if fi > 0:
        filter_chain += f",fade=t=in:st=0:d={fi}:alpha=1"
    
    # Fade out  
    fo = sc.get("fade_out", 0)
    if fo > 0:
        filter_chain += f",fade=t=out:st={dur-fo}:d={fo}:alpha=1"
    
    # Add drawtext for each text overlay
    for ti, txt in enumerate(sc.get("texts", [])):
        # Escape special chars for ffmpeg drawtext
        text_content = txt["text"]
        # ffmpeg drawtext needs escaped chars
        escaped_text = text_content.replace("'", "'\\\\\\''").replace(":", "\\\\:")
        filter_chain += f",drawtext=text='{escaped_text}'" \
                        f":x='{txt['x']}':y='{txt['y']}'" \
                        f":fontsize={txt['fontsize']}" \
                        f":fontcolor={txt['fontcolor']}" \
                        f":fontfile='C\\\\:\\\\Windows\\\\Fonts\\\\msyh.ttc'" \
                        f":enable='{txt['enable']}'"
    
    out_label = f"v{i}"
    filter_chain += f"[{out_label}]"
    filter_parts.append(filter_chain)
    concat_inputs.append(f"[{out_label}]")

# === Special handling for scene4 montage ===
# scene4 has multiple images (clouds, ocean, forest, sunlight)
# Let me handle this separately - use scene4_clouds as base and overlay others
montage_imgs = [
    img("scene4_clouds.png"),
    img("scene4_ocean.png"),
    img("scene4_forest.png"),
    img("scene4_sunlight.png")
]
montage_dur = 6.0
per_img = montage_dur / 4  # 1.5s each

# We'll overlay the montage images sequentially using timeline
# This gets complex in ffmpeg. For simplicity, just use scene4_clouds as the base 
# and let the text overlays carry the scene.
# Actually, let me use a simpler approach for the montage

# For now, let's just use the scene4_clouds image as the base for scene4
# and use crossfading between scenes for the montage feel

print("Building filter complex...")

# Build the concat filter
all_inputs = "".join(concat_inputs)
concat_filter = f"{all_inputs}concat=n={len(scenes)}:v=1:a=0[outv]"

# Complete filter
complete_filter = ";".join(filter_parts) + ";" + concat_filter

print(f"Number of scenes: {len(scenes)}")
print(f"Total duration: {sum(s['duration'] for s in scenes)}s")

# Write complex filter to file for debugging
with open(f"{TMP}\\filter_graph.txt", "w", encoding="utf-8") as f:
    f.write(complete_filter)

# Build ffmpeg command
cmd = [FFMPEG, "-y"]

# Add image inputs
for sc in scenes:
    cmd.extend(["-loop", "1", "-i", sc["image"]])
    cmd.extend(["-t", str(sc["duration"])])

# If using montage, add extra images
# For scene4 montage, I'll use a different approach

# Apply filter
cmd.extend(["-filter_complex", complete_filter])
cmd.extend(["-map", "[outv]"])

# Add audio
cmd.extend(["-i", audio_narration])
cmd.extend(["-i", audio_music])

# Mix audio: narration at full volume, music at 15%
cmd.extend(["-filter_complex", "[1:a]adelay=0|0[a1];[2:a]adelay=0|0,volume=0.15[a2];[a1][a2]amix=inputs=2:duration=first[outa]"])
cmd.extend(["-map", "[outa]"])

# Encoding
cmd.extend(["-c:v", "libx264", "-preset", "medium", "-crf", "20"])
cmd.extend(["-c:a", "aac", "-b:a", "192k"])
cmd.extend(["-pix_fmt", "yuv420p"])
cmd.extend(["-shortest"])
cmd.append(OUTPUT)

print("\nRunning ffmpeg composition...")
print(f"Command: {' '.join(cmd)}")
result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)

if result.returncode == 0:
    print(f"\nOK -> {OUTPUT}")
    size = os.path.getsize(OUTPUT)
    print(f"File size: {size/1024/1024:.1f} MB")
else:
    print(f"\nFAILED")
    print(f"stderr (last 1000 chars): {result.stderr[-1000:]}")
