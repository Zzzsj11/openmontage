#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resume polling saved task IDs for Shot 02 & 03."""
import os, json, time, requests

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
ASSETS_DIR = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'

with open(os.path.join(ASSETS_DIR, 'task_ids.json'), 'r') as f:
    tasks = json.load(f)

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}

print(f"Resuming: monitoring {len(tasks)} tasks...")
for sn, info in tasks.items():
    print(f"  Shot {sn}: taskId={info['task_id']} ({info['name']})")

start_time = time.time()
deadline = start_time + 600
completed = set()

while len(completed) < len(tasks) and time.time() < deadline:
    for sn_str, info in tasks.items():
        if sn_str in completed:
            continue
        task_id = info["task_id"]
        try:
            r = requests.get(f"{BASE_URL}/video/generation/tasks/{task_id}", headers=headers, timeout=30)
            d = r.json().get('data', {})
            status = str(d.get('status', '')).upper()
            
            if status == 'SUCCESS':
                video_url = d.get('resultUrl')
                if video_url:
                    out_path = os.path.join(ASSETS_DIR, f"shot_{int(sn_str):02d}.mp4")
                    print(f"\n[Shot {sn_str}] ✅ Generated! Downloading...")
                    r2 = requests.get(video_url, stream=True, timeout=300)
                    r2.raise_for_status()
                    with open(out_path, 'wb') as f:
                        for chunk in r2.iter_content(1<<20):
                            f.write(chunk)
                    sz = os.path.getsize(out_path) / (1024*1024)
                    print(f"[Shot {sn_str}] ✅ Downloaded: {out_path} ({sz:.1f} MB)")
                    completed.add(sn_str)
            elif status in ('FAILED', 'CANCELLED'):
                reason = d.get('failReason', 'unknown')
                print(f"\n[Shot {sn_str}] ❌ {status}: {reason}")
                completed.add(sn_str)
        except Exception as e:
            pass
    
    elapsed = int(time.time() - start_time)
    remaining = len(tasks) - len(completed)
    if remaining > 0:
        print(f"  [{elapsed}s] {len(completed)}/{len(tasks)} done, {remaining} remaining...")
    time.sleep(10)

elapsed = int(time.time() - start_time)
print(f"\n{'='*50}")
print(f"Done in {elapsed}s! Completed: {len(completed)}/{len(tasks)}")

for f in sorted(os.listdir(ASSETS_DIR)):
    if f.startswith("shot_") and f.endswith(".mp4"):
        sz = os.path.getsize(os.path.join(ASSETS_DIR, f)) / (1024*1024)
        print(f"  ✅ {f} ({sz:.1f} MB)")
