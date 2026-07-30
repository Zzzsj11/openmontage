#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 7: Publish - assemble delivery package."""
import os, shutil, hashlib

PROJECT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01'
RENDERS = os.path.join(PROJECT, 'renders')
os.makedirs(RENDERS, exist_ok=True)

# Source files
MV_SRC = os.path.join(PROJECT, 'noona_yeppeo_mv_final_subs.mp4')
STORYBOARD_MD = os.path.join(PROJECT, 'storyboard.md')
STORYBOARD_JSON = os.path.join(PROJECT, 'storyboard.json')

# Destination files
MV_DST = os.path.join(RENDERS, 'noona_yeppeo_mv_final.mp4')
SB_MD_DST = os.path.join(RENDERS, 'noona_yeppeo_storyboard.md')
SB_JSON_DST = os.path.join(RENDERS, 'noona_yeppeo_storyboard.json')

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1<<20), b''):
            h.update(chunk)
    return h.hexdigest()

print("=== Stage 7: Publish ===")

# Copy files
if os.path.exists(MV_SRC):
    shutil.copy2(MV_SRC, MV_DST)
    mv_size = os.path.getsize(MV_DST)
    mv_hash = sha256(MV_DST)
    print(f"  ✅ MV: {MV_DST} ({mv_size/(1024*1024):.1f} MB)")
else:
    print(f"  ❌ MV not found!")
    exit(1)

if os.path.exists(STORYBOARD_MD):
    shutil.copy2(STORYBOARD_MD, SB_MD_DST)
    print(f"  ✅ Storyboard MD: {SB_MD_DST}")

if os.path.exists(STORYBOARD_JSON):
    shutil.copy2(STORYBOARD_JSON, SB_JSON_DST)
    print(f"  ✅ Storyboard JSON: {SB_JSON_DST}")

# Publish log
log = {
    "version": "1.0",
    "deliverables": [
        {
            "file_name": "noona_yeppeo_mv_final.mp4",
            "file_path": MV_DST,
            "file_size_bytes": mv_size,
            "checksum": mv_hash,
            "checksum_algorithm": "sha256",
            "description": "Final MV: 누난 너무 예뻐 (Noona Neomu Yeppeo) - 23 shot AI music video"
        },
        {
            "file_name": "noona_yeppeo_storyboard.md",
            "file_path": SB_MD_DST,
            "description": "Human-readable storyboard with scene descriptions, camera directions, and Seedance prompts"
        },
        {
            "file_name": "noona_yeppeo_storyboard.json",
            "file_path": SB_JSON_DST,
            "description": "Machine-readable storyboard JSON with all 23 shot details and timestamps"
        }
    ],
    "metadata": {
        "project_id": "noona-neomu-yeppeo-mv-01",
        "song": "누난 너무 예뻐 (Noona Neomu Yeppeo) - SHINee",
        "artist": "SHINee",
        "duration_seconds": 207,
        "narrative_style": "linear叙事青春MV",
        "total_shots": 23,
        "provider": "英和Seedance 2.0 (doubao-seedance-2.0)",
        "total_cost_usd": 0,
        "generation_date": "2026-07-30",
        "resolution": "1280x720",
        "frame_rate": 24,
        "subtitles": "ASS karaoke (Korean+English) burned in",
        "composition_tool": "ffmpeg + imageio-ffmpeg v7.1",
        "pipeline": "music-video"
    }
}

import json
with open(os.path.join(RENDERS, 'publish_log.json'), 'w', encoding='utf-8') as f:
    json.dump(log, f, ensure_ascii=False, indent=2)

print(f"\n  ✅ Publish log created")

print(f"\n{'='*50}")
print(f"📦 Delivery Package:")
print(f"  📂 {RENDERS}")
print(f"  ├── noona_yeppeo_mv_final.mp4")
print(f"  ├── noona_yeppeo_storyboard.md")
print(f"  ├── noona_yeppeo_storyboard.json")
print(f"  └── publish_log.json")
print(f"{'='*50}")

# Write the publish log content to the project root for checkpoint
with open(os.path.join(PROJECT, 'publish_log.json'), 'w', encoding='utf-8') as f:
    json.dump(log, f, ensure_ascii=False, indent=2)
