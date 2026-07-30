"""Step-by-step video composition using ffmpeg."""
import os, sys, subprocess, json
os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')

FFMPEG = r'C:\Python314\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe'
ASSETS = r'projects\taiyang-30s-explainer\assets'
OUTPUT = r'projects\taiyang-30s-explainer\output.mp4'
TMP = r'projects\taiyang-30s-explainer\tmp'
os.makedirs(TMP, exist_ok=True)

img = lambda n: os.path.join(ASSETS, 'images', n)
FONT = r'C\:\\Windows\\Fonts\\msyh.ttc'  # Microsoft YaHei

def run(cmd, desc="", timeout=120):
    print(f"\n{desc}")
    result = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if result.returncode != 0:
        err = result.stderr.decode('utf-8', errors='replace')[-800:] if result.stderr else ''
        print(f"FAILED: {err}")
        return False
    print("OK")
    return True

# === Scene definitions with drawtext ===
scenes = [
    {
        "id": "scene1", "img": img("scene1_sun.png"), "dur": 6,
        "fade_in": 0.8, "fade_out": 0.5,
        "texts": [
            {"text": "太阳一秒钟的能量", "x": "(w-text_w)/2", "y": "h*0.15", "size": 48, "color": "orange", "t_start": 1.0, "t_end": 5.5},
            {"text": "= 90亿颗氢弹", "x": "(w-text_w)/2", "y": "h*0.60", "size": 64, "color": "gold", "t_start": 3.0, "t_end": 5.5},
            {"text": "每秒", "x": "(w-text_w)/2+200", "y": "h*0.60+70", "size": 28, "color": "white", "t_start": 4.5, "t_end": 5.5}
        ]
    },
    {
        "id": "scene2", "img": img("scene2_earth_nuke.png"), "dur": 6.5,
        "fade_in": 0.3, "fade_out": 0.5,
        "texts": [
            {"text": "人类所有核武器同时引爆", "x": "w*0.05", "y": "h*0.05", "size": 28, "color": "white", "t_start": 1.0, "t_end": 6.0},
            {"text": "< 太阳1秒的 1/1000", "x": "(w-text_w)/2", "y": "h*0.65", "size": 56, "color": "gold", "t_start": 3.5, "t_end": 6.0},
            {"text": "差距: 1000+倍", "x": "(w-text_w)/2", "y": "h*0.88", "size": 32, "color": "red", "t_start": 5.0, "t_end": 6.0}
        ]
    },
    {
        "id": "scene3", "img": img("scene3_solar_system.png"), "dur": 6.0,
        "fade_in": 0.3, "fade_out": 0.5,
        "texts": [
            {"text": "地球接收:", "x": "w*0.05", "y": "h*0.80", "size": 32, "color": "white", "t_start": 2.5, "t_end": 5.5},
            {"text": "22亿分之一", "x": "(w-text_w)/2", "y": "h*0.40", "size": 72, "color": "gold", "t_start": 3.0, "t_end": 5.5},
            {"text": "仅此而已", "x": "w*0.70", "y": "h*0.80", "size": 28, "color": "white", "t_start": 4.5, "t_end": 5.5}
        ]
    },
    {
        "id": "scene4", "img": img("scene4_clouds.png"), "dur": 3.0,
        "fade_in": 0.3, "fade_out": 0.0,
        "texts": [{"text": "", "size": 1, "t_start": 0, "t_end": 0}]  # dummy
    },
    # Additional montage sub-clips
    {
        "id": "scene4b", "img": img("scene4_ocean.png"), "dur": 1.0,
        "fade_in": 0.2, "fade_out": 0.0,
        "texts": []
    },
    {
        "id": "scene4c", "img": img("scene4_forest.png"), "dur": 1.0,
        "fade_in": 0.2, "fade_out": 0.0,
        "texts": []
    },
    {
        "id": "scene4d", "img": img("scene4_sunlight.png"), "dur": 1.0,
        "fade_in": 0.2, "fade_out": 0.5,
        "texts": [
            {"text": "你所见的每一缕风，都来自太阳", "x": "(w-text_w)/2", "y": "h*0.88", "size": 28, "color": "gold", "t_start": 0.0, "t_end": 1.0}
        ]
    },
    {
        "id": "scene5", "img": img("scene5_sunrise.png"), "dur": 5.5,
        "fade_in": 0.5, "fade_out": 1.0,
        "texts": [
            {"text": "太阳一秒钟的能量", "x": "(w-text_w)/2", "y": "h*0.15", "size": 44, "color": "orange", "t_start": 0.5, "t_end": 5.0},
            {"text": "是宇宙最慷慨的馈赠", "x": "(w-text_w)/2", "y": "h*0.50", "size": 36, "color": "gold", "t_start": 2.0, "t_end": 5.0},
            {"text": "下个日出见", "x": "(w-text_w)/2", "y": "h*0.80", "size": 28, "color": "white", "t_start": 3.5, "t_end": 5.0}
        ]
    }
]

