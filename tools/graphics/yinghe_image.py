"""Yinghe (api-aigc.fzyinghe.com) async image generation and editing.

Text-to-image and image-to-image share one endpoint; passing an `image`
field switches the task to edit mode. The API is task-based: create a task,
then poll until SUCCESS/FAILED, and download the resulting image(s).

API summary:
    - Create task: POST /image/generation/tasks   (header: x-api-key)
    - Query task:  GET  /image/generation/tasks/{taskId}
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from tools.base_tool import (
    BaseTool,
    Determinism,
    ExecutionMode,
    ResourceProfile,
    RetryPolicy,
    ToolResult,
    ToolRuntime,
    ToolStability,
    ToolStatus,
    ToolTier,
)

DEFAULT_BASE_URL = "https://api-aigc.fzyinghe.com"
POLL_INTERVAL_SECONDS = 3
MAX_WAIT_SECONDS = 300


class YingheImage(BaseTool):
    name = "yinghe_image"
    version = "0.1.0"
    tier = ToolTier.GENERATE
    capability = "image_generation"
    provider = "yinghe"
    stability = ToolStability.EXPERIMENTAL
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.STOCHASTIC
    runtime = ToolRuntime.API

    dependencies = ["env:IMAGE_API_KEY"]
    install_instructions = (
        "Set IMAGE_API_KEY to your api-aigc.fzyinghe.com API key in .env.\n"
        "  Optional: IMAGE_API_BASE_URL (default https://api-aigc.fzyinghe.com),\n"
        "  IMAGE_MODEL (default gpt-image-2)"
    )
    agent_skills = []

    capabilities = [
        "generate_image",
        "edit_image",
        "text_to_image",
        "image_to_image",
    ]
    supports = {
        "image_edit": True,
        "multiple_outputs": True,
        "custom_size": True,
        "reference_image": True,
        "multiple_reference_images": True,
    }
    best_for = [
        "general-purpose image generation via aggregator API",
        "instruction-based image edits from a reference URL",
    ]
    not_good_for = [
        "offline generation",
        "editing local files (reference images must be public URLs)",
    ]

    input_schema = {
        "type": "object",
        "required": ["prompt"],
        "properties": {
            "prompt": {
                "type": "string",
                "description": "Image description, or the edit instruction in edit mode",
            },
            "generation_mode": {
                "type": "string",
                "enum": ["generate", "edit"],
                "default": "generate",
                "description": "Use 'edit' when providing image_url/image_urls.",
            },
            "size": {
                "type": "string",
                "default": "1024x1024",
                "description": "Output size, e.g. 1024x1024 / 1280x720",
            },
            "n": {"type": "integer", "minimum": 1, "maximum": 4, "default": 1},
            "image_url": {
                "type": "string",
                "description": "Reference image URL for edit mode (must be publicly reachable)",
            },
            "image_urls": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Multiple reference image URLs for edit mode",
            },
            "model": {"type": "string", "description": "Override IMAGE_MODEL"},
            "output_path": {"type": "string"},
        },
    }

    resource_profile = ResourceProfile(
        cpu_cores=1, ram_mb=512, vram_mb=0, disk_mb=100, network_required=True
    )
    retry_policy = RetryPolicy(max_retries=2, retryable_errors=["rate_limit", "timeout"])
    idempotency_key_fields = ["prompt", "generation_mode", "size", "n", "model"]
    side_effects = ["writes image file(s) to output_path", "calls fzyinghe image API"]
    user_visible_verification = ["Inspect generated image(s) for prompt/edit fidelity"]

    @staticmethod
    def _config() -> tuple[str, str | None, str]:
        base_url = os.environ.get("IMAGE_API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
        api_key = os.environ.get("IMAGE_API_KEY")
        model = os.environ.get("IMAGE_MODEL", "gpt-image-2")
        return base_url, api_key, model

    def get_status(self) -> ToolStatus:
        if self._config()[1]:
            return ToolStatus.AVAILABLE
        return ToolStatus.UNAVAILABLE

    def estimate_cost(self, inputs: dict[str, Any]) -> float:
        # The aggregator does not publish per-image pricing; report 0 and let
        # the account dashboard be the source of truth.
        return 0.0

    def estimate_runtime(self, inputs: dict[str, Any]) -> float:
        return 60.0

    @staticmethod
    def _infer_extension(url: str) -> str:
        suffix = Path(urlparse(url).path).suffix.lower()
        if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
            return suffix
        return ".png"

    @staticmethod
    def _output_paths(output_path: str | None, count: int, extension: str) -> list[Path]:
        if not output_path:
            return [Path(f"yinghe_image_{idx + 1}{extension}") for idx in range(count)]
        path = Path(output_path)
        suffix = path.suffix or extension
        if count == 1:
            return [path if path.suffix else path.with_suffix(suffix)]
        base = path.with_suffix("") if path.suffix else path
        return [base.parent / f"{base.name}_{idx + 1}{suffix}" for idx in range(count)]

    def execute(self, inputs: dict[str, Any]) -> ToolResult:
        base_url, api_key, model = self._config()
        if not api_key:
            return ToolResult(
                success=False,
                error="IMAGE_API_KEY not set. " + self.install_instructions,
            )

        import requests

        start = time.time()
        model = inputs.get("model") or model
        headers = {
            "x-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "*/*",
        }
        payload: dict[str, Any] = {
            "model": model,
            "prompt": inputs["prompt"],
            "size": inputs.get("size", "1024x1024"),
            "n": int(inputs.get("n", 1)),
        }
        # Any reference image switches the task to edit (image-to-image).
        images = list(inputs.get("image_urls") or [])
        if inputs.get("image_url"):
            images.insert(0, inputs["image_url"])
        if images:
            payload["image"] = images[0] if len(images) == 1 else images
        elif inputs.get("generation_mode") == "edit":
            return ToolResult(
                success=False,
                error="Edit mode requires image_url or image_urls (public URLs)",
            )

        # 1. Create the async task.
        try:
            resp = requests.post(
                f"{base_url}/image/generation/tasks",
                headers=headers,
                json=payload,
                timeout=30,
            )
            result = resp.json()
        except Exception as e:
            return ToolResult(success=False, error=f"Yinghe image task creation failed: {e}")

        if result.get("code") != 200:
            return ToolResult(
                success=False,
                error=f"Yinghe image task rejected: {result.get('msg', 'unknown')} ({result.get('data')})",
            )
        task_id = (result.get("data") or {}).get("taskId")
        if not task_id:
            return ToolResult(success=False, error=f"Yinghe response missing taskId: {result}")

        # 2. Poll until the task reaches a terminal state.
        query_url = f"{base_url}/image/generation/tasks/{task_id}"
        deadline = time.time() + MAX_WAIT_SECONDS
        urls: list[str] = []
        while time.time() < deadline:
            time.sleep(POLL_INTERVAL_SECONDS)
            try:
                q = requests.get(query_url, headers=headers, timeout=30)
                data = (q.json() or {}).get("data") or {}
            except Exception:
                continue  # transient poll failure — keep waiting
            status = str(data.get("status", "")).upper()
            if status == "SUCCESS":
                urls = data.get("resultUrls") or (
                    [data["resultUrl"]] if data.get("resultUrl") else []
                )
                if not urls:
                    return ToolResult(
                        success=False,
                        error=f"Yinghe task {task_id} succeeded but returned no image URL",
                    )
                break
            if status in {"FAILED", "CANCELLED"}:
                reason = data.get("failReason") or status
                return ToolResult(
                    success=False,
                    error=f"Yinghe image task {task_id} {status}: {reason}",
                )
        else:
            return ToolResult(
                success=False,
                error=f"Yinghe image task {task_id} timed out after {MAX_WAIT_SECONDS}s",
            )

        # 3. Download results to disk (media artifacts must live on disk).
        extension = self._infer_extension(urls[0])
        output_paths = self._output_paths(inputs.get("output_path"), len(urls), extension)
        artifacts: list[str] = []
        try:
            for url, output_path in zip(urls, output_paths):
                output_path.parent.mkdir(parents=True, exist_ok=True)
                download = requests.get(url, timeout=120)
                download.raise_for_status()
                output_path.write_bytes(download.content)
                artifacts.append(str(output_path))
        except Exception as e:
            return ToolResult(success=False, error=f"Yinghe image download failed: {e}")

        return ToolResult(
            success=True,
            data={
                "provider": "yinghe",
                "model": model,
                "prompt": inputs["prompt"],
                "generation_mode": "edit" if images else "generate",
                "task_id": task_id,
                "output": artifacts[0],
                "outputs": artifacts,
                "source_urls": urls,
                "images_generated": len(artifacts),
            },
            artifacts=artifacts,
            cost_usd=self.estimate_cost(inputs),
            duration_seconds=round(time.time() - start, 2),
            model=model,
        )
