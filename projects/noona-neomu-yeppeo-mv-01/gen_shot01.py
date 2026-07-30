#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate just Shot 01 for testing."""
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

# Shot 01 prompt
shot = sb['shots'][0]
prompt = shot.get('seedancePrompt', '')
duration = shot['durationSec']

print(f"Submitting Shot 01...")
print(f"Duration: {duration}s")
print(f"Prompt: {prompt[:120]}...")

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
print(f"Task submitted: {task_id}")

# Poll
start = time.time()
deadline = start + 600
while time.time() < deadline:
    time.sleep(10)
    try:
        r = requests.get(f"{BASE_URL}/video/generation/tasks/{task_id}", headers=headers, timeout=30)
        d = r.json().get('data', {})
        status = str(d.get('status', '')).upper()
        elapsed = int(time.time() - start)
        print(f"[{elapsed}s] Status: {status}")
        
        if status == 'SUCCESS':
            video_url = d.get('resultUrl')
            out_path = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets\shot_01.mp4'
            print(f"Downloading from {video_url}...")
            r2 = requests.get(video_url, stream=True, timeout=300)
            r2.raise_for_status()
            with open(out_path, 'wb') as f:
                for chunk in r2.iter_content(1<<20):
                    f.write(chunk)
            sz = os.path.getsize(out_path) / (1024*1024)
            print(f"\n✅ DONE! Downloaded to:")
            print(f"   {out_path}")
            print(f"   Size: {sz:.1f} MB")
            exit(0)
        elif status in ('FAILED', 'CANCELLED'):
            print(f"❌ {status}: {d.get('failReason', 'unknown')}")
            exit(1)
    except Exception as e:
        print(f"Poll error: {e}")

print("❌ Timeout after 600s")
