#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compose the final MV using old ffmpeg concat protocol."""
import os, subprocess, json, sys, shutil

ASSETS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
AUDIO = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.m4a'
SUBTITLES = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\idea\song-lyrics.ass'
OUTPUT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final.mp4'
TEMP_TS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\combined.ts'

FFMPEG = r'C:\bin\ffmpeg.exe'
FFPROBE = r'C:\bin\ffprobe.exe'

shots = [
    "shot_01.mp4", "shot_02.mp4", "shot_03.mp4", "shot_04.mp4",
    "shot_05.mp4", "shot_06.mp4", "shot_07.mp4", "shot_08.mp4",
    "shot_09.mp4", "shot_10.mp4", "shot_11.mp4", "shot_12.mp4",
    "shot_13.mp4", "shot_14.mp4", "shot_15.mp4", "shot_16.mp4",
    "shot_17.mp4", "shot_18.mp4", "shot_19.mp4", "shot_20.mp4",
    "shot_21.mp4", "shot_22.mp4", "shot_23.mp4",
]

# Step 1: Convert each clip to MPEG-TS for lossless concat
print("=== Step 1: Converting clips to MPEG-TS ===")
ts_files = []
for i, s in enumerate(shots):
    in_path = os.path.join(ASSETS, s)
    ts_path = os.path.join(ASSETS, s.replace('.mp4', '.ts'))
    if os.path.exists(ts_path):
        print(f"  [{i+1}/23] {s} - already converted")
        ts_files.append(ts_path)
        continue
    
    cmd = [
        FFMPEG, '-i', in_path,
        '-c', 'copy', '-bsf:v', 'h264_mp4toannexb',
        '-f', 'mpegts',
        '-y', ts_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode == 0:
        print(f"  [{i+1}/23] {s} - ✅ converted")
        ts_files.append(ts_path)
    else:
        print(f"  [{i+1}/23] {s} - ❌ {result.stderr[-100:]}")

print(f"\n  Converted {len(ts_files)}/{len(shots)} clips")

# Step 2: Concatenate TS files
print("\n=== Step 2: Concatenating TS files ===")
# Build concat string
concat_str = "concat:"
for i, ts in enumerate(ts_files):
    if i > 0:
        concat_str += "|"
    concat_str += ts

cmd_cat = [
    FFMPEG, '-i', concat_str,
    '-c', 'copy',
    '-bsf:a', 'aac_adtstoasc',
    '-y', TEMP_TS
]
print(f"  Running concat...")
result = subprocess.run(cmd_cat, capture_output=True, text=True, timeout=300)
if result.returncode != 0:
    print(f"  ❌ Concat failed: {result.stderr[-500:]}")
    sys.exit(1)

# Check duration
probe = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', TEMP_TS],
                       capture_output=True, text=True, timeout=30)
dur = float(probe.stdout.strip() or 0)
print(f"  ✅ Concatenated: {dur:.2f}s")

# Step 3: Remux with audio + subtitles
print("\n=== Step 3: Adding audio + subtitles ===")
probe_a = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', AUDIO],
                         capture_output=True, text=True, timeout=30)
audio_dur = float(probe_a.stdout.strip() or 0)
print(f"  Audio: {audio_dur:.2f}s")

# Copy ASS to simple path for subtitle filter
simple_ass = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\lyrics.ass'
shutil.copy2(SUBTITLES, simple_ass)

cmd_final = [
    FFMPEG,
    '-i', TEMP_TS,
    '-i', AUDIO,
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '18',
    '-pix_fmt', 'yuv420p',
    '-r', '24',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-map', '0:v:0',
    '-map', '1:a:0',
    '-shortest',
    '-vf', f"subtitles='{simple_ass}':original_size=1920x1080",
    '-y', OUTPUT
]

print(f"  Rendering final MV...")
result = subprocess.run(cmd_final, capture_output=True, text=True, timeout=600)
if result.returncode != 0:
    print(f"  ❌ Render failed: {result.stderr[-500:]}")
    sys.exit(1)

# Verify
print("\n=== Step 4: Verification ===")
sz = os.path.getsize(OUTPUT) / (1024*1024)
probe_out = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', OUTPUT],
                           capture_output=True, text=True, timeout=30)
out_dur = float(probe_out.stdout.strip() or 0)

print(f"  Output: {OUTPUT}")
print(f"  Size: {sz:.1f} MB")
print(f"  Duration: {out_dur:.2f}s")
print(f"  Audio match: {'✅' if abs(out_dur - audio_dur) < 2 else '⚠️'}")

# Cleanup temp files
print(f"\n  Cleaning temp files...")
for ts in ts_files:
    try: os.remove(ts)
    except: pass
try: os.remove(TEMP_TS)
except: pass
try: os.remove(simple_ass)
except: pass

print(f"\n{'='*50}")
print(f"🎉🎉🎉 MV COMPOSITION COMPLETE! 🎉🎉🎉")
print(f"📂 {OUTPUT}")
print(f"   Size: {sz:.1f} MB")
print(f"   Duration: {out_dur:.2f}s ({out_dur/60:.1f} min)")
print(f"   23 shots + SHINee Replay audio + Korean/English subtitles")
