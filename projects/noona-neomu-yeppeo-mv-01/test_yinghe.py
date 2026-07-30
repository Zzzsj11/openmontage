#!/usr/bin/env python3
"""Test Yinghe video generation for Shot 1."""
import sys, json
sys.path.insert(0, '.')

from tools.video.yinghe_video import YingheVideo

tool = YingheVideo()
print(f"Status: {tool.get_status().value}")

result = tool.execute({
    "prompt": "韩式青春电影风格，静谧抒情氛围。清晨空房间，白色亚麻窗帘在微风中轻摆，阳光从窗户洒入在木地板上形成温暖光斑。桌上放着一杯凉咖啡和一本翻开的手写笔记本。大远景，平视角度，缓慢横摇运镜。暖金色调，柔和晨光，高清电影质感。",
    "duration": 7,
    "ratio": "16:9",
    "generate_audio": False,
    "watermark": False,
    "output_path": "projects/noona-neomu-yeppeo-mv-01/assets/shot_01_test.mp4"
})

if result.success:
    print(f"SUCCESS! Output: {result.data.get('output')}")
    print(json.dumps(result.data, ensure_ascii=False, indent=2))
else:
    print(f"FAILED: {result.error}")
