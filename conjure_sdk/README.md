# Conjure SDK

The Conjure gesture engine, **without the rendered effects**.

Conjure's full pipeline is:

```
webcam → tracking → GestureEngine → PoseRecognizer → AbilityRouter → effects (pygame)
└──────────────────────────── conjure_sdk ────────────────────────────┘
```

`conjure_sdk` is everything up to and including the router, exposed as a clean
API. The pygame `effects/` package is just *one* consumer of that surface — the
reference renderer. Use the SDK to drive your own: a game, a stream overlay, a
VTuber rig, a hardware trigger, an LED wall.

The engine never imports `pygame`, `effects`, `audio`, or `system`. The data
flows one way, so dropping the renderer changes nothing upstream.

## Two tiers

### Pure — bring your own landmarks

No pygame, and no camera once you have hand landmarks. Build a frame and run it:

```python
from conjure_sdk import GesturePipeline, make_frame

pipe = GesturePipeline()
result = pipe.update(make_frame(hands=my_hands))      # my_hands: list[HandData]

print(result.ability.name, result.ability.phase, result.ability.charge)
for match in result.matches:
    print(match.name, match.confidence)
```

`make_frame` only needs the landmark data — the engine reads frame *dimensions*,
never pixels, so no image is required. Pass `width`/`height` to match the source
your landmarks came from (defaults to the Conjure window size).

### Batteries-included — use the webcam

Adds the OpenCV + MediaPipe trackers from `vision/`:

```python
from conjure_sdk import GesturePipeline, WebcamSource

pipe = GesturePipeline()
pipe.on("ability_release", lambda name, intensity, frame: print(name, intensity))

with WebcamSource(face=True) as source:      # face=True enables Laser Eyes
    for frame in source.frames():
        result = pipe.update(frame)
        # ... render result.ability / result.signals however you like
```

A runnable version is in [`examples/headless_events.py`](../examples/headless_events.py).
For a visual debug overlay (hand skeleton, face mesh, per-eye/mouth state,
gaze vector, live telemetry), see
[`examples/debug_view.py`](../examples/debug_view.py) — run with
`python examples/debug_view.py --face`.

## Per-frame output

`pipe.update(frame)` returns a `PipelineResult`:

| Field | Type | What it is |
|---|---|---|
| `ability` | `AbilityState` | active ability id, `phase`, `charge` (0..1), `intensity`, hands |
| `signals` | `GestureSignals` | continuous values: `span`, `expansion`, `rotation`, `grip`, `motion_energy`, ... |
| `matches` | `list[PoseMatch]` | every recognised pose this frame with its confidence |
| `frame` | `FrameState` | the frame you passed in |

`AbilityState.phase` is one of `PHASE_IDLE`, `PHASE_CHARGING`, `PHASE_ACTIVE`,
`PHASE_RELEASING`, `PHASE_COOLDOWN` (exported from the package).

### Face tracking (`FaceData`)

`result.frame.face` is `None` unless the source has face tracking on
(`WebcamSource(face=True)`, or a `FaceData` you pass into `make_frame`).
When present:

| Field | Type | What it is |
|---|---|---|
| `present` | `bool` | a face was detected this frame |
| `both_eyes_closed` | `bool` | blendshape-based, drives the Laser Eyes trigger — don't repurpose |
| `eyes_closed_duration` | `float` | seconds `both_eyes_closed` has held continuously |
| `left_eye_closed` / `right_eye_closed` | `bool` | independent per-eye state, from landmark geometry (a wink shows one of each) |
| `mouth_open` | `bool` | from landmark geometry (inner-lip gap / mouth width) |
| `left_eye_px` / `right_eye_px` / `mouth_px` | `tuple[int, int]` | pixel positions, for drawing |
| `face_center` | `np.ndarray` | normalised (x, y) |
| `gaze` | `np.ndarray` | magnitude-carrying 2-D offset, screen space |
| `landmarks` | `np.ndarray \| None` | full (N, 3) normalised face mesh |

`left_eye_closed`/`right_eye_closed`/`mouth_open` are independent of each
other and of `both_eyes_closed` — they exist for consumers that want raw
per-feature state (a debug overlay, a VTuber rig) rather than the ability
trigger signal.

## Events

Subscribe with `pipe.on(name, fn)`. Payloads are passed positionally:

| Event | Callback signature |
|---|---|
| `ability_enter` | `(name, frame, signals)` |
| `ability_charge` | `(name, charge, frame, signals)` |
| `ability_active` | `(name, frame, signals)` |
| `ability_release` | `(name, intensity, frame)` |
| `ability_exit` | `(name)` |
| `projectile_spawn` | `(spawn)` — a `ProjectileSpawn` (kind, origin, direction, speed) |

Names and payload docs also live in `conjure_sdk.events` (`ALL_EVENTS` lists them).

## Customising the roster

`GesturePipeline(abilities=...)` takes a `dict[str, AbilityDef]`. Start from the
full set and trim or extend it:

```python
from conjure_sdk import GesturePipeline, default_abilities

roster = default_abilities()
roster.pop("time_freeze", None)          # drop one
pipe = GesturePipeline(abilities=roster)
```

To add a brand-new ability, add a pose predicate in `gestures/poses.py` and a
router entry in `gestures/router.py::default_abilities()`; the SDK picks it up
automatically.

## Install

```bash
pip install -e .              # pure tier — numpy only
pip install -e ".[tracking]"  # adds WebcamSource (opencv + mediapipe)
```

The pure tier (`GesturePipeline` + `make_frame`) needs only `numpy`.
`WebcamSource` additionally needs `opencv-python` and `mediapipe` plus the
downloaded models (`python scripts/download_model.py`).

## Status

`0.1.0`. The API is small and stable, but the underlying `AbilityDef` /
`PoseMatch` shapes can still change between minor versions. Pin if you depend on
internals beyond `GesturePipeline`, `WebcamSource`, `make_frame`, and the events.
