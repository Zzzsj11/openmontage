#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate REAL human character reference photos for MV leads."""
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
    
    print(f"\n[{desc}] Submitting...")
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

# === MALE LEAD — REAL PHOTO ===
male_prompt = """Realistic photo portrait of an 18-year-old Korean teenage boy, clean cut handsome features, slightly messy dark brown short hair, clear deep sincere eyes, fair skin, slender lean build. Wearing a simple white button-up shirt, natural lighting, soft warm tones. Headshot looking at camera with a gentle shy smile, real human photography style, high quality DSLR portrait, shallow depth of field, neutral background, photorealistic, canonical character reference image for video production."""

# === FEMALE LEAD — REAL PHOTO ===
female_prompt = """Realistic photo portrait of a 25-year-old Korean woman (noona type), long straight black hair center-parted falling past shoulders, elegant gentle facial features, warm kind eyes with a hint of melancholy, fair glowing skin. Wearing a cream white knit cardigan, soft natural lighting. Headshot with a gentle warm smile, real human photography style, high quality DSLR portrait, shallow depth of field, neutral light gray background, photorealistic, canonical character reference image for video production."""

# Generate both — also generate full-body shots for reference
gen_image(male_prompt, "1024x1024", "character_male_headshot.png", "男主头像-真人")

female_headshot = f"""Realistic photo portrait of a 25-year-old Korean woman (noona/older sister type), long black straight hair center-parted falling past shoulders, elegant gentle facial features with warm kind eyes, fair glowing skin, natural beauty. Wearing a cream white knitted cardigan, soft natural window lighting. Headshot facing camera with a gentle warm smile, real human photography style, high quality DSLR portrait, shallow depth of field, neutral beige background, photorealistic, canonical character reference image for video production."""

gen_image(female_headshot, "1024x1024", "character_female_headshot.png", "女主头像-真人")

# Full body shots
male_full = """Full body real photo of an 18-year-old Korean teenage boy standing casually, slender build, dark brown slightly messy short hair. Wearing white button-up shirt untucked, dark slim trousers, white sneakers. Standing naturally with hands in pockets, looking slightly to the side with a soft thoughtful expression. Full length portrait, outdoor street background slightly blurred, afternoon golden sunlight, realistic human photography, high quality DSLR cinematic portrait, photorealistic, consistent character reference."""

female_full = """Full body real photo of a 25-year-old Korean woman standing elegantly, long black straight hair flowing gently in breeze. Wearing a cream white long knit cardigan over a simple dress, beige midi skirt, minimalist white shoes. Standing naturally under cherry blossom tree, looking off into distance with a soft contemplative expression. Full length portrait, spring outdoor background slightly blurred, soft natural sunlight, real human photography style, high quality DSLR cinematic portrait, photorealistic, consistent character reference."""

gen_image(male_full, "1024x1024", "character_male_fullbody.png", "男主全身-真人")
gen_image(female_full, "1024x1024", "character_female_fullbody.png", "女主全身-真人")

print(f"\n{'='*50}")
print(f"✅ 真人角色肖像生成完毕！")
print(f"📂 输出目录: {ASSETS_DIR}")
print(f"\n   文件列表:")
for fname in ["character_male_headshot.png", "character_female_headshot.png", 
              "character_male_fullbody.png", "character_female_fullbody.png"]:
    fpath = os.path.join(ASSETS_DIR, fname)
    if os.path.exists(fpath):
        sz = os.path.getsize(fpath) / (1024*1024)
        print(f"   ✅ {fname} ({sz:.1f} MB)")
    else:
        print(f"   ❌ {fname} (not found)")
