import asyncio
async def test():
    import edge_tts
    voices = await edge_tts.list_voices()
    cn_voices = [v for v in voices if 'zh' in v.get('Locale','')]
    for v in cn_voices:
        name = v['ShortName']
        loc = v['Locale']
        gender = v.get('Gender','?')
        print(f'{name}: {loc} - {gender}')
asyncio.run(test())
