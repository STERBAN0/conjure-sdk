"""Smoke tests for the conjure_sdk facade — pure path, no webcam.

These exercise the rendering-free pipeline end to end with synthetic frames so
the SDK surface can't silently break when the engine modules change.
"""

from __future__ import annotations

import conjure_sdk
from conjure_sdk import GesturePipeline, PipelineResult, make_frame
from conjure_sdk.events import ALL_EVENTS
from core.state import PHASE_IDLE, AbilityState, GestureSignals


def test_public_surface_is_exported():
    for name in ("GesturePipeline", "WebcamSource", "make_frame", "PipelineResult"):
        assert hasattr(conjure_sdk, name), name


def test_make_frame_carries_requested_pixel_dimensions():
    frame = make_frame(hands=[], width=640, height=480, dt=1.0 / 60.0)
    # The engine reads frame_bgr.shape, so the placeholder must report the size.
    assert frame.frame_bgr.shape[:2] == (480, 640)
    assert frame.hands == []
    assert frame.face is None


def test_pipeline_update_with_no_hands_is_idle():
    pipe = GesturePipeline()
    result = pipe.update(make_frame(hands=[]))

    assert isinstance(result, PipelineResult)
    assert isinstance(result.signals, GestureSignals)
    assert isinstance(result.ability, AbilityState)
    assert result.ability.phase == PHASE_IDLE
    assert result.ability.active is False
    assert result.matches == []


def test_pipeline_runs_many_frames_without_error():
    pipe = GesturePipeline()
    result = None
    for _ in range(5):
        result = pipe.update(make_frame(hands=[]))
    assert result is not None
    assert result.ability.phase == PHASE_IDLE


def test_idle_frames_emit_no_events():
    pipe = GesturePipeline()
    fired: list[str] = []
    for event in ALL_EVENTS:
        pipe.on(event, lambda *a, _e=event, **k: fired.append(_e))

    pipe.update(make_frame(hands=[]))

    assert fired == []  # no ability starts or transitions with no hands present


def test_ability_property_tracks_router_state():
    pipe = GesturePipeline()
    result = pipe.update(make_frame(hands=[]))
    assert pipe.ability is result.ability  # live router state object
