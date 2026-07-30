"""媒体占位文件生成工具。

stub 阶段没有接入真实生成模型，这里用无第三方依赖的 SVG 生成一张
可在浏览器直接显示的占位图，并保存到项目根目录的 outputs/ 下，
返回可通过后端 /outputs 访问的 URL。真实接入模型后替换本模块即可。
"""

import html
import os
import uuid

# 项目根目录下的 outputs/（相对本文件上一级）
OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")


def _ensure_dir() -> None:
    os.makedirs(OUTPUTS_DIR, exist_ok=True)


def _write_svg(filename: str, svg: str) -> str:
    """写入 SVG 文件并返回其可访问的 URL 路径。"""
    return _write_text(filename, svg)


def _write_text(filename: str, content: str) -> str:
    """写入文本文件（SVG/TXT/SRT 等）并返回其可访问的 URL 路径。"""
    _ensure_dir()
    path = os.path.join(OUTPUTS_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"/outputs/{filename}"


def _wrap_text(text: str, width: int = 16) -> list:
    """把长文本按固定宽度分行，便于在 SVG 中换行显示。"""
    return [text[i : i + width] for i in range(0, len(text), width)] or [""]


def make_placeholder(label: str, prompt: str, color: str = "#667eea") -> str:
    """生成一张带标题与描述文字的占位图，返回其 URL。

    Args:
        label: 图片左上角的类型标签，如“生成图片”。
        prompt: 用户的文字描述，会绘制在图片中央。
        color: 主题色（渐变起始色）。
    """
    filename = f"image_{uuid.uuid4().hex[:8]}.svg"
    lines = _wrap_text(prompt, 16)[:4]  # 最多显示 4 行
    text_spans = "".join(
        f'<tspan x="256" dy="{0 if i == 0 else 40}">{html.escape(line)}</tspan>'
        for i, line in enumerate(lines)
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{color}"/>
      <stop offset="100%" stop-color="#764ba2"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" fill="url(#g)"/>
  <text x="28" y="52" fill="#ffffff" font-size="24" font-family="sans-serif" opacity="0.85">{html.escape(label)}</text>
  <text x="256" y="230" fill="#ffffff" font-size="30" font-family="sans-serif"
        text-anchor="middle" font-weight="600">{text_spans}</text>
  <text x="256" y="470" fill="#ffffff" font-size="16" font-family="sans-serif"
        text-anchor="middle" opacity="0.7">[stub 占位图]</text>
</svg>"""
    return _write_svg(filename, svg)
