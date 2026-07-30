#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate character three-view sheets for MV male & female leads."""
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

API_KEY = os.environ.get('IMAGE_API_KEY', os.environ.get('VIDEO_API_KEY', ''))
BASE_URL = os.environ.get('IMAGE_API_BASE_URL', 'https://api-aigc.fzyinghe.com').rstrip('/')
MODEL = os.environ.get('IMAGE_MODEL', 'gpt-image-2')

ASSETS_DIR = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\assets'
os.makedirs(ASSETS_DIR, exist_ok=True)

def gen_image(prompt, size, output_name, desc):
    """Submit image task, poll, download."""
    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "size": size,
        "n": 1,
    }
    
    print(f"\n[{desc}] Submitting task...")
    try:
        resp = requests.post(f"{BASE_URL}/image/generation/tasks", headers=headers, json=payload, timeout=30)
        data = resp.json()
    except Exception as e:
        print(f"  ❌ Create failed: {e}")
        return None
    
    if data.get('code') != 200:
        print(f"  ❌ Rejected: {data.get('msg', 'unknown')}")
        return None
    
    task_id = data.get('data', {}).get('taskId')
    print(f"  ✅ Task: {task_id}")
    
    # Poll
    query_url = f"{BASE_URL}/image/generation/tasks/{task_id}"
    deadline = time.time() + 180
    while time.time() < deadline:
        time.sleep(3)
        try:
            q = requests.get(query_url, headers=headers, timeout=30)
            d = (q.json() or {}).get('data') or {}
        except:
            continue
        status = str(d.get('status', '')).upper()
        if status == 'SUCCESS':
            urls = d.get('resultUrls') or ([d['resultUrl']] if d.get('resultUrl') else [])
            if not urls:
                print(f"  ❌ No URLs returned")
                return None
            out_path = os.path.join(ASSETS_DIR, output_name)
            print(f"  ✅ Generated! Downloading...")
            r = requests.get(urls[0], timeout=120)
            r.raise_for_status()
            with open(out_path, 'wb') as f:
                f.write(r.content)
            sz = os.path.getsize(out_path) / (1024*1024)
            print(f"  ✅ Saved: {out_path} ({sz:.1f} MB)")
            return out_path
        elif status in ('FAILED', 'CANCELLED'):
            print(f"  ❌ {status}: {d.get('failReason', 'unknown')}")
            return None
    print(f"  ❌ Timeout")
    return None

# === MALE LEAD THREE-VIEW (三视图) ===
male_prompt = """Korean teenage boy character three-view sheet, anime/manga style concept art clean design. Front view, side view, back view of an 18-year-old Korean male high school student. Slender build, dark brown slightly messy short hair, clear deep eyes. Wearing white button-up school shirt, dark slacks, white sneakers. Clean youthful charm, pure and sensitive look. Character design reference sheet, white background, professional manga style character turnarounds, consistent proportions, three poses showing front profile and back, detailed linework with subtle shading, no background, studio lighting reference sheet style."""

# === FEMALE LEAD THREE-VIEW (三视图) ===
female_prompt = """Korean young woman character three-view sheet, anime/manga style concept art clean design. Front view, side view, back view of a 25-year-old Korean woman with elegant artistic气质. Long black straight hair parted in the middle, gentle elegant features. Wearing cream white knitted cardigan over simple dress, beige long skirt, minimalist white shoes. Warm artistic feminine aura, mature yet her heart hasn't fully grown. Character design reference sheet, white background, professional manga style character turnarounds, consistent proportions, three poses showing front profile and back, detailed linework with subtle shading, no background, studio lighting reference sheet style."""

# Generate both
gen_image(male_prompt, "1024x1024", "character_male_threeview.png", "男主三视图")
gen_image(female_prompt, "1024x1024", "character_female_threeview.png", "女主三视图")

print(f"\n{'='*50}")
print(f"✅ 角色三视图生成完毕！")
print(f"📂 输出目录: {ASSETS_DIR}")
