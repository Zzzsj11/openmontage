#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch submit and poll all remaining MV shots (04-23). Tasks saved for recovery."""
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

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}

# Load existing tasks
tasks = {}
if os.path.exists(TASKS_FILE):
    with open(TASKS_FILE, 'r') as f:
        tasks = json.load(f)
    print(f"Loaded {len(tasks)} existing task IDs")

# Determine which shots still need submitting/completing
# Already have: shot_01.mp4 (manually), shot_02.mp4, shot_03.mp4
existing_videos = set()
for fname in os.listdir(ASSETS_DIR):
    if fname.startswith("shot_") and fname.endswith(".mp4"):
        sn = fname.replace("shot_", "").replace(".mp4", "")
        existing_videos.add(sn)

print(f"Existing videos: {sorted(existing_videos)}")

# Submit all remaining shots (04-23)
submit_count = 0
for shot in sb['shots']:
    sn = str(shot['shotNumber'])
    # Skip if already have video
    if sn in existing_videos:
        continue
    # Skip if already submitted
    if sn in tasks:
        continue
    
    prompt = shot.get('seedancePrompt', '')
    duration = shot['durationSec']
    name = shot.get('shotName', f'Shot {sn}')
    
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
            tasks[sn] = {"task_id": task_id, "shot_num": int(sn), "name": name, "duration": duration}
            # Save every submission
            with open(TASKS_FILE, 'w') as f:
                json.dump(tasks, f, indent=2)
            submit_count += 1
            print(f"[Shot {sn}] ✅ Submitted: {task_id} ({name})")
            time.sleep(0.5)  # Slight delay between submissions
        else:
            print(f"[Shot {sn}] ❌ {data.get('msg', 'no taskId')}")
    except Exception as e:
        print(f"[Shot {sn}] ❌ Error: {e}")

print(f"\nSubmitted {submit_count} new tasks. Total tracked: {len(tasks)}")
print(f"Task IDs saved to: {TASKS_FILE}")

# Now poll all tasks that don't have videos yet
pending = {sn: info for sn, info in tasks.items() if sn not in existing_videos}

if not pending:
    print("All shots already have videos! Nothing to poll.")
    # List them all
    for f in sorted(os.listdir(ASSETS_DIR)):
        if f.startswith("shot_") and f.endswith(".mp4"):
            sz = os.path.getsize(os.path.join(ASSETS_DIR, f)) / (1024*1024)
            print(f"  {f}: {sz:.1f} MB")
    exit(0)

print(f"\nPolling {len(pending)} pending shots...")
print("(Ctrl+C safe - task IDs are saved, just re-run to resume)")

start_time = time.time()
completed = set()

try:
    while len(completed) < len(pending) and time.time() < start_time + 1800:  # 30 min max
        for sn_str, info in list(pending.items()):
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
                        print(f"\n[Shot {sn_str}] ✅ {info['name']} completed! Downloading...")
                        r2 = requests.get(video_url, stream=True, timeout=300)
                        r2.raise_for_status()
                        with open(out_path, 'wb') as f:
                            for chunk in r2.iter_content(1<<20):
                                f.write(chunk)
                        sz = os.path.getsize(out_path) / (1024*1024)
                        print(f"[Shot {sn_str}] ✅ Downloaded ({sz:.1f} MB)")
                        completed.add(sn_str)
                elif status in ('FAILED', 'CANCELLED'):
                    reason = d.get('failReason', 'unknown')
                    print(f"\n[Shot {sn_str}] ❌ {status}: {reason}")
                    completed.add(sn_str)
            except Exception as e:
                pass
        
        elapsed = int(time.time() - start_time)
        remain = len(pending) - len(completed)
        if remain > 0:
            # Show which are still pending
            still_pending = [s for s in pending if s not in completed]
            print(f"  [{elapsed}s] {len(completed)}/{len(pending)} done | Pending: {still_pending}")
        time.sleep(15)

except KeyboardInterrupt:
    print(f"\n\n🛑 Interrupted! {len(completed)}/{len(pending)} done.")
    print(f"Task IDs saved — just re-run to resume polling.")

elapsed = int(time.time() - start_time)
print(f"\n{'='*50}")
print(f"Session complete! {elapsed}s elapsed")
print(f"Completed: {len(completed)}/{len(pending)}")

# Final file listing
print(f"\n📂 All assets:")
for f in sorted(os.listdir(ASSETS_DIR)):
    if f.startswith("shot_") and f.endswith(".mp4"):
        sz = os.path.getsize(os.path.join(ASSETS_DIR, f)) / (1024*1024)
        print(f"  ✅ {f} ({sz:.1f} MB)")
