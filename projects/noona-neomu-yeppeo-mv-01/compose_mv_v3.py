#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compose MV: concat TS files one by one, then add audio + subtitles."""
import os, subprocess, json, shutil

ASSETS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
AUDIO = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.m4a'
SUBTITLES = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\idea\song-lyrics.ass'
OUTPUT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final.mp4'
TEMP_VID = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\video_only.mp4'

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

# Check available filters
print("=== Checking available filters ===")
r = subprocess.run([FFMPEG, '-filters'], capture_output=True, text=True, timeout=30)
filters = r.stdout + r.stderr
for f in ['subtitles', 'ass', 'drawtext']:
    if f in filters: print(f"  ✅ Filter '{f}' available")
    else: print(f"  ❌ Filter '{f}' not available")

# Step 1: Convert all to TS first
print("\n=== Step 1: Convert all to MPEG-TS ===")
ts_files = []
for i, s in enumerate(shots):
    in_path = os.path.join(ASSETS, s)
    ts_path = os.path.join(ASSETS, s.replace('.mp4', '.ts'))
    if os.path.exists(ts_path):
        print(f"  [{i+1}/23] ✅ {s} (cached)")
        ts_files.append(ts_path)
        continue
    cmd = [FFMPEG, '-i', in_path, '-c', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'mpegts', '-y', ts_path]
    subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if os.path.exists(ts_path):
        ts_files.append(ts_path)
        print(f"  [{i+1}/23] ✅ {s}")
    else:
        print(f"  [{i+1}/23] ❌ {s}")

# Step 2: Concat TS one by one
print("\n=== Step 2: Concat TS files (sequential) ===")
current = ts_files[0]
for i, ts in enumerate(ts_files[1:], 2):
    out_ts = os.path.join(ASSETS, f'_temp_concat.ts')
    cmd = [FFMPEG, '-i', f"concat:{current}|{ts}", '-c', 'copy', '-y', out_ts]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if os.path.exists(out_ts):
        os.replace(out_ts, current)  # rename temp to current
        sz = os.path.getsize(current) / (1024*1024)
        print(f"  [{i}/23] Concatenated -> {sz:.1f} MB", end="\r")
    else:
        print(f"  [{i}/23] ❌ Failed at {shots[i-1]}")

print(f"\n  ✅ All concatenated")

# Step 3: Remux to MP4
print("\n=== Step 3: Remux TS to MP4 ===")
cmd = [FFMPEG, '-i', current, '-c', 'copy', '-bsf:a', 'aac_adtstoasc', '-y', TEMP_VID]
subprocess.run(cmd, capture_output=True, text=True, timeout=120)
sz = os.path.getsize(TEMP_VID) / (1024*1024)
probe = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', TEMP_VID],
                       capture_output=True, text=True, timeout=30)
vid_dur = float(probe.stdout.strip() or 0)
print(f"  Video only: {sz:.1f} MB, {vid_dur:.2f}s")

# Step 4: Add audio + subtitles (using ass filter if available, else no subs)
print("\n=== Step 4: Add audio + subtitles ===")
probe_a = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', AUDIO],
                         capture_output=True, text=True, timeout=30)
audio_dur = float(probe_a.stdout.strip() or 0)
print(f"  Audio: {audio_dur:.2f}s")

# Try to use ass filter if available
sub_filter = ""
if 'ass' in filters:
    simple_ass = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\lyrics.ass'
    shutil.copy2(SUBTITLES, simple_ass)
    sub_filter = f"-vf ass='{simple_ass}'"
    print(f"  Using 'ass' filter for subtitles")

cmd_final = [
    FFMPEG, '-i', TEMP_VID, '-i', AUDIO,
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
    '-pix_fmt', 'yuv420p', '-r', '24',
    '-c:a', 'aac', '-b:a', '192k',
    '-map', '0:v:0', '-map', '1:a:0', '-shortest',
]

if sub_filter:
    cmd_final.extend(sub_filter.split())

cmd_final.extend(['-y', OUTPUT])

result = subprocess.run(cmd_final, capture_output=True, text=True, timeout=600)
if result.returncode != 0:
    print(f"  ❌ Error: {result.stderr[-300:]}")
    sys.exit(1)

sz_out = os.path.getsize(OUTPUT) / (1024*1024)
probe_out = subprocess.run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', OUTPUT],
                           capture_output=True, text=True, timeout=30)
out_dur = float(probe_out.stdout.strip() or 0)
print(f"\n  ✅ Final MV: {sz_out:.1f} MB, {out_dur:.2f}s")

# Cleanup TS files
print(f"\n  Cleaning temp files...")
for fn in os.listdir(ASSETS):
    if fn.endswith('.ts'):
        try: os.remove(os.path.join(ASSETS, fn))
        except: pass

print(f"\n{'='*50}")
print(f"🎉🎉🎉 MV COMPOSITION COMPLETE! 🎉🎉🎉")
print(f"📂 {OUTPUT}")
print(f"   Size: {sz_out:.1f} MB")
print(f"   Duration: {out_dur:.2f}s ({out_dur/60:.1f} min)")
print(f"   Subtitles: {'✅' if sub_filter else '⚠️ Not available in this ffmpeg'}")
