"""Headless Conjure: webcam → ability events, no pygame, no rendered effects.

This is the SDK's reason to exist — the full gesture engine driving your own
output. Run it, make a pose at the webcam, and watch the lifecycle print:

    python examples/headless_events.py            # hands only
    python examples/headless_events.py --face     # also enable Laser Eyes

Requires the MediaPipe models (python scripts/download_model.py). Ctrl+C stops.
"""

from __future__ import annotations

import argparse

from conjure_sdk import PHASE_CHARGING, GesturePipeline, WebcamSource


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print Conjure ability events from the webcam, no rendering."
    )
    parser.add_argument(
        "--face", action="store_true", help="enable face tracking (Laser Eyes)"
    )
    args = parser.parse_args()

    pipe = GesturePipeline()
    pipe.on("ability_enter", lambda name, frame, signals: print(f"\n[enter]   {name}"))
    pipe.on(
        "ability_release",
        lambda name, intensity, frame: print(f"\n[release] {name}  intensity={intensity:.2f}"),
    )
    pipe.on("ability_exit", lambda name: print(f"\n[exit]    {name}"))
    pipe.on(
        "projectile_spawn",
        lambda spawn: print(f"\n[throw]   {spawn.kind}  speed={spawn.speed_px:.0f}px/s"),
    )

    print("Conjure SDK headless demo — make a pose at the webcam. Ctrl+C to quit.")
    try:
        with WebcamSource(face=args.face) as source:
            for frame in source.frames():
                ability = pipe.update(frame).ability
                if ability.phase == PHASE_CHARGING:
                    print(
                        f"\r  charging {ability.name:<14} {ability.charge * 100:5.1f}%",
                        end="",
                        flush=True,
                    )
    except KeyboardInterrupt:
        print("\nbye")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
