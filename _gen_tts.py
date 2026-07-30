"""Generate Chinese narration using edge-tts directly."""
import os, sys, asyncio
sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'E:\zsj\code\PythonProject\OpenMontage-main')
os.makedirs('projects/taiyang-30s-explainer/assets/audio', exist_ok=True)

full_text = "太阳每秒钟释放的能量，相当于九十亿颗百万吨级的氢弹同时爆炸。这个数字有多大？如果把人类有史以来制造的所有核武器同时引爆，它的能量还不到太阳一秒钟释放的千分之一。但这些能量绝大部分都散失在了太空中。地球，只接收到了其中的二十二亿分之一。仅仅是这二十二亿分之一，就足以驱动地球上的所有风、洋流、降雨，支撑起整个生物圈。所以下一次日出时，别忘了，你看到的不仅是阳光，更是整个宇宙最慷慨的馈赠。"

output_path = "projects/taiyang-30s-explainer/assets/audio/narration_full.mp3"

async def do_tts():
    import edge_tts
    communicate = edge_tts.Communicate(full_text, "zh-CN-XiaoxiaoNeural", rate="+0%", pitch="+0Hz")
    await communicate.save(output_path)
    print(f"OK -> {output_path}")
    
    # Check file size
    size = os.path.getsize(output_path)
    print(f"File size: {size} bytes")

asyncio.run(do_tts())
