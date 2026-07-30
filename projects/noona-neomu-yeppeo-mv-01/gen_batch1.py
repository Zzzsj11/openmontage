#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch 1: Submit first 5 shots, poll and download."""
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

with open('projects/noona-neomu-yeppeo-mv-01/storyboard.json', 'r', encoding='utf-8') as f:
    sb = json.load(f)

SHOTS = sb['shots'][:5]  # First 5 shots
ASSETS_DIR = Path('projects/noona-neomu-yeppeo-mv-01/assets')

headers_post = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}

# Phase 1: Submit all 5 tasks
tasks = []
for shot in SHOTS:
    sn = shot['shotNumber']
    prompt = shot.get('seedancePrompt', '')
    duration = shot['durationSec']
    
    hid = {"Idempotency-Key": str(uuid.uuid4())}
    all_h = {**headers_post, **hid}
    
    payload = {
        "model": MODEL,
        "content": [{"type": "text", "text": prompt}],
        "generate_audio": False,
        "ratio": "16:9",
        "duration": duration,
        "watermark": False,
    }
    
    try:
        resp = requests.post(f"{BASE_URL}/video/generation/tasks", headers=all_h, json=payload, timeout=30)
        data = resp.json()
        task_id = data.get('data', {}).get('taskId')
        if task_id:
            tasks.append({"shot": sn, "task_id": task_id, "prompt_preview": prompt[:60]})
            print(f"[Shot {sn:02d}] ✅ Submitted -> taskId: {task_id}")
        else:
            print(f"[Shot {sn:02d}] ❌ {data.get('msg', 'no taskId')}")
    except Exception as e:
        print(f"[Shot {sn:02d}] ❌ Error: {e}")
    time.sleep(1)

print(f"\n[Phase 1] Submitted {len(tasks)} tasks")

# Phase 2: Poll all until done
completed = {}
start_time = time.time()
deadline = start_time + 600  # 10 min max

while len(completed) < len(tasks) and time.time() < deadline:
    for t in tasks:
        sn = t['shot']
        if sn in completed:
            continue
        tid = t['task_id']
        try:
            resp = requests.get(f"{BASE_URL}/video/generation/tasks/{tid}", headers=headers_post, timeout=30)
            data = resp.json().get('data', {})
            status = str(data.get('status', '')).upper()
            
            if status == 'SUCCESS':
                video_url = data.get('resultUrl')
                if video_url:
                    out_file = ASSETS_DIR / f"shot_{sn:02d}.mp4"
                    print(f"\n[Shot {sn:02d}] ✅ Generated! Downloading...")
                    r = requests.get(video_url, stream=True, timeout=300)
                    r.raise_for_status()
                    with open(out_file, 'wb') as f:
                        for chunk in r.iter_content(1<<20):
                            f.write(chunk)
                    sz = os.path.getsize(out_file) / (1024*1024)
                    print(f"   ✅ Downloaded! {out_file.name} ({sz:.1f} MB)")
                    completed[sn] = {"file": str(out_file), "size_mb": round(sz, 1)}
            elif status in ('FAILED', 'CANCELLED'):
                reason = data.get('failReason', 'unknown')
                print(f"\n[Shot {sn:02d}] ❌ {status}: {reason}")
                completed[sn] = {"error": f"{status}: {reason}"}
        except Exception as e:
            pass
    
    elapsed = int(time.time() - start_time)
    done_count = len(completed)
    total = len(tasks)
    if done_count < total:
        pending = [t['shot'] for t in tasks if t['shot'] not in completed]
        print(f"   [{elapsed}s] {done_count}/{total} done. Pending: {pending}")
    time.sleep(10)

print(f"\n=== Batch 1 Complete ({len(completed)}/{len(tasks)}) in {int(time.time()-start_time)}s ===")
for sn, info in sorted(completed.items()):
    if "file" in info:
        print(f"  Shot {sn:02d}: ✅ {info['file']} ({info['size_mb']} MB)")
    else:
        print(f"  Shot {sn:02d}: ❌ {info['error']}")
