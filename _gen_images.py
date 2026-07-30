"""Generate all 9 images for the 30-second sun explainer video via Yinghe API."""
import os, sys, time, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'E:\zsj\code\PythonProject\OpenMontage-main')

os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')
os.makedirs('projects/taiyang-30s-explainer/assets/images', exist_ok=True)

from tools.graphics.yinghe_image import YingheImage

tool = YingheImage()

prompts = [
    {
        "id": "scene1_sun",
        "prompt": "深邃太空中燃烧的太阳，橙红色等离子体球体，表面炽热火焰纹理，日珥喷发，背景繁星点点，电影级太空摄影风格，高对比度，震撼美感",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene1_sun.png"
    },
    {
        "id": "scene2_earth_nuke",
        "prompt": "太空视角的地球，表面散布红色闪烁的核弹标记点，部分区域爆炸形成橙红色火球，大气层被照亮，灾难美学，电影级画质，高对比度",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene2_earth_nuke.png"
    },
    {
        "id": "scene2_sun_surface",
        "prompt": "太阳表面局部特写，橙红色等离子体流翻涌，明亮的耀斑爆发，能量脉动，灼热的光晕，NASA太阳影像风格，高动态范围，细节丰富",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene2_sun_surface.png"
    },
    {
        "id": "scene3_solar_system",
        "prompt": "太阳系视角，遥远发光的太阳，橙色同心能量波向太空四面八方扩散，大部分能量消散在黑暗虚空中，只有一束细微的金色光芒射向远处的一颗小小蓝色地球，深邃宇宙感，电影级太空摄影",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene3_solar_system.png"
    },
    {
        "id": "scene4_clouds",
        "prompt": "高空俯瞰地球，白色云层在蓝色海洋上空流动翻涌，阳光穿透云隙形成金色光束，大气磅礴的航拍视角，电影级自然摄影，高饱和度",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_clouds.png"
    },
    {
        "id": "scene4_ocean",
        "prompt": "海洋波浪翻滚，阳光照射海面波光粼粼，深蓝色海水与金色阳光交织，壮阔的自然景观，电影级摄影，高动态范围",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_ocean.png"
    },
    {
        "id": "scene4_forest",
        "prompt": "绿色森林航拍视角，茂密树冠层叠起伏，金色阳光从上方穿透树叶洒落，生机盎然的自然美景，高饱和度，电影级画质",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_forest.png"
    },
    {
        "id": "scene4_sunlight",
        "prompt": "阳光穿透树梢的幽静森林，金色丁达尔效应光束从上方斜射而下，温暖静谧，充满生命力的自然光影，童话般的氛围，电影级摄影",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene4_sunlight.png"
    },
    {
        "id": "scene5_sunrise",
        "prompt": "高空俯瞰地球日出，弧形地平线沐浴在晨曦中，太阳刚刚升起，金色和橙红色光芒铺满云层和大气层，温暖壮丽，太空视角，电影级光影，宁静而震撼",
        "size": "1280x720",
        "output_path": "projects/taiyang-30s-explainer/assets/images/scene5_sunrise.png"
    }
]

results = []
for i, p in enumerate(prompts):
    print(f"\n[{i+1}/{len(prompts)}] Generating: {p['id']}")
    print(f"  Prompt: {p['prompt'][:50]}...")
    try:
        result = tool.execute({
            "prompt": p["prompt"],
            "size": p.get("size", "1280x720"),
            "n": 1,
            "output_path": p["output_path"]
        })
        if result.success:
            print(f"  OK -> {result.artifacts[0]}")
            results.append({"id": p["id"], "success": True, "file": result.artifacts[0]})
        else:
            print(f"  FAILED: {result.error}")
            results.append({"id": p["id"], "success": False, "error": result.error})
    except Exception as e:
        print(f"  ERROR: {e}")
        results.append({"id": p["id"], "success": False, "error": str(e)})

print("\n\n=== SUMMARY ===")
successes = [r for r in results if r.get("success")]
failures = [r for r in results if not r.get("success")]
print(f"Total: {len(prompts)}, OK: {len(successes)}, Failed: {len(failures)}")
for r in successes:
    print(f"  OK {r['id']}: {r['file']}")
for r in failures:
    print(f"  FAIL {r['id']}: {r.get('error','unknown')}")

with open("projects/taiyang-30s-explainer/assets/images/generation_report.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print("\nReport saved to assets/images/generation_report.json")

# Also save the image path mapping for Remotion
image_map = {}
for r in results:
    if r.get("success"):
        image_map[r["id"]] = r["file"]
with open("projects/taiyang-30s-explainer/assets/images/image_map.json", "w", encoding="utf-8") as f:
    json.dump(image_map, f, indent=2, ensure_ascii=False)
print("Image map saved")
