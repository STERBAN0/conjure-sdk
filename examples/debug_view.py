"""Live debug view: hand skeleton, face mesh, gaze vector, and a telemetry
panel of tracking signals, drawn off the standalone SDK's own output.

Draws the webcam feed with `hud_debug.py`'s overlay blitted on top (adapted
from Conjure's `effects/hud.py`, trimmed to tracking data only — no ability
banner, charge state, or app controls). The SDK itself renders nothing — this
is a demo script showing what a consumer *could* draw from the data
`GesturePipeline` and `WebcamSource` already hand back.

    python examples/debug_view.py            # hands only
    python examples/debug_view.py --face      # also draw face mesh + gaze
    python examples/debug_view.py --face --fullscreen   # fill the screen (for recording)

Needs pygame in addition to the `tracking` extra:

    pip install -e ".[tracking]"
    pip install pygame

Press Q or Esc to quit.
"""

from __future__ import annotations

import argparse

import cv2
import numpy as np
import pygame
from hud_debug import HUD

import config
from conjure_sdk import GesturePipeline, WebcamSource


def _blit_frame(screen: pygame.Surface, frame_bgr: np.ndarray, width: int, height: int) -> None:
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    if rgb.shape[1] != width or rgb.shape[0] != height:
        rgb = cv2.resize(rgb, (width, height), interpolation=cv2.INTER_LINEAR)
    rgb = np.ascontiguousarray(rgb)
    screen.blit(pygame.image.frombuffer(rgb, (width, height), "RGB"), (0, 0))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Draw the SDK's tracking output live, using Conjure's own debug HUD."
    )
    parser.add_argument("--face", action="store_true", help="enable face tracking (gaze + mesh)")
    parser.add_argument("--fullscreen", action="store_true", help="fill the screen (for recording)")
    args = parser.parse_args()

    pygame.init()
    pygame.display.set_caption("Conjure SDK - debug view")
    flags = pygame.SCALED | pygame.FULLSCREEN if args.fullscreen else 0
    screen = pygame.display.set_mode((config.WINDOW_W, config.WINDOW_H), flags)
    clock = pygame.time.Clock()

    pipe = GesturePipeline()
    hud = HUD(config.WINDOW_W, config.WINDOW_H)

    print("Conjure SDK debug view - press Q or Esc to quit.")
    with WebcamSource(face=args.face) as source:
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key in (pygame.K_q, pygame.K_ESCAPE):
                    running = False
            if not running:
                break

            frame = source.read()
            if frame is None:
                clock.tick(config.TARGET_FPS)
                continue

            result = pipe.update(frame)

            _blit_frame(screen, frame.frame_bgr, config.WINDOW_W, config.WINDOW_H)
            hud.render_debug(screen, frame, result.signals, fps=clock.get_fps())

            pygame.display.flip()
            clock.tick(config.TARGET_FPS)

    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
