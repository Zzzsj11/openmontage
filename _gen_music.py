"""Generate procedural space ambient background music using Python.
Creates a 30-second atmospheric space drone track with warm pads and subtle harmonics."""
import os, sys, json, struct
import math
import wave
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')
os.makedirs('projects/taiyang-30s-explainer/assets/music', exist_ok=True)

# Parameters
sample_rate = 44100
duration_seconds = 32  # slightly longer than 30s
total_samples = sample_rate * duration_seconds

# Time array
t = np.linspace(0, duration_seconds, total_samples, endpoint=False)

# 1. Deep warm pad (bass drone - C2 ~65.4Hz)
pad1 = 0.15 * np.sin(2 * np.pi * 65.4 * t)

# 2. Higher warm pad (C3 ~130.8Hz)
pad2 = 0.08 * np.sin(2 * np.pi * 130.8 * t)

# 3. Fifth interval (G3 ~196Hz)
pad3 = 0.06 * np.sin(2 * np.pi * 196.0 * t)

# 4. Subtle shimmer (high harmonics)
shimmer = 0.02 * np.sin(2 * np.pi * 523.25 * t)  # C5
shimmer += 0.015 * np.sin(2 * np.pi * 659.25 * t)  # E5

# 5. Slow LFO modulation for movement
lfo_slow = 0.5 + 0.5 * np.sin(2 * np.pi * 0.1 * t)  # 0.1Hz cycle
lfo_fast = 0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * t)  # 0.5Hz cycle

# Apply modulation
volume_envelope = np.ones(total_samples)
# Fade in (1.5s)
fade_len = int(sample_rate * 1.5)
volume_envelope[:fade_len] = np.linspace(0, 1, fade_len)
# Fade out (last 2s)
volume_envelope[-int(sample_rate*2):] = np.linspace(1, 0, int(sample_rate*2))

# Mix all layers with volume automation
mix = (pad1 * lfo_slow * 0.7 + 
       pad2 * lfo_slow * 0.5 + 
       pad3 * lfo_fast * 0.4 + 
       shimmer * lfo_fast * 0.3)

# Apply envelope
mix = mix * volume_envelope

# Normalize to prevent clipping
max_val = np.max(np.abs(mix))
if max_val > 0:
    mix = mix / max_val * 0.5

# Add subtle reverb-like effect
mix_delayed = np.roll(mix, int(sample_rate * 0.3)) * 0.2
mix = mix + mix_delayed

# Normalize again
max_val = np.max(np.abs(mix))
if max_val > 0:
    mix = mix / max_val * 0.4

# Convert to 16-bit PCM
mix_int16 = (mix * 32767).astype(np.int16)

# Write WAV file
wav_path = "projects/taiyang-30s-explainer/assets/music/space_ambient.wav"
with wave.open(wav_path, 'w') as wf:
    wf.setnchannels(1)  # mono
    wf.setsampwidth(2)  # 16-bit
    wf.setframerate(sample_rate)
    wf.writeframes(mix_int16.tobytes())

print(f"OK -> {wav_path}")
size = os.path.getsize(wav_path)
print(f"File size: {size} bytes ({size/1024:.1f} KB)")

# Convert to MP3 using ffmpeg if available
mp3_path = "projects/taiyang-30s-explainer/assets/music/space_ambient.mp3"
try:
    import subprocess
    ffmpeg_path = "C:\\Python314\\Lib\\site-packages\\imageio_ffmpeg\\binaries\\ffmpeg-win64-v6.0.exe"
    if os.path.exists(ffmpeg_path):
        subprocess.run([
            ffmpeg_path, "-y", "-i", wav_path, 
            "-codec:a", "libmp3lame", "-b:a", "128k",
            mp3_path
        ], capture_output=True, timeout=30)
        mp3_size = os.path.getsize(mp3_path)
        print(f"MP3 OK -> {mp3_path} ({mp3_size/1024:.1f} KB)")
    else:
        print(f"ffmpeg not found at {ffmpeg_path}, keeping WAV")
except Exception as e:
    print(f"MP3 conversion skipped: {e}")
    print(f"Keeping WAV: {wav_path}")
