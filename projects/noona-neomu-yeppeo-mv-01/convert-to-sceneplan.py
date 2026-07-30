#!/usr/bin/env python3
"""Convert storyboard JSON to scene_plan schema-compliant artifact."""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open('projects/noona-neomu-yeppeo-mv-01/storyboard.json', 'r', encoding='utf-8') as f:
    sb = json.load(f)

# Map shot size to schema enum
def map_shot_size(s):
    s = s.lower().replace(" ", "_")
    if "大远景" in s or "远景" in s: return "wide" if "大" in s else "medium_wide"
    if "全景" in s: return "medium_wide"
    if "中景" in s: return "medium"
    if "近景" in s: return "medium_close"
    if "特写" in s: return "close_up"
    if "大特写" in s: return "extreme_close_up"
    if "俯拍" in s: return "wide"
    return "medium"

def map_cam_move(m):
    m = m.lower()
    if "横摇" in m or "横移" in m: return "pan_left"
    if "推近" in m or "推进" in m: return "dolly_in"
    if "拉远" in m or "拉开" in m: return "dolly_out"
    if "环绕" in m: return "orbital"
    if "跟拍" in m: return "tracking_right"
    if "平移" in m: return "pan_right"
    if "对切" in m: return "steadicam"
    if "快切" in m or "手持" in m: return "handheld"
    if "仰视" in m: return "tilt_up"
    if "俯视" in m: return "tilt_down"
    if "推轨" in m: return "dolly_in"
    if "固定" in m or "定镜" in m or "定格" in m: return "static"
    if "鸟瞰" in m: return "crane_up"
    if "旋转" in m: return "orbital"
    return "static"

def map_lighting(l):
    l = l.lower()
    if "晨光" in l: return "golden_hour"
    if "夕阳" in l or "暮色" in l or "余晖" in l: return "golden_hour"
    if "逆光" in l: return "silhouette"
    if "侧光" in l: return "natural"
    if "霓虹" in l: return "neon"
    if "手机" in l: return "low_key"
    if "路灯" in l: return "tungsten_warm"
    if "冷色" in l or "漫射" in l: return "overcast_soft"
    if "暖" in l: return "tungsten_warm"
    if "晨" in l: return "golden_hour"
    if "阳光" in l: return "natural"
    if "暗" in l or "昏暗" in l: return "low_key"
    if "柔" in l or "柔和" in l: return "natural"
    if "散" in l: return "volumetric"
    return "natural"

def map_color_temp(t):
    t = t.lower()
    if "冷" in t or "蓝" in t or "灰" in t: return "cool"
    if "暖" in t or "金" in t or "橙" in t or "粉" in t or "黄" in t: return "warm"
    if "交替" in t or "混合" in t: return "mixed"
    return "neutral"

def map_dof(size):
    if "大特写" in size or "特写" in size: return "shallow"
    if "近景" in size: return "shallow"
    if "中景" in size: return "medium"
    return "deep"

def map_narrative_role(shot_num, section):
    if section == "INTRO": return "establish_context"
    if section in ("VERSE_1", "VERSE_2"): return "introduce_subject"
    if "PRE_CHORUS" in section: return "build_tension"
    if "CHORUS" in section: return "deliver_payload" if shot_num < 20 else "resolution"
    if "POST_CHORUS" in section: return "emotional_beat"
    if section == "BRIDGE": return "comparison"
    if section == "OUTRO": return "resolution"
    return "transition"

def map_scene_type(shot):
    t = shot.get("shotType", "")
    if "双人" in t: return "character_scene"
    if "蒙太奇" in t or "空镜蒙太奇" in t: return "transition"
    if "空镜" in t: return "broll"
    if "人物" in t and shot.get("character", ""):
        if "男主" in shot.get("character", "") or "女主" in shot.get("character", ""):
            return "character_scene"
    return "generated"

# Convert shots to scenes
scenes = []
for s in sb["shots"]:
    ss = map_shot_size(s.get("shotSize", "中景"))
    cm = map_cam_move(s.get("cameraMovement", "固定"))
    lt = map_lighting(s.get("lighting", "自然光"))
    ct = map_color_temp(s.get("colorTone", "暖色"))
    dof = map_dof(s.get("shotSize", ""))
    nr = map_narrative_role(s["shotNumber"], s.get("songSection", ""))
    st = map_scene_type(s)
    
    # Determine hero scene - the key emotional peak
    hero = s["shotNumber"] in [7, 14, 19, 23]  # Her smile, cherry blossom, last look, closing
    
    scene = {
        "id": f"shot_{s['shotNumber']:02d}",
        "type": st,
        "description": s.get("sceneDescription", ""),
        "start_seconds": s["startTimeSec"],
        "end_seconds": s["endTimeSec"],
        "framing": s.get("shotSize", ""),
        "movement": s.get("cameraMovement", ""),
        "overlay_notes": f"Lyrics: {s.get('lyrics', '')}",
        "shot_language": {
            "shot_size": ss,
            "camera_movement": cm,
            "lens_mm": 50 if ss in ["medium", "medium_close"] else 85 if ss in ["close_up", "extreme_close_up"] else 35,
            "lighting_key": lt,
            "depth_of_field": dof,
            "color_temperature": ct
        },
        "shot_intent": s.get("emotionalAtmosphere", ""),
        "narrative_role": nr,
        "information_role": s.get("emotionalAtmosphere", ""),
        "hero_moment": hero,
        "texture_keywords": ["cinematic", "film_grain", "korean_drama_aesthetic"],
        "required_assets": [{
            "type": "ai_generated_video",
            "description": f"Shot {s['shotNumber']:02d}: {s.get('shotName', '')}",
            "source": "generate",
            "prompt": s.get("seedancePrompt", "")
        }]
    }
    
    # Add character actions if applicable
    char_action = s.get("characterAction", "")
    char_name = s.get("character", "")
    if char_action and char_name:
        scene["character_actions"] = [{
            "character_id": "male_lead" if "男主" in char_name else "female_lead",
            "emotion": s.get("emotionalAtmosphere", "").split("、")[0] if "、" in s.get("emotionalAtmosphere", "") else s.get("emotionalAtmosphere", ""),
            "action_sequence": [a.strip() for a in char_action.replace("。", "\n").split("\n") if a.strip()],
            "notes": f"{char_name} in shot {s['shotNumber']:02d}"
        }]
    
    scenes.append(scene)

# Build the full scene_plan artifact
scene_plan = {
    "version": "1.0",
    "style_playbook": "韩式青春MV_叙事性单恋",
    "scenes": scenes,
    "metadata": {
        "project_title": "누난 너무 예뻐 (Noona Neomu Yeppeo) MV",
        "total_shots": len(scenes),
        "total_duration_seconds": sb["duration_sec"],
        "provider": "Seedance 2.0",
        "resolution": "1920x1080",
        "frame_rate": 24,
        "narrative_arc": "相遇→甜蜜→裂痕→痛苦→领悟→放下",
        "color_journey": "暖金(回忆)→蓝灰(当下)→淡金(释怀)"
    }
}

with open('projects/noona-neomu-yeppeo-mv-01/scene_plan.json', 'w', encoding='utf-8') as f:
    json.dump(scene_plan, f, ensure_ascii=False, indent=2)

print(f"[OK] Scene plan generated!")
print(f"   Scenes: {len(scenes)}")
print(f"   Duration: {sb['duration_sec']}s")
print(f"   File: projects/noona-neomu-yeppeo-mv-01/scene_plan.json")
