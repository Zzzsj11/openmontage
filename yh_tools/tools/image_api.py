"""图片生成 API 客户端（api-aigc.fzyinghe.com 异步生图）。

统一封装文生图 / 图生图的调用逻辑：先创建任务拿到 taskId，
再轮询任务详情直到成功 / 失败，最终返回生成图片的地址。
文生图与图生图使用同一接口，区别在于请求体是否携带 image 字段。

接口说明：
    - 创建任务: POST /image/generation/tasks
    - 查询详情: GET  /image/generation/tasks/{taskId}
    - 鉴权:     请求头 x-api-key: <API_KEY>
"""

import os
import time

import requests


def _get_config() -> tuple[str, str, str]:
    """从环境变量读取图片 API 的 base_url、api_key、model。"""
    base_url = os.getenv("IMAGE_API_BASE_URL", "https://api-aigc.fzyinghe.com").rstrip("/")
    api_key = os.getenv("IMAGE_API_KEY")
    model = os.getenv("IMAGE_MODEL", "gpt-image-2")
    if not api_key:
        raise RuntimeError("未配置 IMAGE_API_KEY，请在 .env 中填入图片生成 API Key。")
    return base_url, api_key, model


def create_and_wait(
    prompt: str,
    size: str = "1024x1024",
    n: int = 1,
    image: str | list[str] | None = None,
) -> str:
    """创建生图任务并轮询结果，返回图片地址或失败原因说明。

    Args:
        prompt: 图片内容 / 编辑指令的文字描述。
        size: 图片尺寸，如 "1024x1024"。
        n: 生成数量，默认 1。
        image: 可选。图生图的参考图 URL（单个字符串或字符串列表）；
               不传即为文生图。

    Returns:
        成功时返回图片 URL（多张以空格分隔）；失败/超时返回说明文本。
    """
    try:
        base_url, api_key, model = _get_config()
    except RuntimeError as exc:
        return f"图片生成失败：{exc}"

    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "*/*",
    }
    payload: dict = {"model": model, "prompt": prompt, "size": size, "n": n}
    if image:
        payload["image"] = image

    # 1. 创建生图任务
    try:
        resp = requests.post(
            f"{base_url}/image/generation/tasks",
            headers=headers,
            json=payload,
            timeout=30,
        )
        result = resp.json()
    except requests.RequestException as exc:
        return f"图片生成失败：创建任务请求出错（{exc}）。"
    except ValueError:
        return f"图片生成失败：创建任务返回非 JSON（HTTP {resp.status_code}）。"

    if result.get("code") != 200:
        return f"图片生成失败：{result.get('msg', '未知错误')}（{result.get('data')}）。"

    task_id = (result.get("data") or {}).get("taskId")
    if not task_id:
        return f"图片生成失败：未从响应中获取到 taskId（{result}）。"

    # 2. 轮询任务详情，直到成功 / 失败或超时
    query_url = f"{base_url}/image/generation/tasks/{task_id}"
    poll_interval = 3      # 每次轮询间隔（秒）
    max_wait = 300         # 最长等待时间（秒）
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
            urls = data.get("resultUrls") or (
                [data["resultUrl"]] if data.get("resultUrl") else []
            )
            if not urls:
                return f"图片生成失败：任务 {task_id} 成功但未返回图片地址。"
            return " ".join(urls)
        if status in {"FAILED", "CANCELLED"}:
            reason = data.get("failReason") or status
            return f"图片生成失败：任务 {task_id} 状态为 {status}，原因：{reason}。"
        # PENDING / RUNNING / QUEUED：继续等待

    return f"图片生成超时：任务 {task_id} 在 {max_wait} 秒内未完成，请稍后凭 taskId 查询。"
