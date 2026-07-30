"""生图工具（接入 api-aigc.fzyinghe.com 异步生图 API）。

调用真实文生图接口：创建异步任务并轮询直到出图，返回图片地址。
"""

from langchain_core.tools import tool

from tools.image_api import create_and_wait


@tool
def generate_image(prompt: str, size: str = "1024x1024", n: int = 1) -> str:
    """根据文字描述生成图片（文生图）。

    Args:
        prompt: 图片内容的文字描述，例如“一只在草地上奔跑的柴犬”。
        size: 图片尺寸，如 "1024x1024" / "1280x720"，默认 "1024x1024"。
        n: 生成图片的数量，默认 1 张。

    Returns:
        生成图片的访问地址（URL），多张时以空格分隔；失败时返回原因说明。
    """
    return create_and_wait(prompt=prompt, size=size, n=n)
