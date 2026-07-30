"""Generate remaining 5 images for the 30-second sun explainer video."""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'E:\zsj\code\PythonProject\OpenMontage-main')

os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')
from tools.graphics.yinghe_image import YingheImage
tool = YingheImage()

prompts = [
    {
        "id": "scene4_clouds",
        "prompt": "高空俯瞰地球，白色云层在蓝色海洋上空流动翻涌，阳光穿透云隙形成金色光束，大气磅礴的航拍视角，电影级自然摄影，高饱和度",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_clouds.png"
    },
    {
        "id": "scene4_ocean",
        "prompt": "海洋波浪翻滚，阳光照射海面波光粼粼，深蓝色海水与金色阳光交织，壮阔的自然景观，电影级摄影，高动态范围",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_ocean.png"
    },
    {
        "id": "scene4_forest",
        "prompt": "绿色森林航拍视角，茂密树冠层叠起伏，金色阳光从上方穿透树叶洒落，生机盎然的自然美景，高饱和度，电影级画质",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_forest.png"
    },
    {
        "id": "scene4_sunlight",
        "prompt": "阳光穿透树梢的幽静森林，金色丁达尔效应光束从上方斜射而下，温暖静谧，充满生命力的自然光影，童话般的氛围，电影级摄影",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_sunlight.png"
    },
    {
        "id": "scene5_sunrise",
        "prompt": "高空俯瞰地球日出，弧形地平线沐浴在晨曦中，太阳刚刚升起，金色和橙红色光芒铺满云层和大气层，温暖壮丽，太空视角，电影级光影，宁静而震撼",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene5_sunrise.png"
    }
]

results = []
for i, p in enumerate(prompts):
    print(f"[{i+1}/{len(prompts)}] {p['id']}...")
    try:
        result = tool.execute({
            "prompt": p["prompt"],
            "size": "1280x720",
            "n": 1,
            "output_path": p["output_path"]
        })
        if result.success:
            print(f"  OK -> {result.artifacts[0]}")
            results.append({"id": p["id"], "success": True, "file": result.artifacts[0]})
        else:
            print(f"  FAIL: {result.error}")
            results.append({"id": p["id"], "success": False, "error": result.error})
    except Exception as e:
        print(f"  ERROR: {e}")
        results.append({"id": p["id"], "success": False, "error": str(e)})

with open("projects/taiyang-30s-explainer/assets/images/generation_report_2.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print("Done")
