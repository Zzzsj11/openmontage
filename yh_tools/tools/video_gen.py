"""视频生成工具（接入 api-aigc.fzyinghe.com 视频生成 API）。

采用异步任务模式：先创建视频生成任务拿到 taskId，再轮询任务详情
直到任务成功 / 失败 / 取消，最终返回生成视频的地址。

接口说明：
    - 创建任务: POST /video/generation/tasks
    - 查询详情: GET  /video/generation/tasks/{taskId}
    - 鉴权:     Authorization: Bearer <API_KEY>
"""

import os
import time
import uuid

import requests
from langchain_core.tools import tool


def _get_config() -> tuple[str, str, str]:
    """从环境变量读取视频 API 的 base_url、api_key、model。"""
    base_url = os.getenv("VIDEO_API_BASE_URL", "https://api-aigc.fzyinghe.com").rstrip("/")
    api_key = os.getenv("VIDEO_API_KEY")
    model = os.getenv("VIDEO_MODEL", "doubao-seedance-2.0")
    if not api_key:
        raise RuntimeError("未配置 VIDEO_API_KEY，请在 .env 中填入视频生成 API Key。")
    return base_url, api_key, model


def _build_content(prompt: str, image_urls: list[str] | None) -> list[dict]:
    """构建请求体中的 content 数组：文本 + 可选参考图。"""
    content: list[dict] = [{"type": "text", "text": prompt}]
    for url in image_urls or []:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": url},
                "role": "reference_image",
            }
        )
    return content


@tool
def generate_video(
    prompt: str,
    duration: int = 5,
    ratio: str = "16:9",
    image_urls: list[str] | None = None,
    generate_audio: bool = True,
    watermark: bool = False,
) -> str:
    """根据文字描述（可选参考图）生成一段视频。

    调用真实的视频生成 API，创建异步任务并轮询直到出结果。

    Args:
        prompt: 视频内容的文字描述，例如“日落时分海浪拍打沙滩的慢镜头”。
        duration: 视频时长（秒），默认 5 秒。
        ratio: 画面比例，如 "16:9" / "9:16" / "1:1"，默认 "16:9"。
        image_urls: 可选的参考图片 URL 列表（如首帧/尾帧参考图）。
        generate_audio: 是否生成音频（背景音等），默认 True。
        watermark: 是否添加水印，默认 False。

    Returns:
        生成视频的访问地址（URL），或失败原因说明。
    """
    try:
        base_url, api_key, model = _get_config()
    except RuntimeError as exc:
        return f"视频生成失败：{exc}"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        # 幂等键：防止网络超时重试产生重复计费
        "Idempotency-Key": str(uuid.uuid4()),
    }
    payload = {
        "model": model,
        "content": _build_content(prompt, image_urls),
        "generate_audio": generate_audio,
        "ratio": ratio,
        "duration": duration,
        "watermark": watermark,
    }

    # 1. 创建视频生成任务
    try:
        resp = requests.post(
            f"{base_url}/video/generation/tasks",
            headers=headers,
            json=payload,
            timeout=30,
        )
        result = resp.json()
    except requests.RequestException as exc:
        return f"视频生成失败：创建任务请求出错（{exc}）。"
    except ValueError:
        return f"视频生成失败：创建任务返回非 JSON（HTTP {resp.status_code}）。"

    if result.get("code") != 200:
        return f"视频生成失败：{result.get('msg', '未知错误')}（{result.get('data')}）。"

    task_id = (result.get("data") or {}).get("taskId")
    if not task_id:
        return f"视频生成失败：未从响应中获取到 taskId（{result}）。"

    # 2. 轮询任务详情，直到进入终态或超时
    query_url = f"{base_url}/video/generation/tasks/{task_id}"
    poll_interval = 5      # 每次轮询间隔（秒）
    max_wait = 600         # 最长等待时间（秒）
    deadline = time.time() + max_wait

    while time.time() < deadline:
        time.sleep(poll_interval)
        try:
            q = requests.get(query_url, headers=headers, timeout=30)
            data = (q.json() or {}).get("data") or {}
        except (requests.RequestException, ValueError):
            # 单次查询失败不终止，继续轮询
            continue

        status = str(data.get("status", "")).upper()
        if status == "SUCCESS":
            video_url = data.get("resultUrl")
            # 只返回视频地址（缩略图与视频内容重复，不再展示）
            return f"已生成视频，地址：{video_url} (taskId={task_id})"
        if status in {"FAILED", "CANCELLED"}:
            reason = data.get("failReason") or status
            return f"视频生成失败：任务 {task_id} 状态为 {status}，原因：{reason}。"
        # PENDING / RUNNING：继续等待

    return f"视频生成超时：任务 {task_id} 在 {max_wait} 秒内未完成，请稍后凭 taskId 查询。"
