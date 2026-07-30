import json, sys
sys.path.insert(0, '.')
from tools.tool_registry import registry
registry.discover()

# Load the proposal packet
with open('projects/taiyang-30s-explainer/proposal_packet.json', 'r', encoding='utf-8') as f:
    packet = json.load(f)

# Get the checkpoint writer
from tools.checkpoint import write_checkpoint

result = write_checkpoint(
    project_id='taiyang-30s-explainer',
    stage='proposal',
    pipeline_type='animated-explainer',
    status='awaiting_human',
    human_approval_required=True,
    artifacts={'proposal_packet': packet}
)
print('Result:', result)
