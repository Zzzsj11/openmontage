import sys
sys.path.insert(0, '.')
from tools.tool_registry import registry
registry.discover()

tools = registry.list_tools()
for t in tools:
    cap = getattr(t, 'capability', '?')
    status = getattr(t, 'status', '?')
    print(f'{t.id} | cap={cap} | status={status} | type={type(t).__name__}')
