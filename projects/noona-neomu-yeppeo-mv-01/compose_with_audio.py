#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix audio: convert m4a to wav, then compose with video."""
import os, subprocess, shutil

ASSETS = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
AUDIO_M4A = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.m4a'
AUDIO_WAV = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.wav'
AUDIO_MP3 = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\audio\original_song.mp3'
VIDEO_ONLY = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\video_only.mp4'
OUTPUT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final.mp4'
FFMPEG = r'C:\bin\ffmpeg.exe'

# Check video-only from previous step
for vpath in [VIDEO_ONLY, r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\video_concat.mp4']:
    if os.path.exists(vpath) and os.path.getsize(vpath) > 0:
        VIDEO_ONLY = vpath
        break

if not os.path.exists(VIDEO_ONLY) or os.path.getsize(VIDEO_ONLY) == 0:
    print("No video-only MP4 found. Need to concatenate first.")
    # Quick: use existing TS or recreate from shots
    shots = [f"shot_{i:02d}.mp4" for i in range(1, 24)]
    ts_list = []
    for s in shots:
        in_path = os.path.join(ASSETS, s)
        ts_path = os.path.join(ASSETS, s.replace('.mp4', '.ts'))
        if not os.path.exists(ts_path):
            subprocess.run([FFMPEG, '-i', in_path, '-c', 'copy', '-bsf:v', 'h264_mp4toannexb', '-f', 'mpegts', '-y', ts_path],
                           capture_output=True, timeout=60)
        ts_list.append(ts_path)
    
    # Concat
    current = ts_list[0]
    for i, ts in enumerate(ts_list[1:], 2):
        out_path = os.path.join(ASSETS, '_t.ts')
        subprocess.run([FFMPEG, '-i', f"concat:{current}|{ts}", '-c', 'copy', '-y', out_path],
                       capture_output=True, timeout=120)
        if os.path.exists(out_path):
            if current != ts_list[0]:
                try: os.remove(current)
                except: pass
            os.replace(out_path, current)
    
    subprocess.run([FFMPEG, '-i', current, '-c', 'copy', '-bsf:a', 'aac_adtstoasc', '-y', VIDEO_ONLY],
                   capture_output=True, timeout=120)
    print(f"Video created: {VIDEO_ONLY}")

vid_sz = os.path.getsize(VIDEO_ONLY) / (1024*1024)
print(f"Video only: {vid_sz:.1f} MB")

# Step 1: Convert audio to WAV (old ffmpeg can handle this)
print("\n=== Step 1: Convert audio to WAV ===")
if not os.path.exists(AUDIO_WAV):
    subprocess.run([FFMPEG, '-i', AUDIO_M4A, '-acodec', 'pcm_s16le', '-ar', '44100', '-ac', '2', '-y', AUDIO_WAV],
                   capture_output=True, timeout=120)
    if os.path.exists(AUDIO_WAV):
        sz = os.path.getsize(AUDIO_WAV) / (1024*1024)
        print(f"  ✅ WAV: {sz:.1f} MB")
    else:
        print(f"  ❌ WAV conversion failed")
        # Try MP3 as fallback
        subprocess.run([FFMPEG, '-i', AUDIO_M4A, '-acodec', 'libmp3lame', '-ar', '44100', '-ab', '192k', '-y', AUDIO_MP3],
                       capture_output=True, timeout=120)
        if os.path.exists(AUDIO_MP3):
            print(f"  ✅ MP3 fallback: {os.path.getsize(AUDIO_MP3)/(1024*1024):.1f} MB")
            AUDIO_WAV = AUDIO_MP3
else:
    print(f"  ✅ WAV already exists")

# Step 2: Compose with audio
print("\n=== Step 2: Compose final MV ===")
result = subprocess.run([
    FFMPEG, '-i', VIDEO_ONLY, '-i', AUDIO_WAV,
    '-c:v', 'copy',
    '-c:a', 'aac', '-b:a', '192k',
    '-map', '0:v:0', '-map', '1:a:0', '-shortest',
    '-y', OUTPUT
], capture_output=True, text=True, timeout=300)

out_sz = os.path.getsize(OUTPUT) / (1024*1024) if os.path.exists(OUTPUT) and os.path.getsize(OUTPUT) > 0 else 0

if out_sz > 0:
    print(f"  ✅ Final MV: {out_sz:.1f} MB")
else:
    print(f"  ❌ AAC failed, trying MP3 audio codec...")
    result = subprocess.run([
        FFMPEG, '-i', VIDEO_ONLY, '-i', AUDIO_WAV,
        '-c:v', 'copy',
        '-c:a', 'libmp3lame', '-b:a', '192k',
        '-map', '0:v:0', '-map', '1:a:0', '-shortest',
        '-y', OUTPUT
    ], capture_output=True, text=True, timeout=300)
    
    out_sz = os.path.getsize(OUTPUT) / (1024*1024) if os.path.exists(OUTPUT) else 0
    if out_sz > 0:
        print(f"  ✅ Final MV (MP3 audio): {out_sz:.1f} MB")
    else:
        print(f"  ❌ Still failed: {result.stderr[-300:]}")
        exit(1)

# Step 3: Verify
print(f"\n{'='*50}")
print(f"🎉 MV COMPOSITION COMPLETE! 🎉")
print(f"📂 {OUTPUT}")
print(f"   Size: {out_sz:.1f} MB")

# List files
print(f"\n📁 Project output files:")
for f in sorted(os.listdir(r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01')):
    fp = os.path.join(r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01', f)
    if os.path.isfile(fp) and not f.endswith('.py') and not f.endswith('.json') and not f.endswith('.md') and not f.endswith('.ass'):
        sz = os.path.getsize(fp) / (1024*1024)
        if sz > 1:
            print(f"   {f}: {sz:.1f} MB")
