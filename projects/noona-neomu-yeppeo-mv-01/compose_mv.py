#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compose the final MV: stitch clips + sync audio + burn subtitles."""
import os, subprocess, json, sys

ASSETS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
AUDIO = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.m4a'
SUBTITLES = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\idea\song-lyrics.ass'
FFMPEG = r'C:\bin\ffmpeg.exe'
FFPROBE = r'C:\bin\ffprobe.exe'

OUTPUT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final.mp4'
TEMP_CONCAT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\concat_list.txt'
TEMP_VIDEO = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_temp.mp4'

# Shot order and durations
shots = [
    "shot_01.mp4", "shot_02.mp4", "shot_03.mp4", "shot_04.mp4",
    "shot_05.mp4", "shot_06.mp4", "shot_07.mp4", "shot_08.mp4",
    "shot_09.mp4", "shot_10.mp4", "shot_11.mp4", "shot_12.mp4",
    "shot_13.mp4", "shot_14.mp4", "shot_15.mp4", "shot_16.mp4",
    "shot_17.mp4", "shot_18.mp4", "shot_19.mp4", "shot_20.mp4",
    "shot_21.mp4", "shot_22.mp4", "shot_23.mp4",
]

# Step 1: Create concat file
print("=== Step 1: Creating concat demuxer file ===")
with open(TEMP_CONCAT, 'w', encoding='utf-8') as f:
    for s in shots:
        f.write(f"file '{os.path.join(ASSETS, s)}'\n")
print(f"  ✅ Concat file created with {len(shots)} entries")

# Step 2: Stitch all shots (no audio from clips)
print("\n=== Step 2: Stitching video clips ===")
cmd_stitch = [
    r'C:\Python314\python.exe', '-m', 'ffmpeg',
    '-f', 'concat', '-safe', '0',
    '-i', TEMP_CONCAT,
    '-an',  # strip audio from clips
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '20',
    '-pix_fmt', 'yuv420p',
    '-r', '24',
    '-y',
    TEMP_VIDEO
]
# Use ffmpeg directly instead of python -m
cmd_stitch = [
    FFMPEG,
    '-f', 'concat', '-safe', '0',
    '-i', TEMP_CONCAT,
    '-an',
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '20',
    '-pix_fmt', 'yuv420p',
    '-r', '24',
    '-y',
    TEMP_VIDEO
]

print(f"  Running ffmpeg concat...")
result = subprocess.run(cmd_stitch, capture_output=True, text=True, timeout=300)
if result.returncode != 0:
    print(f"  ❌ Stitch failed: {result.stderr[-500:]}")
    sys.exit(1)
print(f"  ✅ Stitched video: {TEMP_VIDEO}")

# Check stitched duration
probe_dur = subprocess.run([
    FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
    '-of', 'csv=p=0', TEMP_VIDEO
], capture_output=True, text=True, timeout=30)
stitched_dur = float(probe_dur.stdout.strip() or 0)
print(f"  Stitched duration: {stitched_dur:.2f}s")

# Step 3: Get audio duration
probe_adur = subprocess.run([
    FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
    '-of', 'csv=p=0', AUDIO
], capture_output=True, text=True, timeout=30)
audio_dur = float(probe_adur.stdout.strip() or 0)
print(f"  Audio duration: {audio_dur:.2f}s")

# Step 4: Lay audio + burn subtitles
print("\n=== Step 3: Syncing audio + burning subtitles ===")

# For ASS subtitles, use the subtitles filter
# For Windows, need to escape path properly
sub_path = SUBTITLES.replace('\\', '/').replace(':', '\\\\:')
# Actually let me use a simpler approach - copy the ASS file to a clean path
SIMPLE_ASS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\lyrics.ass'
import shutil
shutil.copy2(SUBTITLES, SIMPLE_ASS)

cmd_final = [
    FFMPEG,
    '-i', TEMP_VIDEO,
    '-i', AUDIO,
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '18',
    '-pix_fmt', 'yuv420p',
    '-r', '24',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-map', '0:v:0',   # video from stitched
    '-map', '1:a:0',   # audio from song
    '-shortest',
    '-vf', f"subtitles='{SIMPLE_ASS}':original_size=1920x1080",
    '-y',
    OUTPUT
]

print(f"  Running final compose with subtitles...")
result = subprocess.run(cmd_final, capture_output=True, text=True, timeout=600)
if result.returncode != 0:
    print(f"  ❌ Compose failed: {result.stderr[-500:]}")
    sys.exit(1)
print(f"  ✅ Final MV: {OUTPUT}")

# Step 5: Verify
print("\n=== Step 4: Verification ===")
out_size = os.path.getsize(OUTPUT) / (1024*1024)
out_probe = subprocess.run([
    FFPROBE, '-v', 'error', '-show_entries', 'format=duration,size',
    '-of', 'json', OUTPUT
], capture_output=True, text=True, timeout=30)
out_info = json.loads(out_probe.stdout)
out_dur = float(out_info.get('format', {}).get('duration', 0))

print(f"  Output: {OUTPUT}")
print(f"  Size: {out_size:.1f} MB")
print(f"  Duration: {out_dur:.2f}s")
print(f"  Duration match: {'✅' if abs(out_dur - audio_dur) < 1.0 else '⚠️'}")
print(f"\n{'='*50}")
print(f"🎉 MV COMPOSITION COMPLETE!")
print(f"📂 {OUTPUT}")
