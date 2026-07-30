#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test Yinghe API directly with requests."""
import os, json, uuid, time, requests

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

api_key = os.environ.get('VIDEO_API_KEY', '')
base_url = os.environ.get('VIDEO_API_BASE_URL', 'https://api-aigc.fzyinghe.com').rstrip('/')
model = os.environ.get('VIDEO_MODEL', 'doubao-seedance-2.0')

print(f"API Key: {api_key[:20]}...")
print(f"Base URL: {base_url}")
print(f"Model: {model}")

# Try a simple test - create a video task
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
    "Idempotency-Key": str(uuid.uuid4()),
}

payload = {
    "model": model,
    "content": [{"type": "text", "text": "A peaceful empty room at dawn with sunlight streaming through curtains"}],
    "generate_audio": False,
    "ratio": "16:9",
    "duration": 5,
    "watermark": False,
}

try:
    resp = requests.post(f"{base_url}/video/generation/tasks", headers=headers, json=payload, timeout=30)
    print(f"\nStatus code: {resp.status_code}")
    print(f"Response headers: {dict(resp.headers)}")
    try:
        data = resp.json()
        print(f"Response JSON: {json.dumps(data, ensure_ascii=False, indent=2)}")
    except:
        print(f"Raw response: {resp.text[:500]}")
except Exception as e:
    print(f"Request failed: {e}")
