#!/usr/bin/env python3
import os, time, requests, uuid, json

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
ASSETS_DIR = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'

# Modified prompt for Shot 21 - avoid "公交车" keyword
prompt = """韩式青春电影风格，流动回忆氛围。夜晚的车内，18岁韩系少年坐在副驾驶座靠窗，头轻轻靠在车窗玻璃上。车窗外城市夜景的流光快速滑过，他的脸映在玻璃上与窗外灯火重叠形成双重影像。他望着窗外出神，嘴角带着淡淡的微笑，手指在膝盖上轻轻打着拍子。车内暖色灯光与窗外冷色夜景在玻璃上交叠形成美丽层次。近景，平视角度，固定镜头。高清电影质感，人物面部稳定不变形，保持无字幕，不要生成水印，不要生成Logo。"""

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
    "duration": 11,
    "watermark": False,
}

print(f"Resubmitting Shot 21 (夜车流光)...")
print(f"Duration: 11s")
print(f"Modified prompt (removed '公交车')")

resp = requests.post(f"{BASE_URL}/video/generation/tasks", headers=headers, json=payload, timeout=30)
data = resp.json()
task_id = data.get('data', {}).get('taskId')
print(f"Task: {task_id}")

start = time.time()
deadline = start + 600
while time.time() < deadline:
    time.sleep(10)
    try:
        r = requests.get(f"{BASE_URL}/video/generation/tasks/{task_id}", headers=headers, timeout=30)
        d = r.json().get('data', {})
        status = str(d.get('status', '')).upper()
        elapsed = int(time.time() - start)
        print(f"  [{elapsed}s] {status}")
        
        if status == 'SUCCESS':
            video_url = d.get('resultUrl')
            out_path = os.path.join(ASSETS_DIR, "shot_21.mp4")
            print(f"  Downloading...")
            r2 = requests.get(video_url, stream=True, timeout=300)
            r2.raise_for_status()
            with open(out_path, 'wb') as f:
                for chunk in r2.iter_content(1<<20):
                    f.write(chunk)
            sz = os.path.getsize(out_path) / (1024*1024)
            print(f"\n✅ Shot 21 done! ({sz:.1f} MB): {out_path}")
            exit(0)
        elif status in ('FAILED', 'CANCELLED'):
            print(f"❌ {status}: {d.get('failReason', 'unknown')}")
            exit(1)
    except Exception as e:
        pass

print("❌ Timeout")
