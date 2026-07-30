import sys
sys.path.insert(0, '.')
from tools.tool_registry import registry
registry.discover()

# Find available methods
methods = [m for m in dir(registry) if not m.startswith('_')]
print('Registry methods:', methods)

# Check support_envelope
env = registry.support_envelope()
print('\nsupport_envelope type:', type(env))
print('support_envelope keys:', list(env.keys()) if isinstance(env, dict) else 'not dict')
