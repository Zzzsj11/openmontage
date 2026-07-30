#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse ASS to SRT, then use drawtext to add subtitles to MV."""
import os, subprocess, re, shutil

ASS_PATH = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\idea\song-lyrics.ass'
SRT_PATH = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\lyrics.srt'
MV_IN = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final.mp4'
MV_OUT = r'E:\zsj\code\PythonProject\OpenMontage-main\projects\noona-neomu-yeppeo-mv-01\noona_yeppeo_mv_final_subs.mp4'
FFMPEG = r'C:\bin\ffmpeg.exe'

# Step 1: Parse ASS and generate SRT
print("=== Step 1: Parse ASS to SRT ===")
TIME_RE = re.compile(r'(\d+):(\d+)\.(\d+)')
KARAOKE_RE = re.compile(r'\{[^}]*\}')

def parse_ass_time(t):
    m = TIME_RE.match(t)
    if m:
        return int(m.group(1))*3600 + int(m.group(2))*60 + int(m.group(3))/100
    return 0.0

def fmt_srt_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace('.', ',')

def clean_text(t):
    return KARAOKE_RE.sub('', t).strip()

with open(ASS_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

# Parse Dialogue lines
lines = []
for line in content.split('\n'):
    if line.startswith('Dialogue:'):
        parts = line.split(',', 9)
        if len(parts) >= 10:
            start = parse_ass_time(parts[1].strip())
            end = parse_ass_time(parts[2].strip())
            text = clean_text(parts[9])
            if text and start >= 0:
                lines.append((start, end, text))

# Merge close-together lines
merged = []
for s, e, t in lines:
    if merged and s - merged[-1][1] < 0.5:
        # Merge: extend previous
        old_s, old_e, old_t = merged[-1]
        if e > old_e:
            merged[-1] = (old_s, e, old_t + ' ' + t)
        else:
            merged[-1] = (old_s, old_e, old_t + ' ' + t)
    else:
        merged.append((s, e, t))

print(f"  Parsed {len(lines)} lines, merged to {len(merged)} entries")

# Step 2: Generate SRT
with open(SRT_PATH, 'w', encoding='utf-8') as f:
    for i, (s, e, t) in enumerate(merged, 1):
        f.write(f"{i}\n")
        f.write(f"{fmt_srt_time(s)} --> {fmt_srt_time(e)}\n")
        f.write(f"{t}\n\n")

print(f"  ✅ SRT saved: {SRT_PATH}")

# Step 3: Use drawtext to add subtitles (one filter per line)
print("\n=== Step 2: Build drawtext filterchain ===")
# For each subtitle line, create a drawtext filter
drawtext_filters = []
for s, e, t in merged:
    # Escape special characters for ffmpeg
    escaped = t.replace("'", "'\\\\''").replace(":", "\\:").replace(",", "\\,")
    # Use single quotes in ffmpeg filter
    filter_str = (
        f"drawtext=text='{escaped}'"
        f":fontfile='C\\\\:\\\\Windows\\\\Fonts\\\\malgun.ttf'"  # Malgun Gothic (Korean font)
        f":fontsize=28"
        f":fontcolor=white@0.95"
        f":borderw=2:bordercolor=black@0.6"
        f":x=(w-text_w)/2:y=h-80"
        f":enable='between(t,{s},{e})'"
    )
    drawtext_filters.append(filter_str)

print(f"  Generated {len(drawtext_filters)} drawtext filters")

# Step 4: Run ffmpeg (split into batches of ~20 filters to avoid cmd line limits)
print("\n=== Step 3: Run ffmpeg with subtitles ===")

batch_size = 15
batches = [drawtext_filters[i:i+batch_size] for i in range(0, len(drawtext_filters), batch_size)]

if len(batches) == 1:
    # Single pass
    filter_complex = ",".join(batches[0])
    cmd = [FFMPEG, '-i', MV_IN, '-vf', filter_complex, '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
           '-c:a', 'copy', '-y', MV_OUT]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
else:
    # Multi-pass: apply each batch sequentially
    current_input = MV_IN
    for batch_idx, batch in enumerate(batches):
        batch_output = MV_IN.replace('.mp4', f'_subs_batch{batch_idx+1}.mp4')
        filter_complex = ",".join(batch)
        print(f"  Pass {batch_idx+1}/{len(batches)}...")
        cmd = [FFMPEG, '-i', current_input, '-vf', filter_complex,
               '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
               '-c:a', 'copy', '-y', batch_output]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            print(f"  ❌ Pass {batch_idx+1} failed: {result.stderr[-200:]}")
            break
        current_input = batch_output
    
    if result.returncode == 0:
        # Rename final output
        if current_input != MV_OUT:
            shutil.move(current_input, MV_OUT)
        # Clean temp files
        for f in os.listdir(os.path.dirname(MV_IN)):
            if '_subs_batch' in f:
                try: os.remove(os.path.join(os.path.dirname(MV_IN), f))
                except: pass

if os.path.exists(MV_OUT) and os.path.getsize(MV_OUT) > 0:
    sz = os.path.getsize(MV_OUT) / (1024*1024)
    print(f"  ✅ Subtitles added! Output: {sz:.1f} MB")
else:
    print(f"  ❌ Failed: {result.stderr[-300:]}")
    # Try without subtitles as fallback
    shutil.copy2(MV_IN, MV_OUT)
    print(f"  ⚠️ Using MV without subtitles")

print(f"\n{'='*50}")
print(f"🎉 Final MV ready!")
if os.path.exists(MV_OUT) and os.path.getsize(MV_OUT) > 0:
    print(f"📂 {MV_OUT} ({os.path.getsize(MV_OUT)/(1024*1024):.1f} MB)")
