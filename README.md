# Conjure SDK

[![tests](https://github.com/STERBAN0/conjure-sdk/actions/workflows/tests.yml/badge.svg)](https://github.com/STERBAN0/conjure-sdk/actions/workflows/tests.yml)

Real-time hand and face gesture recognition that emits **abilities**, not just
landmarks. Make a Sasuke seal and the engine tells you `chidori` is charging;
flick your fingers and it fires. This is the [Conjure](https://github.com/STERBAN0/conjure)
engine with the rendering stripped out, so you can drive your own output — a
game, a stream overlay, a VTuber rig, an LED wall, a hardware trigger.

```
webcam → tracking → GestureEngine → PoseRecognizer → AbilityRouter → (your code)
└────────────────────────── conjure_sdk ──────────────────────────┘
```

The engine never imports a renderer. Data flows one direction, so you plug in
wherever you like and read the ability state each frame.

## Install

```bash
pip install -e .              # pure tier — numpy only
pip install -e ".[tracking]"  # adds the webcam tier (opencv + mediapipe)
python scripts/download_model.py   # one-time: MediaPipe hand + face models (~14 MB)
```

Supported Python: 3.10 – 3.13, 64-bit.

## Two tiers

### Pure — bring your own landmarks

No camera, no pygame, numpy only. Feed the engine hand landmarks and read back
the ability state:

```python
from conjure_sdk import GesturePipeline, make_frame

pipe = GesturePipeline()
result = pipe.update(make_frame(hands=my_hands))      # my_hands: list[HandData]

print(result.ability.name, result.ability.phase, result.ability.charge)
```

`make_frame` only needs the landmark data — the engine reads frame *dimensions*,
never pixels. Useful when you already run MediaPipe (or any tracker) elsewhere.

### Batteries-included — use the webcam

Adds the OpenCV + MediaPipe trackers:

```python
from conjure_sdk import GesturePipeline, WebcamSource

pipe = GesturePipeline()
pipe.on("ability_release", lambda name, intensity, frame: print(name, intensity))

with WebcamSource(face=True) as source:      # face=True enables Laser Eyes
    for frame in source.frames():
        result = pipe.update(frame)
        # render result.ability / result.signals however you like
```

Runnable: [`examples/headless_events.py`](examples/headless_events.py). For a
visual look at the raw tracking (hand skeleton, face mesh, per-eye/mouth
state, gaze vector, live telemetry panel), run
[`examples/debug_view.py`](examples/debug_view.py):

```bash
python examples/debug_view.py --face
```

## Per-frame output

`pipe.update(frame)` returns a `PipelineResult`:

| Field | Type | What it is |
|---|---|---|
| `ability` | `AbilityState` | active ability id, `phase`, `charge` (0..1), `intensity`, hands |
| `signals` | `GestureSignals` | continuous values: `span`, `expansion`, `rotation`, `grip`, `motion_energy`, ... |
| `matches` | `list[PoseMatch]` | every recognised pose this frame with its confidence |
| `frame` | `FrameState` | the frame you passed in |

`AbilityState.phase` is one of `PHASE_IDLE`, `PHASE_CHARGING`, `PHASE_ACTIVE`,
`PHASE_RELEASING`, `PHASE_COOLDOWN`.

`result.frame.face` (`FaceData | None`, present when `WebcamSource(face=True)`)
carries per-eye and mouth state independently — `left_eye_closed`,
`right_eye_closed`, `mouth_open` — plus `gaze`, `face_center`, and the raw
mesh `landmarks`. `both_eyes_closed` / `eyes_closed_duration` stay as the
dedicated Laser-Eyes trigger signal.

## Events

Subscribe with `pipe.on(name, fn)`. Payloads are positional:

| Event | Callback signature |
|---|---|
| `ability_enter` | `(name, frame, signals)` |
| `ability_charge` | `(name, charge, frame, signals)` |
| `ability_active` | `(name, frame, signals)` |
| `ability_release` | `(name, intensity, frame)` |
| `ability_exit` | `(name)` |
| `projectile_spawn` | `(spawn)` — a `ProjectileSpawn` |

## Bundled abilities

`chidori`, `fireball`, `frost_nova`, `kamehameha`, `laser_eyes`, `rasengan`,
`reality_tear`, `space_stretch`, `time_freeze`. Customise the roster by passing
`abilities=` to `GesturePipeline` (start from `default_abilities()` and trim or
extend).

See [`conjure_sdk/README.md`](conjure_sdk/README.md) for the full API reference.

## Layout

```
conjure-sdk/
├── conjure_sdk/     the SDK facade (pipeline, sources, events)
├── core/            shared dataclasses + the hook bus
├── gestures/        engine, pose classifier, ability router
├── vision/          webcam + MediaPipe trackers
├── config.py        all engine tunables
├── examples/        headless_events.py, debug_view.py (+ hud_debug.py)
├── scripts/         download_model.py
├── docs/            HANDOFF.md — project state and recent changes
└── tests/           webcam-free unit tests
```

`core/`, `gestures/`, `vision/`, and `config.py` are the Conjure engine. Most of
it is a straight port; `vision/face_tracker.py` and `core/state.py` have since
diverged from upstream to add the independent per-eye and mouth detection
described above. Keeping the engine here makes this repo self-contained; sync
fixes from upstream Conjure when they land, and port SDK-side additions back
if they're generally useful.

## Tests

```bash
pip install -e ".[dev]"
pytest                # webcam-free, deterministic
ruff check .
```

## License

[MIT](LICENSE). The bundled anime sound effects from the upstream Conjure repo
are **not** included here — this is engine code only.
