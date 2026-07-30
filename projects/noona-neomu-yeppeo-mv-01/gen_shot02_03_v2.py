#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Submit Shot 02 & 03 concurrently, poll both, save task_ids for recovery."""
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

TASKS_FILE = os.path.join(ASSETS_DIR, 'task_ids.json')

# Load existing tasks if any
tasks = {}
if os.path.exists(TASKS_FILE):
    with open(TASKS_FILE, 'r') as f:
        tasks = json.load(f)
    print(f"Loaded {len(tasks)} existing task IDs")

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}

def submit_shot(shot_idx):
    """Submit a shot and save task_id."""
    shot = sb['shots'][shot_idx]
    sn = shot['shotNumber']
    prompt = shot.get('seedancePrompt', '')
    duration = shot['durationSec']
    name = shot.get('shotName', f'Shot {sn:02d}')
    
    hid = {"Idempotency-Key": str(uuid.uuid4())}
    all_h = {**headers, **hid}
    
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
            tasks[str(sn)] = {"task_id": task_id, "shot_num": sn, "name": name, "duration": duration}
            with open(TASKS_FILE, 'w') as f:
                json.dump(tasks, f, indent=2)
            print(f"[Shot {sn:02d}] ✅ Submitted: {task_id}")
            return task_id
        else:
            print(f"[Shot {sn:02d}] ❌ {data.get('msg', 'no taskId')}")
    except Exception as e:
        print(f"[Shot {sn:02d}] ❌ Error: {e}")
    return None

def poll_shot(sn):
    """Poll a single shot until done. Returns output path or None."""
    info = tasks.get(str(sn))
    if not info:
        return None
    task_id = info["task_id"]
    
    try:
        r = requests.get(f"{BASE_URL}/video/generation/tasks/{task_id}", headers=headers, timeout=30)
        d = r.json().get('data', {})
        status = str(d.get('status', '')).upper()
        
        if status == 'SUCCESS':
            video_url = d.get('resultUrl')
            if video_url:
                out_path = os.path.join(ASSETS_DIR, f"shot_{sn:02d}.mp4")
                print(f"  [Shot {sn:02d}] ✅ Generated! Downloading...")
                r2 = requests.get(video_url, stream=True, timeout=300)
                r2.raise_for_status()
                with open(out_path, 'wb') as f:
                    for chunk in r2.iter_content(1<<20):
                        f.write(chunk)
                sz = os.path.getsize(out_path) / (1024*1024)
                print(f"  [Shot {sn:02d}] ✅ Downloaded ({sz:.1f} MB)")
                return out_path
        elif status in ('FAILED', 'CANCELLED'):
            print(f"  [Shot {sn:02d}] ❌ {status}: {d.get('failReason', 'unknown')}")
            return "failed"
    except Exception as e:
        pass
    return None

# Step 1: Check if tasks already exist; if not, submit
for idx in [1, 2]:  # Shot 02 (idx=1), Shot 03 (idx=2)
    sn = sb['shots'][idx]['shotNumber']
    if str(sn) not in tasks:
        submit_shot(idx)
    else:
        tid = tasks[str(sn)]["task_id"]
        print(f"[Shot {sn:02d}] Already submitted: {tid}")

print(f"\n{'='*60}")
print(f"Task IDs saved to: {TASKS_FILE}")
print(f"Now polling both shots until complete...")
print(f"(Interrupt safe - task IDs are saved)")

# Step 2: Poll both concurrently
start_time = time.time()
deadline = start_time + 600
completed = set()

while len(completed) < 2 and time.time() < deadline:
    for sn_str in [str(sb['shots'][1]['shotNumber']), str(sb['shots'][2]['shotNumber'])]:
        if sn_str in completed:
            continue
        result = poll_shot(sn_str)
        if result == "failed":
            completed.add(sn_str)
        elif result:
            completed.add(sn_str)
            print(f"  Shot {sn_str}: done!")
    
    elapsed = int(time.time() - start_time)
    print(f"  [{elapsed}s] Completed: {len(completed)}/2", end="\r")
    
    if len(completed) < 2:
        time.sleep(10)

print(f"\n\n{'='*60}")
elapsed = int(time.time() - start_time)
print(f"Done in {elapsed}s!")
print(f"Completed shots: {sorted(completed)}")

# List all shot files
for f in sorted(os.listdir(ASSETS_DIR)):
    if f.startswith("shot_") and f.endswith(".mp4"):
        sz = os.path.getsize(os.path.join(ASSETS_DIR, f)) / (1024*1024)
        print(f"  {f}: {sz:.1f} MB")
