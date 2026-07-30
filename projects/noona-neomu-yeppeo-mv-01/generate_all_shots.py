#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch generate all 23 MV shots using Yinghe Seedance 2.0 API."""
import os, json, time, requests, uuid
from pathlib import Path

# Load .env
with open('.env', 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            parts = line.split('=', 1)
            key = parts[0].strip()
            val = parts[1].strip()
            if '#' in val:
                val = val.split('#')[0].strip()
            if val.startswith('"') and val.endswith('"'):
                val = val[1:-1]
            if val.startswith("'") and val.endswith("'"):
                val = val[1:-1]
            os.environ[key] = val

API_KEY = os.environ.get('VIDEO_API_KEY', '')
BASE_URL = os.environ.get('VIDEO_API_BASE_URL', 'https://api-aigc.fzyinghe.com').rstrip('/')
MODEL = os.environ.get('VIDEO_MODEL', 'doubao-seedance-2.0')

# Load storyboard
with open('projects/noona-neomu-yeppeo-mv-01/storyboard.json', 'r', encoding='utf-8') as f:
    sb = json.load(f)

ASSETS_DIR = Path('projects/noona-neomu-yeppeo-mv-01/assets')
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

SHOTS = sb['shots']

def create_task(shot):
    """Create a video generation task and return task_id."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "Idempotency-Key": str(uuid.uuid4()),
    }
    
    prompt = shot.get('seedancePrompt', shot.get('sceneDescription', ''))
    duration = shot['durationSec']
    
    # For montage shots (9, 15), keep slightly longer
    payload = {
        "model": MODEL,
        "content": [{"type": "text", "text": prompt}],
        "generate_audio": False,
        "ratio": "16:9",
        "duration": duration,
        "watermark": False,
    }
    
    resp = requests.post(f"{BASE_URL}/video/generation/tasks", headers=headers, json=payload, timeout=30)
    data = resp.json()
    
    if data.get('code') != 200:
        return None, f"Error: {data.get('msg', 'unknown')}"
    
    task_id = data.get('data', {}).get('taskId')
    return task_id, None

def poll_task(task_id, shot_num, max_wait=600):
    """Poll until task completes, return video URL."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    query_url = f"{BASE_URL}/video/generation/tasks/{task_id}"
    deadline = time.time() + max_wait
    
    dots = 0
    while time.time() < deadline:
        time.sleep(5)
        try:
            resp = requests.get(query_url, headers=headers, timeout=30)
            data = resp.json().get('data', {})
        except Exception as e:
            continue
        
        status = str(data.get('status', '')).upper()
        dots += 1
        if dots % 12 == 0:  # Every 60s
            print(f"      Shot {shot_num:02d}: still processing... ({dots*5}s)")
        
        if status == 'SUCCESS':
            return data.get('resultUrl'), None
        if status in ('FAILED', 'CANCELLED'):
            return None, f"{status}: {data.get('failReason', 'unknown')}"
    
    return None, "TIMEOUT"

def download_video(url, output_path):
    """Download video from URL to local path."""
    resp = requests.get(url, stream=True, timeout=300)
    resp.raise_for_status()
    with open(output_path, 'wb') as f:
        for chunk in resp.iter_content(chunk_size=1 << 20):
            f.write(chunk)
    return True

# Process all shots
results = []
for shot in SHOTS:
    sn = shot['shotNumber']
    name = shot.get('shotName', f'Shot {sn:02d}')
    duration = shot['durationSec']
    
    print(f"\n[{sn:02d}/23] {name} ({duration}s) - submitting task...")
    
    task_id, err = create_task(shot)
    if err:
        print(f"      ❌ Task creation failed: {err}")
        results.append({"shot": sn, "status": "failed", "error": err})
        continue
    
    print(f"      ✅ Task submitted! taskId={task_id}")
    print(f"      Waiting for completion...")
    
    video_url, err = poll_task(task_id, sn)
    if err:
        print(f"      ❌ Generation failed: {err}")
        results.append({"shot": sn, "task_id": task_id, "status": "failed", "error": err})
        continue
    
    output_file = ASSETS_DIR / f"shot_{sn:02d}.mp4"
    print(f"      ✅ Generated! Downloading to {output_file.name}...")
    
    download_video(video_url, output_file)
    file_size = os.path.getsize(output_file) / (1024*1024)
    print(f"      ✅ Downloaded! Size: {file_size:.1f} MB")
    
    results.append({
        "shot": sn, 
        "task_id": task_id, 
        "status": "success", 
        "file": str(output_file),
        "size_mb": round(file_size, 1)
    })
    
    # Small pause between tasks
    time.sleep(1)

# Summary
success = sum(1 for r in results if r["status"] == "success")
failed = sum(1 for r in results if r["status"] == "failed")
print(f"\n{'='*50}")
print(f"BATCH GENERATION COMPLETE")
print(f"  Total: {len(results)}")
print(f"  Success: {success}")
print(f"  Failed: {failed}")

# Save manifest
with open(ASSETS_DIR / 'manifest.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"  Manifest saved to assets/manifest.json")
