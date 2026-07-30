#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate Shot 02 and Shot 03 only."""
import os, json, time, requests, uuid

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

ASSETS_DIR = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
os.makedirs(ASSETS_DIR, exist_ok=True)

def gen_shot(shot_idx):
    shot = sb['shots'][shot_idx]
    sn = shot['shotNumber']
    prompt = shot.get('seedancePrompt', '')
    duration = shot['durationSec']
    name = shot.get('shotName', f'Shot {sn:02d}')
    
    print(f"\n{'='*60}")
    print(f"[Shot {sn:02d}] {name} ({duration}s)")
    print(f"{'='*60}")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "Idempotency-Key": str(uuid.uuid4()),
    }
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
    task_id = data.get('data', {}).get('taskId')
    print(f"  ✅ Submitted: {task_id}")
    
    start = time.time()
    deadline = start + 600
    while time.time() < deadline:
        time.sleep(10)
        try:
            r = requests.get(f"{BASE_URL}/video/generation/tasks/{task_id}", headers=headers, timeout=30)
            d = r.json().get('data', {})
            status = str(d.get('status', '')).upper()
            elapsed = int(time.time() - start)
            
            if elapsed % 30 < 10:
                print(f"  [{elapsed}s] {status}")
            
            if status == 'SUCCESS':
                video_url = d.get('resultUrl')
                out_path = os.path.join(ASSETS_DIR, f"shot_{sn:02d}.mp4")
                print(f"  ✅ Generated! Downloading...")
                r2 = requests.get(video_url, stream=True, timeout=300)
                r2.raise_for_status()
                with open(out_path, 'wb') as f:
                    for chunk in r2.iter_content(1<<20):
                        f.write(chunk)
                sz = os.path.getsize(out_path) / (1024*1024)
                print(f"  ✅ Downloaded: {out_path} ({sz:.1f} MB)")
                return out_path
            elif status in ('FAILED', 'CANCELLED'):
                print(f"  ❌ {status}: {d.get('failReason', 'unknown')}")
                return None
        except Exception as e:
            pass
    
    print(f"  ❌ Timeout after 600s")
    return None

# Shot 02 (idx=1)
path2 = gen_shot(1)

# Shot 03 (idx=2)
path3 = gen_shot(2)

print(f"\n{'='*60}")
print(f"✅ 完成！")
if path2: print(f"   Shot 02: {path2}")
if path3: print(f"   Shot 03: {path3}")
