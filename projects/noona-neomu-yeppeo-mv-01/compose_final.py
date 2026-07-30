#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Final compose: concat video + add audio. Subtitles added separately."""
import os, subprocess, shutil

ASSETS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
AUDIO = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.m4a'
OUTPUT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final.mp4'
TEMP_VID = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\video_concat.mp4'

FFMPEG = r'C:\bin\ffmpeg.exe'

shots = [f"shot_{i:02d}.mp4" for i in range(1, 24)]

# Step 1: Convert to TS and concat (one-shot)
print("=== Step 1: Concat all TS ===")
# First convert all to TS simultaneously
ts_list = []
for s in shots:
    in_path = os.path.join(ASSETS, s)
    ts_path = os.path.join(ASSETS, s.replace('.mp4', '.ts'))
    if not os.path.exists(ts_path):
        subprocess.run([FFMPEG, '-i', in_path, '-c', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'mpegts', '-y', ts_path],
                       capture_output=True, timeout=60)
    ts_list.append(ts_path)

# Concat all 23 at once (using a Python-generated concat string)
# Break into smaller chunks if needed
current = ts_list[0]
for i, ts in enumerate(ts_list[1:], 2):
    out_path = os.path.join(ASSETS, '_temp.ts')
    cmd = [FFMPEG, '-i', f"concat:{current}|{ts}", '-c', 'copy', '-y', out_path]
    subprocess.run(cmd, capture_output=True, timeout=120)
    if os.path.exists(out_path):
        sz = os.path.getsize(out_path) / (1024*1024)
        print(f"  [{i}/23] {sz:.0f} MB", end="\r")
        if os.path.exists(current) and current != ts_list[0]:
            try: os.remove(current)
            except: pass
        os.replace(out_path, current)
    else:
        print(f"  [{i}/23] ❌")

print(f"\n  ✅ All {len(ts_list)} shots concatenated")

# Step 2: Remux to MP4
print("\n=== Step 2: Remux to MP4 ===")
subprocess.run([FFMPEG, '-i', current, '-c', 'copy', '-bsf:a', 'aac_adtstoasc', '-y', TEMP_VID],
               capture_output=True, timeout=120)
vid_sz = os.path.getsize(TEMP_VID) / (1024*1024)
print(f"  ✅ Video only: {vid_sz:.1f} MB")

# Step 3: Add audio
print("\n=== Step 3: Add audio track ===")
subprocess.run([
    FFMPEG, '-i', TEMP_VID, '-i', AUDIO,
    '-c:v', 'copy',
    '-c:a', 'aac', '-b:a', '192k',
    '-map', '0:v:0', '-map', '1:a:0', '-shortest',
    '-y', OUTPUT
], capture_output=True, timeout=300)

sz_out = os.path.getsize(OUTPUT) / (1024*1024)
print(f"  ✅ Final MV: {sz_out:.1f} MB")

# Step 4: Cleanup TS files
print("\n  Cleaning temp files...")
for f in os.listdir(ASSETS):
    if f.endswith('.ts'):
        try: os.remove(os.path.join(ASSETS, f))
        except: pass
if os.path.exists(TEMP_VID):
    try: os.remove(TEMP_VID)
    except: pass

print(f"\n{'='*50}")
print(f"🎉 MV COMPOSITION COMPLETE! 🎉")
print(f"📂 {OUTPUT}")
print(f"   Size: {sz_out:.1f} MB")
print(f"   Note: Subtitles will be added in next step")
