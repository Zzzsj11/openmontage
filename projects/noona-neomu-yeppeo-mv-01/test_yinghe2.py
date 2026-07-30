#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test Yinghe video API with correct env loading."""
import sys, json, os

# Load .env manually
with open('.env', 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            parts = line.split('=', 1)
            key = parts[0].strip()
            val = parts[1].strip()
            # Remove quotes if present
            if val.startswith('"') and val.endswith('"'):
                val = val[1:-1]
            if val.startswith("'") and val.endswith("'"):
                val = val[1:-1]
            # Skip comment suffixes
            if '#' in val:
                val = val.split('#')[0].strip()
            os.environ[key] = val

print(f"VIDEO_API_KEY: {os.environ.get('VIDEO_API_KEY', 'NOT SET')[:20]}...")
print(f"VIDEO_API_BASE_URL: {os.environ.get('VIDEO_API_BASE_URL', 'NOT SET')}")
print(f"VIDEO_MODEL: {os.environ.get('VIDEO_MODEL', 'NOT SET')}")

sys.path.insert(0, '.')
from tools.video.yinghe_video import YingheVideo

tool = YingheVideo()
print(f"Tool status: {tool.get_status().value}")
print(f"API Key from tool: {tool.api_key[:20]}...")
print(f"Base URL: {tool.base_url}")

# Test with minimal params - just to check connectivity
result = tool.execute({
    "prompt": "A peaceful empty room at dawn, white curtains swaying in gentle breeze, sunlight streaming through window onto wooden floor, cinematic atmosphere",
    "duration": 5,
    "ratio": "16:9",
    "generate_audio": False,
    "watermark": False,
    "output_path": "projects/noona-neomu-yeppeo-mv-01/assets/shot_01_test.mp4"
})

print(f"\nResult success: {result.success}")
if result.success:
    print(f"Output: {result.data}")
else:
    print(f"Error: {result.error}")
    print(f"Error type: {type(result.error)}")
