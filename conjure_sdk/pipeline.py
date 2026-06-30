"""The pure gesture pipeline: the Conjure engine without rendering.

`GesturePipeline` wraps the three engine stages — `GestureEngine`,
`PoseRecognizer`, `AbilityRouter` — behind a single `update(frame)` call.
Feed it a `FrameState` (hands + optional face) and it returns the ability
state, continuous signals, and pose matches for that frame. No pygame, no
webcam: once you have landmarks, this tier has zero heavy dependencies beyond
numpy.

`make_frame` builds a `FrameState` from your own landmarks so you can drive the
engine from any tracking source, not just Conjure's webcam path.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass

import numpy as np

import config
from core.hooks import HookBus
from core.state import (
    AbilityState,
    FaceData,
    FrameState,
    GestureSignals,
    HandData,
)
from gestures.engine import GestureEngine
from gestures.poses import PoseMatch, PoseRecognizer
from gestures.router import AbilityDef, AbilityRouter

# Floor on the per-frame delta, matching main.py, so the first frame (or one
# after a stall) can never divide by zero in the smoothing filters.
_MIN_DT_SECONDS = 1e-3


@dataclass(frozen=True)
class PipelineResult:
    """Everything the engine produced for one frame."""

    frame: FrameState
    signals: GestureSignals
    matches: list[PoseMatch]
    ability: AbilityState


def make_frame(
    hands: Iterable[HandData],
    *,
    face: FaceData | None = None,
    dt: float = 1.0 / 60.0,
    timestamp: float | None = None,
    width: int = config.WINDOW_W,
    height: int = config.WINDOW_H,
) -> FrameState:
    """Build a `FrameState` from externally-produced landmarks — no camera.

    The engine only ever reads ``frame_bgr.shape`` (to map normalised
    coordinates to pixels), never the pixel data, so we supply a zero-memory
    broadcast placeholder of the requested size instead of forcing the caller
    to provide a real image. Pass ``width``/``height`` to match the source the
    landmarks came from; pixel-space outputs (``midpoint_px``, projectile
    origins) scale to those dimensions.
    """
    if timestamp is None:
        timestamp = time.monotonic()
    # Read-only, allocation-free stand-in: shares one zero pixel across the
    # whole (height, width, 3) shape. Nothing in the engine writes to it.
    placeholder = np.broadcast_to(
        np.zeros((1, 1, 3), dtype=np.uint8), (height, width, 3)
    )
    return FrameState(
        frame_bgr=placeholder,
        timestamp=timestamp,
        dt=max(_MIN_DT_SECONDS, dt),
        hands=list(hands),
        face=face,
    )


class GesturePipeline:
    """The Conjure engine with rendering stripped out.

    Construct once, call `update(frame)` per frame. Subscribe to ability
    lifecycle events with `on(event, fn)` (see `conjure_sdk.events`). The
    sub-stages are exposed (`engine`, `poses`, `router`, `hooks`) for callers
    that need finer control.

    Pass `abilities` to override the roster (defaults to the full Conjure set
    via `gestures.router.default_abilities()`); pass `hooks` to share an
    existing `HookBus`.
    """

    def __init__(
        self,
        abilities: dict[str, AbilityDef] | None = None,
        hooks: HookBus | None = None,
    ) -> None:
        self.hooks = hooks if hooks is not None else HookBus()
        self.engine = GestureEngine()
        self.poses = PoseRecognizer()
        self.router = AbilityRouter(self.hooks, abilities)

    def on(self, event: str, fn: Callable[..., None]) -> Callable[..., None]:
        """Subscribe `fn` to `event`. Returns `fn` so it can be used as a decorator."""
        self.hooks.on(event, fn)
        return fn

    def off(self, event: str, fn: Callable[..., None]) -> None:
        """Unsubscribe a previously-registered callback."""
        self.hooks.off(event, fn)

    def update(self, frame: FrameState) -> PipelineResult:
        """Run one frame through engine → poses → router and return the result."""
        signals = self.engine.update(frame)
        matches = self.poses.classify(frame)
        ability = self.router.update(frame, signals, matches)
        return PipelineResult(
            frame=frame,
            signals=signals,
            matches=list(matches),
            ability=ability,
        )

    @property
    def ability(self) -> AbilityState:
        """The router's live ability state (same object `update` returns)."""
        return self.router.state

    @property
    def signals(self) -> GestureSignals:
        """The engine's live signal object (reused and mutated each frame)."""
        return self.engine.signals