# Step 1: Generate individual scene clips
clip_files = []
for sc in scenes:
    clip_out = os.path.join(TMP, f"{sc['id']}.mp4")
    
    # Build drawtext filters
    dt_filters = []
    for txt in sc.get("texts", []):
        if not txt.get("text"):
            continue
        dt = f"drawtext=text='{txt['text']}':x='{txt['x']}':y='{txt['y']}':fontsize={txt['size']}:fontcolor={txt['color']}:fontfile={FONT}:enable='between(t,{txt['t_start']},{txt['t_end']})'"
        dt_filters.append(dt)
    
    # Build filter chain
    filters = f"scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:black,format=yuv420p"
    if sc.get("fade_in", 0) > 0:
        filters += f",fade=t=in:st=0:d={sc['fade_in']}"
    if sc.get("fade_out", 0) > 0:
        filters += f",fade=t=out:st={sc['dur']-sc['fade_out']}:d={sc['fade_out']}"
    if dt_filters:
        filters += "," + ",".join(dt_filters)
    
    cmd = [FFMPEG, "-y", "-loop", "1", "-i", sc["img"], 
           "-t", str(sc["dur"]), "-vf", filters,
           "-c:v", "libx264", "-preset", "fast", "-crf", "22",
           "-pix_fmt", "yuv420p", "-r", "30",
           clip_out]
    
    ok = run(cmd, f"Scene {sc['id']} ({sc['dur']}s)", 60)
    if not ok:
        print(f"Skipping {sc['id']}")
    else:
        clip_files.append(clip_out)
        size = os.path.getsize(clip_out)
        print(f"  Size: {size/1024:.0f}KB")

# Step 2: Create concat file
concat_file = os.path.join(TMP, "concat_list.txt")
with open(concat_file, "w") as f:
    for cf in clip_files:
        # Use forward slashes for ffmpeg concat
        f.write(f"file '{cf.replace(os.sep, '/')}'\n")

# Step 3: Concatenate
concat_out = os.path.join(TMP, "concat_video.mp4")
cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_file,
       "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-pix_fmt", "yuv420p", "-r", "30",
       concat_out]
run(cmd, "Concatenating scenes", 120)

# Step 4: Add audio
# Get video duration
dur_result = subprocess.run(
    [FFMPEG, "-i", concat_out],
    capture_output=True, timeout=15
)
# Just proceed with audio mixing
cmd = [FFMPEG, "-y", "-i", concat_out,
       "-i", os.path.join(ASSETS, 'audio', 'narration_full.mp3'),
       "-i", os.path.join(ASSETS, 'music', 'space_ambient.mp3'),
       "-filter_complex",
       "[1:a]adelay=0[a1];[2:a]volume=0.15[a2];[a1][a2]amix=inputs=2:duration=first[outa]",
       "-map", "0:v", "-map", "[outa]",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
       "-shortest", OUTPUT]
run(cmd, "Adding audio (narration + background music)", 120)

if os.path.exists(OUTPUT):
    size = os.path.getsize(OUTPUT)
    print(f"\nCOMPLETE! -> {OUTPUT}")
    print(f"File size: {size/1024/1024:.1f} MB")
    
    # Get final duration
    result = subprocess.run([FFMPEG, "-i", OUTPUT], capture_output=True, timeout=15)
    duration = ""
    for line in result.stderr.decode('utf-8', errors='replace').split('\n'):
        if 'Duration' in line:
            duration = line.strip()
    print(f"Duration: {duration}")
else:
    print("\nFAILED: output not created")
