# Asset Director - Music Video Pipeline

## When To Use

You are generating one video clip per storyboard shot and producing the
`asset_manifest`. The original mv-storyboard skill ended at the script;
this stage is where OpenMontage turns it into footage (M10).

## Prerequisites

| Layer | Resource | Purpose |
|-------|----------|---------|
| Input | `storyboard` artifact | Shot list with seedancePrompt, duration, referenceImages |
| Input | `proposal_packet` / `decision_log` | Selected provider, cost budget |
| Layer 3 | `.agents/skills/seedance-2-0/` (if Seedance chosen) or the selected provider's skill (e.g. `ai-video-gen`) | Provider-specific API knowledge |
| Schema | `schemas/artifacts/asset_manifest.schema.json` | Artifact validation |

## Process

### 1. Confirm The Provider Route

Use the provider recorded in `decision_log` (never re-decide silently).
Route through `video_selector` or call the provider tool directly
(`seedance_video` / `seedance_replicate` / `yinghe_video`). If the
selected provider is unavailable at run time (missing key, outage),
surface it and record the fallback in `decision_log` — no silent swaps.

### 2. Generate Shot By Shot

For each shot in `storyboard.shots`, in order:

1. **Cost first (M11)**: estimate the shot's cost (`estimate_cost` /
   provider pricing × duration) and record it via `cost_tracker`
   BEFORE generating. Stop and surface if the running total will
   exceed the approved budget.
2. **Reference images (M4)**: if `shot.referenceImages` is non-empty
   and the provider supports reference-conditioned generation (Seedance
   `reference_to_video`, ≤9 images), bind them to lock character
   identity. Otherwise rely on the text prompt alone (original
   behavior).
3. **Generate** with `prompt=shot.seedancePrompt`,
   `duration=shot.duration` (integer seconds, already 4-15 by schema),
   `output_path=projects/<id>/assets/video/shot_NN.mp4`.
4. **Verify** the clip exists and its ffprobe duration matches
   `shot.duration` (±0.5s tolerance); regenerate once on mismatch,
   then surface if still off.
5. **Backfill** `storyboard.shots[].assetPath` with the clip path and
   refresh `partial_progress` in the checkpoint so the board shows
   per-shot progress.

### 3. Write The Asset Manifest

Produce a schema-valid `asset_manifest` listing every clip (path, shot
number, duration, provider, cost, seed when reported). Persist the
updated `storyboard` (with assetPath backfilled) to
`projects/<id>/artifacts/storyboard.json`.

## Review Focus Reminders

- Clip duration == storyboard shot duration, every shot
- Character consistency across shots (reference images when available)
- Actions low-intensity per the Seedance action rules
- Per-shot cost recorded before generation

## Checkpoint

Write `checkpoint_assets.json` per checkpoint-protocol. Fully automatic
— refresh `partial_progress` after every shot rather than waiting.
