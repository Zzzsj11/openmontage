#!/usr/bin/env python3
"""Parse ASS lyrics and generate MV storyboard for Seedance 2.0"""
import json, re, math

TIME_RE = re.compile(r'(\d+):(\d+)\.(\d+)')
KARAOKE_RE = re.compile(r'\{[^}]*\}')

def parse_ass_time(t):
    """Convert ASS time to seconds"""
    m = TIME_RE.match(t)
    if m:
        return int(m.group(1))*60 + int(m.group(2)) + int(m.group(3))/100
    return 0.0

def clean_text(t):
    """Remove ASS karaoke tags"""
    return KARAOKE_RE.sub('', t).strip()

# Read ASS file
with open('projects/noona-neomu-yeppeo-mv-01/idea/song-lyrics.ass', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Parse events
events = []
in_events = False
for line in lines:
    line = line.strip()
    if line.startswith('[Events]'):
        in_events = True
        continue
    if in_events and line.startswith('Dialogue:'):
        parts = line.split(',', 9)
        if len(parts) >= 10:
            start = parse_ass_time(parts[1].strip())
            end = parse_ass_time(parts[2].strip())
            text = clean_text(parts[9])
            if text:
                events.append((start, end, text))

# Merge consecutive close events
merged = []
for i, (s, e, t) in enumerate(events):
    if merged and s - merged[-1][1] < 0.3 and e - merged[-1][1] < 2.0:
        # Extend previous
        merged[-1] = (merged[-1][0], max(merged[-1][1], e), merged[-1][2] + ' ' + t)
    else:
        merged.append((s, e, t))

print(f"=== SONG ANALYSIS ===")
print(f"Total lyrics lines: {len(events)}")
print(f"Merged segments: {len(merged)}")
print(f"Duration: {merged[-1][1]:.2f}s")

# Group into structure
# Song structure based on repeated patterns:
# 첫사랑 - typical pop structure
structure = []
current_pos = 0

# Based on ASS timestamps:
# 0:00-0:15 = Intro (instrumental approx)
# 0:14.97-0:32.41 = Verse 1 (누난 너무 예뻐서... everything)
# 0:32.34-0:44.43 = Pre-Chorus (아마 그녀는... gonna hate it girl)
# 0:44.62-0:54.14 = Chorus 1 (끝이 다가 오는걸... 누난 너무 예뻐)
# 0:53.96-1:11.08 = Post-Chorus (그 그녀를 보는 나는... replay)
# 1:12.41-1:30.55 = Verse 2 (누난 나의 MVP... 알아)
# 1:30.03-1:42.07 = Pre-Chorus 2 (아마 그녀는... gonna hate it girl)
# 1:42.34-1:51.64 = Chorus 2 (끝이 다가 오는걸... 누난 너무 예뻐)
# 1:51.55-2:08.53 = Post-Chorus (그 그녀를 보는 나는... break up)
# 2:09.27-2:28.00 = Bridge (아 아 아름다운 그녀는... 없는지)
# 2:27.84-2:37.52 = Chorus 3 (누난 너무 예뻐... replay)
# 2:36.46-2:47.03 = Post-Chorus 3 (추억이 내 맘을 할퀴어... replay)
# 2:47.12-3:06.15 = Chorus 4/Outro (누난 너무 예뻐... replay)
# 3:06.25-3:25.97 = Final Outro (누난 너무 예뻐... 진실된 사랑의 마음을)

sections = [
    ("INTRO", 0, 14.97, "前奏 — 安静钢琴引入"),
    ("VERSE_1", 14.97, 32.41, "Verse 1 — 她太漂亮了，男人都圍著她轉"),
    ("PRE_CHORUS_1", 32.41, 44.43, "Pre-Chorus 1 — 我對她來說只是負擔"),
    ("CHORUS_1", 44.43, 53.96, "Chorus 1 — 結局正在逼近"),
    ("POST_CHORUS_1", 53.96, 71.08, "Post-Chorus 1 — Replay 回憶重播"),
    ("VERSE_2", 71.08+1.0, 90.55, "Verse 2 — 她是我的MVP，讓我變Cool"),
    ("PRE_CHORUS_2", 90.55, 102.07, "Pre-Chorus 2 — 我對她來說無聊嗎"),
    ("CHORUS_2", 102.07, 111.64, "Chorus 2 — 離別面前"),
    ("POST_CHORUS_2", 111.64, 128.53, "Post-Chorus 2 — Make up, break up"),
    ("BRIDGE", 128.53, 148.00, "Bridge — 她不曾體驗過真愛"),
    ("CHORUS_3", 148.00, 157.52, "Chorus 3 — 最後一次呼喊"),
    ("POST_CHORUS_3", 157.52, 167.03, "Post-Chorus 3 — 回憶仍撕扯著"),
    ("CHORUS_4", 167.03, 186.15, "Chorus 4 — 最終重複"),
    ("OUTRO", 186.15, 205.97, "Outro — I keep thinking 'bout you, dreaming 'bout you"),
]

print("\n=== SONG STRUCTURE ===")
for name, s, e, desc in sections:
    print(f"  {name:20s} {s:6.2f}-{e:6.2f}  {desc}")

# Generate storyboard
# Each section gets 1-3 shots
storyboard = []
shot_num = 0

def add_shot(name, start, end, scene_desc, camera, mood, prompt):
    global shot_num
    shot_num += 1
    duration = end - start
    storyboard.append({
        "shot": shot_num,
        "section": name,
        "start_time": round(start, 2),
        "end_time": round(end, 2),
        "duration": round(duration, 2),
        "scene": scene_desc,
        "camera": camera,
        "mood": mood,
        "seedance_prompt": prompt
    })

# ---- INTRO ----
add_shot("INTRO", 0, 7.5,
    "清晨，陽光穿過窗帘灑在空無一人的房間。桌上放著一杯涼了的咖啡，和一本翻開的筆記本，上面寫著 'Noona'。",
    "緩慢橫移 PAN Left to Right",
    "寂寥、回憶",
    "Cinematic shot of a quiet empty room at dawn, sunlight streaming through white curtains casting soft shadows, a cold coffee cup and open notebook on wooden desk with Korean handwriting, melancholic peaceful atmosphere, warm golden tones, shallow depth of field, 4K realistic, film grain")

add_shot("INTRO", 7.5, 14.97,
    "少年（男主）獨自坐在窗邊，目光凝視遠方，嘴角帶著淡淡的苦笑。回憶湧上心頭。",
    "中景推近 SLOW ZOOM IN",
    "思念、懷念",
    "Close-up of a young Korean teenage boy sitting by a window at sunrise, gazing into distance with bittersweet smile, soft morning light illuminating his face, introspective lonely mood, cinematic portrait shallow depth of field, photorealistic 4K, warm amber tones")

# ---- VERSE 1 ----
# 누난 너무 예뻐서 / 남자들이 가만 안 둬 / 흔들리는 그녀의 맘 / 사실 알고 있어
add_shot("VERSE_1", 14.97, 24.32,
    "閃回：女主（누나）走在校園林蔭道上，長發飄飄，陽光照在她臉上，所有男生都忍不住回頭看她。少年在人群中遠遠看著她。",
    "慢動作 SLOW MOTION, 跟拍 DOLLY",
    "心動、仰慕",
    "Breathtaking Korean woman in her mid-20s walking through a tree-lined campus path, long dark hair flowing in gentle breeze, sun rays filtering through autumn leaves, all boys turning heads, a teenage boy watching from distance with longing eyes, romantic cinematic slow motion, warm sunset lighting, 4K photorealistic film look")

# 흔들리는 그녀의 맘 / 사실 알고 있어
add_shot("VERSE_1", 24.32, 32.41,
    "少年坐在天台角落，低聲自語。他知道她的心其實在搖擺不定——對他來說她是一切，但對她來說，他只是短暫的感覺。",
    "特寫 CLOSE-UP, 鏡頭輕微晃動",
    "自知、無奈",
    "Teenage boy sitting alone on school rooftop, whispering to himself, sad knowing expression, wind ruffling his dark hair, cityscape in background at golden hour, intimate vulnerable mood, shallow depth cinematic portrait, 4K realistic Korean drama style, melancholic blue-gold contrast")

# ---- PRE-CHORUS 1 ----
# 아마 그녀는 어린 / 내가 부담스러운가봐 / 날 바라보는 눈빛이 말해주잖아
add_shot("PRE_CHORUS_1", 32.41, 41.72,
    "女主和少年在咖啡館相對而坐。她的眼神躲閃，笑得勉強——他在她的眼中看到了距離感。他明白了，自己對她來說太年輕、太負擔。",
    "過肩鏡頭 OTS, 緩慢推移",
    "心酸、不安",
    "Korean couple sitting at a cozy cafe, the woman looking away with uncomfortable smile, the young boy staring at her with worried eyes, awkward atmosphere, her eyes telling him she sees him as too young and burdensome, cinematic realistic shot, warm cafe lighting with emotional tension, shallow depth of field, 4K filmic quality")

# And I think I'm gonna hate it girl
add_shot("PRE_CHORUS_1", 41.72, 44.43,
    "少年低頭，握緊手中的杯子。內心OS：'And I think I'm gonna hate it girl'——他已經預感到了結局。",
    "極致特寫 EXTREME CLOSE-UP",
    "預感、痛苦",
    "Extreme close-up of young boy's hands gripping a coffee cup tightly, knuckles white, reflection in the dark liquid surface, emotional tension building, dramatic shallow macro shot, moody lighting with deep shadows, Korean melodrama aesthetic, 4K cinematic")

# ---- CHORUS 1 ----
# 끝이 다가 오는걸 / 가슴이 말해준다
add_shot("CHORUS_1", 44.43, 51.79,
    "少年站在漢江邊，夕陽染紅了天空，面對廣闊的江水。他閉上眼睛，胸口清晰地感受到：結局正一步步逼近。",
    "廣角廣闊 WIDE SHOT, 定鏡",
    "宿命、沉重",
    "Wide cinematic shot of teenage boy standing by Han River at sunset, dramatic orange and purple sky reflecting on water, silhouette against horizon, hands in pockets, wind blowing through hair, emotional epic scale, 35mm film aesthetic, 4K cinematic realism, melancholic beauty")

# 누난 너무 예뻐
add_shot("CHORUS_1", 51.79, 54.14,
    "閃回：女主的笑臉特寫，她回頭一笑，陽光明媚。這一刻的她，真的太美了。",
    "特寫 CLOSE-UP, 慢動作",
    "深情、迷戀",
    "Beautiful Korean woman's face close-up, turning back with radiant smile, sunlight catching her eyes and hair, flowers blooming in spring background, slow motion hair flip, goddess-like beauty, ethereal romantic lighting, shallow depth cinematic portrait, 4K dreamlike quality")

# ---- POST-CHORUS 1 ----
# 그 그녀를 보는 나는 미쳐 / 하지만 이젠 지쳐
add_shot("POST_CHORUS_1", 54.14, 59.0,
    "少年看著她的照片，眼神從迷戀變為疲憊。他愛她到瘋狂，但也累了。",
    "推近 ZOOM IN, 運鏡",
    "矛盾、掙扎",
    "Medium shot of boy looking at a photo of the woman on his phone, his expression shifting from love to exhaustion, conflicted emotions playing across his face, messy room background, intimate personal moment, naturalistic lighting, 4K cinematic realism Korean drama style")

# Replay replay replay / 추억이 내 맘을 할퀴어
add_shot("POST_CHORUS_1", 59.0, 71.08,
    "抽象的記憶片段快速閃回：他們的歡笑、牽手、爭吵⋯⋯回憶像刀片一樣割著他的心。他閉上眼試圖忘記，但Replay不停。",
    "快速蒙太奇 MONTAGE, 碎片化",
    "痛苦、回憶",
    "Surreal montage of memory fragments, happy moments with the woman dissolving into painful parting scenes, close-up of boy closing his eyes tightly, tears forming, visual metaphor of memories clawing at heart, dreamlike transitions, desaturated tones shifting to warm, 4K cinematic artistic")

# ---- VERSE 2 ----
# 누난 나의 MVP / 부러움에 뿌듯했지
add_shot("VERSE_2", 72.08, 78.0,
    "回憶：少年和女主在遊樂場，她拉著他的手笑。他覺得自己是全世界最幸運的人——她是他的MVP。",
    "中景推軌 DOLLY IN",
    "幸福、驕傲",
    "Flashback of young couple at a night amusement park, woman holding boy's hand and laughing, Ferris wheel lights twinkling behind them, joyful atmosphere, he looks proud and happy, cinematic warm lighting, bokeh lights in background, 4K romantic Korean drama aesthetic")

# 늘 시선집중 / 그녀와 함께 있는 난 so cool
add_shot("VERSE_2", 78.0, 85.0,
    "校園走廊，女主走過時所有人都注視著她。少年走在她旁邊，感到無比自豪。",
    "側面跟拍 SIDE DOLLY",
    "自豪、暗喜",
    "Tracking shot of the woman walking through school hallway, all eyes on her, the boy walking beside her feeling cool, sun streaming through windows, cinematic glamorous feel, teenage romance aesthetic, 4K realistic filmic quality, warm golden light")

# 제발 이 손을 놓지 말자던 / 나의 다짐은 / 어느 순간부터 거짓인걸 알아
add_shot("VERSE_2", 85.0, 90.55,
    "少年獨自在雨中行走，回憶起他曾對自己發誓絕不放手，但現在他知道——那只是自欺欺人。",
    "俯拍 HIGH ANGLE, 緩慢旋轉",
    "幻滅、自嘲",
    "High angle shot of boy walking alone in light rain, empty street at dusk, street lamps reflecting on wet pavement, his reflection in puddles, sense of broken promises and self-deception, melancholic cinematic mood, cool blue tones with warm light accents, 4K film noir aesthetic")

# ---- PRE-CHORUS 2 ----
# 아마 그녀는 착한 내가 / 별 재미없었나봐
add_shot("PRE_CHORUS_2", 90.55, 98.0,
    "女主和朋友在酒吧角落談笑，少年獨自坐在另一桌看著她。他第一次意識到——對她來說，他可能太無趣了。",
    "雙分鏡 SPLIT, 交替對比",
    "失落、自省",
    "Split scene: woman laughing with friends at a bar looking radiant and carefree vs boy sitting alone watching her with realization, emotional distance captured visually, cinematic contrast lighting, warm vs cool tones, 4K realistic film look, Korean melodrama composition")

# 날 대하는 몸짓이 말하고 있잖아 / And I think I'm gonna hate it girl
add_shot("PRE_CHORUS_2", 98.0, 102.07,
    "女主輕拍少年的肩，像對待一個弟弟。她的肢體語言已經給出了答案。少年痛苦地閉上眼。",
    "中景 TWO-SHOT, 推近",
    "心碎、明白",
    "The woman patting the boy's shoulder like a younger brother, his pained expression as he realizes the truth, her body language showing distance, intimate emotional shot, natural cafe lighting, 4K cinematic close-ups, Korean drama emotional acting")

# ---- CHORUS 2 ----
# 끝이 다가 오는걸 / 가슴이 소리친다 / 이별 앞에서
add_shot("CHORUS_2", 102.07, 111.64,
    "少年站在十字路口，人潮湧動，但他靜止不動。他的心在尖叫：離別就在眼前。",
    "車水馬龍對比 STATIC+FLOW",
    "絕望、定格",
    "Cinematic shot of boy standing still at a busy crosswalk, people rushing past him in motion blur, him frozen in place, emotional weight of impending breakup, dramatic contrast of static subject vs moving world, desaturated emotional tones, 4K film look")

# 누난 너무 예뻐 / 그 그녀를 보는 나는 미쳐
add_shot("CHORUS_2", 111.64, 114.18,
    "閃回：她和他在櫻花樹下的最後一次約會，她靠在樹上微笑，美得像畫。",
    "慢鏡頭 SLOW MOTION",
    "迷戀、美麗",
    "Slow motion shot of the woman leaning against a cherry blossom tree in full bloom, petals falling around her like snow, pure beauty and innocence, romantic dreamlike quality, soft pink and white color palette, cinematic 4K, ethereal lighting, breathtaking Korean drama scene")

# 하지만 이젠 지쳐 / Make up shake up break up
add_shot("POST_CHORUS_2", 114.18, 122.0,
    "快速剪輯：和好→搖擺→分手，循環往復。少年在房間裡煩躁地走動，無法逃脫這個循環。",
    "快速剪輯 FAST CUTS, 搖晃鏡頭",
    "疲憊、崩潰",
    "Fast-paced montage of fighting and making up, emotional exhaustion, boy pacing in his room frustrated, visual representation of toxic relationship cycle, handheld camera, dramatic lighting shifts, 4K raw emotional realism")
    
# 추억이 내 맘을 할퀴어 / 아파서 이젠 맘을 고쳐
add_shot("POST_CHORUS_2", 122.0, 128.53,
    "少年蜷縮在床上，記憶影像像幽靈一樣浮現。他喃喃自語：好痛⋯⋯該修復這顆心了。",
    "鳥瞰 TOP-DOWN, 旋轉",
    "疼痛、治癒決心",
    "Top-down shot of boy curled in fetal position on his bed, ghostly memory projections floating around, emotional pain visual metaphor, trying to heal, intimate vulnerable atmosphere, dramatic chiaroscuro lighting, 4K cinematic artistic composition")

# ---- BRIDGE ----
# 아 아 아름다운 그녀는 / 아직까지 누구와 / 진실 된 사랑의 맛을 본적이 없는게 분명해
add_shot("BRIDGE", 128.53, 142.0,
    "女主獨自站在窗邊，看著窗外雨景，表情空洞。旁白暗示：她其實從未體驗過真正的愛。",
    "側光剪影 SIDE LIGHT SILHOUETTE",
    "同情、洞察",
    "Cinematic shot of the woman standing by rain-streaked window, lonely silhouette, city lights outside blurred, her empty expression revealing she's never known true love, contemplative melancholic mood, deep blue and silver tones, 4K filmic aesthetic, emotional depth")

# 아 아 아쉽게도 그녀는 / 아직 어린 나에겐 / 진실 된 사랑의 마음을 받을 수 없는지
add_shot("BRIDGE", 142.0, 148.0,
    "少年和女主隔著一條街道相望，他們之間是車流和距離。他意識到：不是她不愛，而是她還沒有能力接受真正的愛。",
    "對稱構圖 SYMMETRICAL, 遠景",
    "理解、釋然",
    "Wide symmetrical shot of boy and woman standing on opposite sides of a busy street, cars passing between them creating a visual barrier, realization and acceptance on his face, bittersweet understanding, cinematic urban landscape, golden hour backlight, 4K film quality")

# ---- CHORUS 3 ----
# 누난 너무 예뻐
add_shot("CHORUS_3", 148.0, 152.0,
    "最後一次凝視她的容顏——在回憶中，她的美麗依然耀眼。",
    "特寫 CLOSE-UP",
    "最後的愛意",
    "Ultimate close-up of the woman's face, her beauty still breathtaking, soft focus dreamlike quality, warm nostalgic tone, final loving gaze, cinematic portrait, 4K ethereal, emotional farewell feeling")

# 그 그녀를 보는 나는 미쳐 / 하지만 이젠 지쳐 / Replay replay replay 
add_shot("CHORUS_3", 152.0, 167.03,
    "少年站在第一次見到她的地方——那條林蔭道，如今樹葉已經落盡。回憶再次湧來，但他已不再掙扎，只是靜靜地站著。",
    "橫移 PAN, 與開頭呼應",
    "疲倦、放下",
    "Closing pan shot of the boy standing at the same tree-lined path from Verse 1, now bare winter branches, seasonal change metaphor, memories replaying but he stands still, acceptance and exhaustion, circular narrative structure, desaturated winter tones, 4K cinematic closure")

# ---- CHORUS 4 / FINAL ----
# 누난 너무 예뻐 / I keep thinkin' 'bout you
add_shot("OUTRO", 167.03, 178.0,
    "少年坐在夜晚的公車上，車窗映出他的臉和窗外流動的城市燈光。他的嘴角浮現一絲微笑——仍然想著她。",
    "車窗倒影 REFLECTION, 移動",
    "淡淡的思念",
    "Boy sitting on a night bus, city lights streaming past, his reflection on the window superimposed with passing streetlights, a faint sad smile, still thinking about her, intimate and honest, cinematic night photography, warm interior vs cool exterior contrast, 4K film look")

# 누난 예뻐 / I keep dreaming 'bout you
add_shot("OUTRO", 178.0, 190.0,
    "夢境般的畫面：在櫻花樹下，女主回眸一笑。少年睜開眼，一切幻滅。他獨自走進夜色中。",
    "夢幻疊化 DISSOLVE",
    "夢與現實",
    "Dream sequence: woman turning with a smile under cherry blossoms, magical dreamlike quality, dissolves to boy waking alone in his room, reality setting in, fading sunlight through window, gorgeous color grading from warm dream to cool reality, 4K cinematic poetic")

# 진실된 사랑의 마음을
add_shot("OUTRO", 190.0, 205.97,
    "少年將筆記本合上，寫下最後一行字。他站起身，推開門，走進陽光裡——鏡頭停留在他留在桌上的筆記本，那句'Noona'是最後的告白。",
    "緩慢後退 ZOOM OUT, 結尾定鏡",
    "釋懷、成長",
    "Final shot: boy closing his notebook with 'Noona' written on it, standing up and walking out the door into sunlight, camera stays on the notebook on the table, last confession left behind, a new beginning, cinematic closing frame, warm hopeful sunrise lighting, 4K poetic finale, shallow depth of field")

# Build section markers
section_markers = {}
for name, s, e, desc in sections:
    section_markers[name] = {"start": s, "end": e, "description": desc}

# Output
result = {
    "project": "누난 너무 예뻐 (Noona Neomu Yeppeo) MV",
    "duration_sec": 205.97,
    "total_shots": len(storyboard),
    "provider": "Seedance 2.0",
    "resolution": "1920x1080",
    "frame_rate": 24,
    "sections": section_markers,
    "shots": storyboard
}

with open('projects/noona-neomu-yeppeo-mv-01/storyboard.json', 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

# Generate Markdown
md = f"""# MV Storyboard: 누난 너무 예뻐 (Noona Neomu Yeppeo)
## 总览
| 项目 | 值 |
|------|-----|
| 时长 | {result['duration_sec']:.2f}s ({result['duration_sec']/60:.2f}分) |
| 分镜数 | {result['total_shots']}个Shot |
| 生成模型 | {result['provider']} |
| 分辨率 | {result['resolution']} |
| 帧率 | {result['frame_rate']}fps |

## 歌曲结构
"""
for name, info in section_markers.items():
    md += f"- **{name}** ({info['start']:.1f}s-{info['end']:.1f}s): {info['description']}\n"

md += "\n## 分镜详情\n\n"
for s in storyboard:
    md += f"""### Shot {s['shot']:02d} | {s['section']} | {s['start_time']:.1f}s-{s['end_time']:.1f}s ({s['duration']:.1f}s)

| 元素 | 内容 |
|-----|------|
| **场景** | {s['scene']} |
| **运镜** | {s['camera']} |
| **情绪** | {s['mood']} |
| **Seedance Prompt** | `{s['seedance_prompt']}` |

---
"""

with open('projects/noona-neomu-yeppeo-mv-01/storyboard.md', 'w', encoding='utf-8') as f:
    f.write(md)

print(f"\n\n=== GENERATED ===")
print(f"Total shots: {result['total_shots']}")
print(f"Storyboard JSON: projects/noona-neomu-yeppeo-mv-01/storyboard.json")
print(f"Storyboard MD: projects/noona-neomu-yeppeo-mv-01/storyboard.md")
print("DONE!")
