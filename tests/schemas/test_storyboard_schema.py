"""Tests for the storyboard artifact schema (music-video pipeline).

Valid sample passes; violations are rejected: 3s/16s/non-integer shot
durations, 24 shots, missing required fields. Also verifies checkpoint
integration: the `storyboard` stage of the music-video pipeline accepts
a storyboard artifact and enforces its schema.
"""

import sys
from pathlib import Path

import jsonschema
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from schemas.artifacts import ARTIFACT_NAMES, validate_artifact  # noqa: E402


def _make_shot(n: int, start: float, duration: int) -> dict:
    end = start + duration
    return {
        "shotNumber": n,
        "name": f"镜头{n}",
        "startTime": f"0:00:{start:05.2f}",
        "endTime": f"0:00:{end:05.2f}",
        "duration": duration,
        "lyrics": "城市的灯光",
        "singer": "男",
        "songSection": "主歌A",
        "shotType": "人物镜",
        "character": "015号人物",
        "shotSize": "中景",
        "cameraAngle": "平视",
        "cameraMovement": "固定",
        "sceneDescription": "城市街道，黄昏，细雨",
        "characterAction": "男主撑伞走过街角",
        "colorTone": "冷蓝调，低饱和",
        "lighting": "路灯轮廓光",
        "emotionalAtmosphere": "悸动",
        "pacing": "正常",
        "transition": "硬切",
        "seedancePrompt": "电影级MV风格，都市抒情氛围……",
    }


def _make_storyboard(shot_count: int = 2) -> dict:
    shots = []
    t = 0.0
    for i in range(1, shot_count + 1):
        shots.append(_make_shot(i, t, 5))
        t += 5
    return {
        "meta": {
            "songName": "测试歌曲",
            "assFile": "tests/fixtures/mini.ass",
            "songStyle": "抒情情歌",
            "emotionalTone": "伤感怀念",
            "duration": t,
            "shotCount": shot_count,
            "narrativeStyle": "线性剧情叙事",
            "storyline": "一对恋人在城市中相遇又分离的故事",
            "visualTone": "冷暖交替",
            "provenance": {
                "generated_by": "storyboard-director",
                "pipeline": "music-video",
                "tool_versions": {"ass_parser": "0.1.0"},
                "seed_policy": "provider default",
            },
        },
        "characters": [
            {
                "id": "015",
                "source": "人物库",
                "role": "男主",
                "age": "约25岁",
                "style": "都市青年",
                "description": "黑色短发，深灰大衣",
            }
        ],
        "shots": shots,
    }


def test_storyboard_registered():
    assert "storyboard" in ARTIFACT_NAMES


def test_valid_storyboard_passes():
    validate_artifact("storyboard", _make_storyboard())


def test_valid_storyboard_with_backfill_fields():
    sb = _make_storyboard()
    sb["shots"][0]["assetPath"] = "projects/p1/assets/video/shot_01.mp4"
    sb["shots"][0]["referenceImages"] = ["character_library/015.png"]
    sb["shots"][1]["assetPath"] = None
    sb["shots"][1]["referenceImages"] = None
    validate_artifact("storyboard", sb)


@pytest.mark.parametrize("bad_duration", [3, 16])
def test_shot_duration_out_of_range_rejected(bad_duration):
    sb = _make_storyboard()
    sb["shots"][0]["duration"] = bad_duration
    with pytest.raises(jsonschema.ValidationError):
        validate_artifact("storyboard", sb)


def test_shot_duration_non_integer_rejected():
    sb = _make_storyboard()
    sb["shots"][0]["duration"] = 5.5
    with pytest.raises(jsonschema.ValidationError):
        validate_artifact("storyboard", sb)


def test_more_than_23_shots_rejected():
    sb = _make_storyboard(shot_count=24)
    sb["meta"]["shotCount"] = 23  # isolate the shots maxItems check
    with pytest.raises(jsonschema.ValidationError):
        validate_artifact("storyboard", sb)


def test_23_shots_accepted():
    validate_artifact("storyboard", _make_storyboard(shot_count=23))


@pytest.mark.parametrize("missing_field", ["seedancePrompt", "cameraMovement", "transition"])
def test_missing_required_shot_field_rejected(missing_field):
    sb = _make_storyboard()
    del sb["shots"][0][missing_field]
    with pytest.raises(jsonschema.ValidationError):
        validate_artifact("storyboard", sb)


def test_missing_required_meta_field_rejected():
    sb = _make_storyboard()
    del sb["meta"]["narrativeStyle"]
    with pytest.raises(jsonschema.ValidationError):
        validate_artifact("storyboard", sb)


# ---- checkpoint integration (music-video `storyboard` stage) ----

def _checkpoint(stage, status, artifacts):
    return {
        "version": "1.0",
        "project_id": "proj",
        "pipeline_type": "music-video",
        "stage": stage,
        "status": status,
        "timestamp": "2026-01-01T00:00:00Z",
        "artifacts": artifacts,
    }


def test_music_video_declares_storyboard_stage():
    from lib.checkpoint import get_pipeline_stages

    stages = get_pipeline_stages("music-video")
    assert stages == ["idea", "proposal", "storyboard", "assets", "edit", "compose", "publish"]


def test_storyboard_checkpoint_validates():
    from lib.checkpoint import validate_checkpoint

    validate_checkpoint(
        _checkpoint("storyboard", "completed", {"storyboard": _make_storyboard()})
    )


def test_storyboard_checkpoint_rejects_invalid_artifact():
    from lib.checkpoint import CheckpointValidationError, validate_checkpoint

    bad = _make_storyboard()
    bad["shots"][0]["duration"] = 3
    with pytest.raises(CheckpointValidationError):
        validate_checkpoint(_checkpoint("storyboard", "completed", {"storyboard": bad}))
