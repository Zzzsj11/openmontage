"""Run the export bundle tool and write the publish checkpoint."""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')

from tools.publishers.export_bundle import ExportBundle

tool = ExportBundle()

# Chapters from the script
chapters = [
    {"start_seconds": 0, "title": "太阳一秒钟的能量"},
    {"start_seconds": 3, "title": "= 90亿颗氢弹"},
    {"start_seconds": 6.5, "title": "人类核武器 vs 太阳"},
    {"start_seconds": 13.5, "title": "22亿分之一"},
    {"start_seconds": 19.5, "title": "支撑整个生物圈"},
    {"start_seconds": 25.5, "title": "最慷慨的馈赠"},
]

result = tool.execute({
    "video_path": "projects/taiyang-30s-explainer/output.mp4",
    "title": "太阳一秒钟的能量 - 30秒科普",
    "project_name": "taiyang-30s-explainer",
    "description": "太阳每秒钟释放的能量相当于90亿颗百万吨级氢弹，而地球只接收到了其中22亿分之一——却足以支撑起整个地球生命。\n\n#科学 #天文 #太阳 #科普",
    "tags": ["太阳", "科普", "天文", "宇宙", "科学", "能量", "30秒科普"],
    "hashtags": ["太阳", "科普", "宇宙", "科学", "天文", "能量"],
    "chapters": chapters,
    "platform": "bilibili_douyin",
    "visibility": "public"
})

if result.success:
    print("Export bundle created!")
    print(f"Export path: {result.data['export_path']}")
    print(f"Files written: {result.data['files_written']}")
    
    publish_log = result.data['publish_log']
    log_path = "projects/taiyang-30s-explainer/publish_log.json"
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(publish_log, f, indent=2, ensure_ascii=False)
    print(f"Publish log saved to {log_path}")
else:
    print(f"FAILED: {result.error}")
