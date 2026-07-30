"""Tests for the ass_parser tool (music-video pipeline, mv-storyboard Step 1).

Covers: UTF-8/GBK dual-encoding, karaoke tag stripping ({\K}/{\k}/mixed
override tags), centisecond time precision, singer-role mapping
(男/女/合/配唱/Default), [Events]-only extraction, and registry discovery.
"""

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.analysis.ass_parser import (  # noqa: E402
    AssParser,
    map_singer,
    parse_ass_time,
    strip_tags,
)

FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "mini.ass"


# ---- unit helpers ----

def test_parse_time_centisecond_precision():
    assert parse_ass_time("0:00:14.97") == 14.97
    assert parse_ass_time("0:03:16.39") == 196.39
    assert parse_ass_time("1:00:00.00") == 3600.0


def test_strip_karaoke_tags_upper_and_lower():
    assert strip_tags(r"{\K50}城市{\K30}的{\K40}灯光") == "城市的灯光"
    assert strip_tags(r"{\k30}照亮{\k40}夜的{\k50}方向") == "照亮夜的方向"


def test_strip_mixed_override_tags_keeps_lyric_intact():
    assert strip_tags(r"{\pos(960,980)}{\K40}我们{\K40}一起{\K40}歌唱") == "我们一起歌唱"
    assert strip_tags(r"{\fad(200,200)}{\K50}直到{\K50}天亮") == "直到天亮"


@pytest.mark.parametrize("style,expected", [
    ("男：", "男"),
    ("女声", "女"),
    ("合唱", "合"),
    ("配唱", "配唱"),
    ("一词", "配唱"),
    ("Default", "Default"),
    ("Karaoke", "Default"),
])
def test_singer_role_mapping(style, expected):
    assert map_singer(style) == expected


# ---- execute() on the UTF-8 fixture ----

@pytest.fixture(scope="module")
def parsed():
    result = AssParser().execute({"input_path": str(FIXTURE)})
    assert result.success, result.error
    return result.data


def test_fixture_parses_all_lines(parsed):
    assert parsed["line_count"] == 4
    texts = [l["text"] for l in parsed["lines"]]
    assert texts == ["城市的灯光", "照亮夜的方向", "我们一起歌唱", "直到天亮"]
    # No tag residue anywhere
    assert all("{" not in t and "}" not in t for t in texts)


def test_fixture_singers_and_times(parsed):
    lines = parsed["lines"]
    assert [l["singer"] for l in lines] == ["男", "女", "合", "Default"]
    assert lines[0]["start"] == 5.0
    assert lines[0]["end"] == 8.5
    assert parsed["total_duration"] == 24.97


def test_fixture_gaps_for_section_analysis(parsed):
    kinds = {(g["kind"], g["duration"]) for g in parsed["gaps"]}
    # 5s intro before the first line; 4s interlude between 12.00 and 16.00.
    assert ("intro", 5.0) in kinds
    assert ("interlude", 4.0) in kinds
    # The 0s gap at 8.50 must NOT appear (only >3s counts).
    assert all(g["duration"] > 3 for g in parsed["gaps"])


# ---- encoding fallback ----

def test_gbk_encoded_file_falls_back(tmp_path):
    content = FIXTURE.read_text(encoding="utf-8")
    gbk_file = tmp_path / "gbk_sample.ass"
    gbk_file.write_bytes(content.encode("gbk"))

    result = AssParser().execute({"input_path": str(gbk_file)})
    assert result.success, result.error
    assert result.data["encoding"] == "gbk"
    assert result.data["lines"][0]["text"] == "城市的灯光"
    assert result.data["lines"][0]["singer"] == "男"


def test_utf8_fixture_reports_utf8(parsed):
    assert parsed["encoding"] in ("utf-8", "utf-8-sig")


# ---- [Events]-only extraction & error paths ----

def test_dialogue_outside_events_is_ignored(tmp_path):
    rogue = tmp_path / "rogue.ass"
    rogue.write_text(
        "[Script Info]\n"
        "Dialogue: 0,0:00:01.00,0:00:02.00,男,,0,0,0,,不该出现\n"
        "[Events]\n"
        "Dialogue: 0,0:00:03.00,0:00:04.00,女,,0,0,0,,{\\K20}只有这句\n",
        encoding="utf-8",
    )
    result = AssParser().execute({"input_path": str(rogue)})
    assert result.success
    assert result.data["line_count"] == 1
    assert result.data["lines"][0]["text"] == "只有这句"


def test_missing_file_fails_cleanly():
    result = AssParser().execute({"input_path": "does/not/exist.ass"})
    assert not result.success
    assert "not found" in result.error.lower() or "File not found" in result.error


def test_no_dialogue_lines_fails_cleanly(tmp_path):
    empty = tmp_path / "empty.ass"
    empty.write_text("[Script Info]\nTitle: 空文件\n", encoding="utf-8")
    result = AssParser().execute({"input_path": str(empty)})
    assert not result.success


# ---- registry discovery ----

def test_registered_in_analysis_capability():
    from tools.tool_registry import registry

    registry.discover()
    catalog = registry.capability_catalog()
    analysis_names = {t["name"] for t in catalog.get("analysis", [])}
    assert "ass_parser" in analysis_names
