import json, sys
sys.path.insert(0, '.')
from tools.tool_registry import registry
registry.discover()
pm = registry.provider_menu_summary()

print('=== COMPOSITION RUNTIMES ===')
for k, v in pm['composition_runtimes'].items():
    mark = 'YES' if v else 'NO'
    print(f'  {k}: {mark}')

print()
print('=== CAPABILITIES ===')
for cap in pm['capabilities']:
    avail = ', '.join(cap['available_providers']) if cap['available_providers'] else 'None'
    print(f'  {cap["capability"]}: {len(cap["available_providers"])}/{cap["total"]} -> {avail}')

print()
print('=== IMAGE GENERATION (key for explainer) ===')
for cap in pm['capabilities']:
    if cap['capability'] == 'image_generation':
        for p in cap['available_providers']:
            print(f'  - {p}')
