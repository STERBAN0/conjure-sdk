# Handoff

Snapshot of where `conjure-sdk` stands, for picking work back up later (by you
or anyone else).

## What this repo is

`conjure-sdk` is the [Conjure](https://github.com/STERBAN0/Conjure) gesture
engine (`core/`, `gestures/`, `vision/`, `config.py`) extracted with the
pygame renderer stripped out. It's headless by design: feed it webcam frames
or your own hand/face landmarks, read back ability state and continuous
signals, drive whatever output you want. See the root [`README.md`](../README.md)
and [`conjure_sdk/README.md`](../conjure_sdk/README.md) for the API.

## Current status

- `0.1.0`, MIT licensed, no secrets in the tree.
- CI (`.github/workflows/tests.yml`): ruff + pytest across ubuntu/macos/windows
  × Python 3.10–3.13. All green as of the latest merge to `main`.
- 146 tests, webcam-free and deterministic.
- No git tag / GitHub release cut yet for `0.1.0`. `pyproject.toml`'s
  `homepageUrl` is also still blank. Neither is blocking; do either whenever
  a release is actually wanted.

## Recent work (this pass)

Landed via [PR #1](https://github.com/STERBAN0/conjure-sdk/pull/1), merged to
`main`:

1. **Per-eye and mouth detection, fixed and added to `FaceTracker`**
   (`vision/face_tracker.py`, `core/state.py`).
   - `FaceData.both_eyes_closed` is unchanged — still computed directly from
     the `eyeBlinkLeft`/`eyeBlinkRight` blendshapes, exactly as upstream
     Conjure does, because it's load-bearing for the real Laser Eyes ability
     (`gestures/poses.py`, `gestures/router_laser.py`).
   - New `FaceData.left_eye_closed` / `right_eye_closed` are derived from
     landmark geometry instead (eyelid-gap / eye-width ratio via
     `_eye_open_ratio`), tied to the same `_LEFT_EYE_FALLBACK` /
     `_RIGHT_EYE_FALLBACK` index groups already used for `left_eye_px` /
     `right_eye_px`. The blendshape labels don't reliably map to left/right
     once the frame is mirrored, which is why the two states diverged and one
     eye's ring used to mirror the other eye's — geometry sidesteps that
     entirely.
   - New `FaceData.mouth_open` / `mouth_px` use the same shape of geometric
     check (`_mouth_open_ratio`: inner-lip gap / mouth width, landmarks
     61/291/13/14).
   - Two threshold constants control sensitivity, both in
     `vision/face_tracker.py`:
     - `_EYE_OPEN_RATIO_THRESHOLD = 0.22` — an eye counts as closed when its
       ratio drops *below* this. Raised once already (from 0.15) after live
       testing showed it required an exaggerated squint to trigger. May need
       further tuning; I can't test this live myself, so treat it as a
       starting point, not a final value.
     - `_MOUTH_OPEN_RATIO_THRESHOLD = 0.35` — untested live, first-guess
       default. Watch for it being too eager/lazy in practice.

2. **`examples/debug_view.py` + `examples/hud_debug.py`** — a pygame demo
   wired against the SDK's own public API (`GesturePipeline`, `WebcamSource`),
   showing hand skeleton, face mesh, per-eye/mouth rings, gaze vector, and a
   tracking-only telemetry panel (fps, hand span/grip, rotation, eye/mouth/
   gaze state). No ability/gameplay UI — this proves the tracking, not the
   game.
   - `hud_debug.py` is a trimmed port of Conjure's actual
     `effects/hud.py` (ability roster, charge UI, controls legend, and audio
     status were all cut — those are Conjure-app concerns, not SDK output).
   - Run with `python examples/debug_view.py --face` (needs
     `python scripts/download_model.py` run once first).

## If you pick this back up

- If eye/mouth sensitivity still feels off, the two thresholds above are the
  only numbers to touch — no other logic should need to change.
- The debug view has no automated test (it needs a live camera + a human);
  verify it manually after touching `FaceTracker` or `hud_debug.py`.
- Before any further face-tracking changes, re-read the mirror/mirroring note
  at the top of `vision/face_tracker.py` — it's the thing that caused the
  original left/right bug and is easy to get backwards again.

## Doc audit (2026-07-13)

Prompted by a LinkedIn post draft that overstated the SDK's ability-router
output as if it were part of the `debug_view.py` demo. Re-verified every claim
in both READMEs and this file against the code:

- Root `README.md`'s "core/, gestures/, vision/, and config.py are the Conjure
  engine, unmodified" line was stale — `vision/face_tracker.py` and
  `core/state.py` diverged from upstream for the per-eye/mouth work above.
  Fixed.
- Everything else in both READMEs and this file checked out: per-eye/mouth
  independence, the `both_eyes_closed` blendshape signal being separate from
  per-eye geometry, the thumb's distance-ratio heuristic (the inverted-thumb
  bug it replaced is fixed, not present), and the pipeline/events/roster
  tables are all accurate to current code.
- The pose/ability layer (`gestures/poses.py`, `gestures/router*.py`) is not
  dead code — `GesturePipeline.update()` runs it every frame, it's the reason
  `examples/headless_events.py` exists, and it has the heaviest test coverage
  in the repo. It's just genuinely absent from `debug_view.py`, by design.
- One near-exception, evaluated for removal and kept: `_is_laser_eyes()` in
  `gestures/poses.py` no longer drives ability charging directly (the router
  drops its match and runs its own face-driven charge/fire machine in
  `router_laser.py` instead). It looked like a removal candidate at first
  glance, but it's wired straight into `_raw_matches()` (`gestures/poses.py`
  line 139, runs every frame a face is present) and has ~12 dedicated tests
  across `tests/test_face.py` and `tests/test_poses.py` asserting the exact
  behavior it provides: `result.matches` reports a `laser_eyes` `PoseMatch`
  once eyes have been closed past the blink grace, independent of whether the
  router is actually charging. Removing it would delete working, tested,
  intentionally-documented functionality (the docstring explains exactly why
  it's kept) purely to tidy up an unused HUD roster line. Not worth it. Left
  as-is.
