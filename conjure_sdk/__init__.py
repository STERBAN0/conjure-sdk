"""Conjure SDK — the gesture engine, without the rendered effects.

Conjure's pipeline is webcam → tracking → engine → poses → router → effects.
This package exposes everything up to and including the router as a clean,
rendering-free API, so you can drive your own output (a game, an overlay, a
VTuber rig, a hardware trigger) from the same gesture engine.

Two tiers
---------
Pure — no pygame; no camera once you have landmarks::

    from conjure_sdk import GesturePipeline, make_frame

    pipe = GesturePipeline()
    result = pipe.update(make_frame(hands=my_hands))
    print(result.ability.name, result.ability.phase, result.ability.charge)

Batteries-included — adds the webcam + MediaPipe trackers::

    from conjure_sdk import GesturePipeline, WebcamSource

    pipe = GesturePipeline()
    pipe.on("ability_release", lambda name, intensity, frame: print(name, intensity))

    with WebcamSource(face=True) as source:
        for frame in source.frames():
            pipe.update(frame)

Events
------
Subscribe with ``pipe.on(event, fn)``. See `conjure_sdk.events` for names and
payloads: ability_enter, ability_charge, ability_active, ability_release,
ability_exit, projectile_spawn.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from conjure_sdk import events
from conjure_sdk.pipeline import GesturePipeline, PipelineResult, make_frame
from core.hooks import HookBus
from core.state import (
    PHASE_ACTIVE,
    PHASE_CHARGING,
    PHASE_COOLDOWN,
    PHASE_IDLE,
    PHASE_RELEASING,
    AbilityState,
    FaceData,
    FrameState,
    GestureSignals,
    HandData,
    ProjectileSpawn,
)
from gestures.poses import PoseMatch
from gestures.router import AbilityDef, default_abilities

if TYPE_CHECKING:
    # Type checkers and IDEs resolve WebcamSource statically without triggering
    # the opencv/mediapipe import at module load.
    from conjure_sdk.sources import WebcamSource

__version__ = "0.1.0"


def __getattr__(name: str) -> object:
    """Lazily import the tracking tier (PEP 562).

    `WebcamSource` lives in `conjure_sdk.sources`, which pulls in opencv +
    mediapipe. Importing it lazily keeps the pure pipeline (`GesturePipeline` +
    `make_frame`) usable on a numpy-only install; opencv/mediapipe are only
    required once you actually touch `WebcamSource` (the `tracking` extra).
    """
    if name == "WebcamSource":
        from conjure_sdk.sources import WebcamSource

        return WebcamSource
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    # high-level API
    "GesturePipeline",
    "PipelineResult",
    "make_frame",
    "WebcamSource",
    "events",
    # plumbing / customisation
    "HookBus",
    "AbilityDef",
    "default_abilities",
    "PoseMatch",
    # data types
    "FrameState",
    "HandData",
    "FaceData",
    "GestureSignals",
    "AbilityState",
    "ProjectileSpawn",
    # ability phases
    "PHASE_IDLE",
    "PHASE_CHARGING",
    "PHASE_ACTIVE",
    "PHASE_RELEASING",
    "PHASE_COOLDOWN",
]
