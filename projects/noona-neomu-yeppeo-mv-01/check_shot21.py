#!/usr/bin/env python3
import json
with open('projects/noona-neomu-yeppeo-mv-01/storyboard.json', encoding='utf-8') as f:
    sb = json.load(f)
s = sb['shots'][20]
print(f"Shot 21: {s['shotName']}")
print(f"Duration: {s['durationSec']}s")
print(f"Prompt: {s['seedancePrompt']}")
