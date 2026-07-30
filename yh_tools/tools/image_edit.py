"""图片编辑工具（接入 api-aigc.fzyinghe.com 异步生图 API 的图生图能力）。

图生图与文生图共用同一接口，携带 image 字段即为图生图：
以参考图为基础，按指令生成新图，返回图片地址。
"""

from langchain_core.tools import tool

from tools.image_api import create_and_wait


@tool
def edit_image(image_url: str, instruction: str, size: str = "1024x1024") -> str:
    """对已有图片按指令进行编辑 / 重绘（图生图）。

    Args:
        image_url: 待编辑参考图的 URL（需为可公网访问的图片地址）。
        instruction: 编辑指令，例如“把背景换成海边”“改成赛博朋克风格”。
        size: 输出图片尺寸，如 "1024x1024"，默认 "1024x1024"。

    Returns:
        编辑后图片的访问地址（URL）；失败时返回原因说明。
    """
    return create_and_wait(prompt=instruction, size=size, image=image_url)
