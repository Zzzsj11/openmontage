"""工具汇总入口。

在此集中导出所有可供 Agent 调用的工具。新增工具时，
只需在此 import 并加入 ALL_TOOLS 列表即可自动被 Agent 识别。
"""

from tools.image_gen import generate_image
from tools.image_edit import edit_image
from tools.video_gen import generate_video
from tools.skill_tool import load_skill

ALL_TOOLS = [generate_image, edit_image, generate_video, load_skill]

__all__ = [
    "ALL_TOOLS",
    "generate_image",
    "edit_image",
    "generate_video",
    "load_skill",
]
