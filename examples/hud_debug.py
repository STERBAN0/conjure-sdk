"""Hand/face detection debug overlay.

Trimmed from Conjure's `effects/hud.py` (github.com/STERBAN0/Conjure): keeps
only the raw tracking visualization (hand skeleton, face mesh, gaze vector)
and a telemetry panel of continuous tracking signals. Ability matching,
charge/cooldown state, and the on-screen controls/roster/audio overlays are
Conjure-app concerns, not SDK output, so they were dropped — this demo proves
the tracking, not the game.
"""

from __future__ import annotations

import pygame

import config
from core.state import FaceData, FrameState, GestureSignals

# Standard 21-point MediaPipe hand skeleton (wrist=0, thumb=1-4, index=5-8, ...).
_HAND_BONES: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index
    (5, 9), (9, 10), (10, 11), (11, 12),     # middle
    (9, 13), (13, 14), (14, 15), (15, 16),   # ring
    (13, 17), (17, 18), (18, 19), (19, 20),  # pinky
    (0, 17),                                  # palm base
)
_FINGER_TIP_IDX: tuple[int, ...] = (4, 8, 12, 16, 20)
_FINGER_NAMES: tuple[str, ...] = ("th", "ix", "md", "rg", "pk")
_STATE_COLORS: dict[str, tuple[int, int, int]] = {
    "ext": (120, 255, 140),   # extended → green
    "amb": (255, 220, 90),    # ambiguous (dead-zone) → yellow
    "fold": (255, 110, 110),  # folded → red
}


def _finger_state_label(value: float) -> str:
    """Match gestures.poses dead-zone classification for the debug readout."""
    if value >= config.SINGLE_FINGER_EXTENDED:
        return "ext"
    if value <= config.SINGLE_FINGER_FOLDED:
        return "fold"
    return "amb"


class HUD:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.font_small = pygame.font.SysFont("consolas", 14)
        self._fps_smoothed = 60.0

        # _debug_panel: last rendered panel + the content key that produced it,
        # so the ~6 font renders only happen when the text actually changes.
        self._debug_panel: pygame.Surface | None = None
        self._debug_panel_key: tuple | None = None

    def render_debug(
        self,
        target: pygame.Surface,
        frame: FrameState,
        signals: GestureSignals,
        fps: float,
    ) -> None:
        self._fps_smoothed = self._fps_smoothed * 0.9 + fps * 0.1

        hand_labels = [f"{h.label}:{h.tracking_confidence:.2f}" for h in frame.hands]
        face = frame.face
        if face is not None and getattr(face, "present", False):
            face_line = (
                f"face         : eyes=L:{'SHUT' if face.left_eye_closed else 'open'} "
                f"R:{'SHUT' if face.right_eye_closed else 'open'} "
                f"closed={face.eyes_closed_duration:4.2f}s "
                f"mouth={'OPEN' if face.mouth_open else 'shut'} "
                f"gaze=({float(face.gaze[0]):+.2f},{float(face.gaze[1]):+.2f})"
            )
        else:
            face_line = "face         : (not tracked)"
        lines = [
            f"fps          : {self._fps_smoothed:5.1f}",
            f"hands        : {hand_labels}",
            f"span         : {signals.span:5.2f}    expansion: {signals.expansion:+.2f}",
            f"grip         : {signals.grip:5.2f}    motion   : {signals.motion_energy:5.2f}",
            f"rotation     : {signals.rotation:+.2f} rad/s",
            face_line,
        ]

        # Cache the panel by its content so the font renders + surface alloc
        # only happen when the text actually changes (typically once per
        # second for the fps line; everything else changes as signals move).
        panel_key = tuple(lines)
        if panel_key != self._debug_panel_key:
            rendered = [self.font_small.render(line, True, (220, 230, 255)) for line in lines]
            line_pitch = 18
            panel_w = max((s.get_width() for s in rendered), default=0) + 20
            panel_h = line_pitch * len(lines) + 16
            panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            panel.fill((0, 0, 0, 160))
            for i, surf in enumerate(rendered):
                panel.blit(surf, (10, 2 + i * line_pitch))
            self._debug_panel = panel
            self._debug_panel_key = panel_key

        if self._debug_panel is not None:
            target.blit(self._debug_panel, (10, 10))

        # Per-hand skeleton + colour-coded finger states.
        for h in frame.hands:
            self._draw_hand_debug(target, h)

        # Face mesh "mask" + eye state + gaze, the laser-eyes equivalent of the
        # hand skeleton (only present while face tracking is on).
        if face is not None and getattr(face, "present", False):
            self._draw_face_debug(target, face)

    def _draw_face_debug(self, target: pygame.Surface, face: FaceData) -> None:
        """Draw the face mesh, eye open/shut state, and gaze vector.

        Every mesh landmark is a faint dot (the "mask"), each eye is ringed
        green when open / red when shut independently (so a wink shows one of
        each, not both together), the mouth is ringed yellow when open, and an
        arrow shows the gaze direction. ``pygame.draw`` clips to the surface,
        so landmarks that fall slightly outside the frame are handled safely.
        """
        w, hgt = self.width, self.height

        # Mesh dots — the "mask".
        if face.landmarks is not None:
            mesh_color = (90, 200, 160)
            for lm in face.landmarks:
                pygame.draw.circle(
                    target, mesh_color,
                    (int(float(lm[0]) * w), int(float(lm[1]) * hgt)), 1,
                )

        # Face centre marker.
        fc = face.face_center
        pygame.draw.circle(
            target, (255, 220, 90),
            (int(float(fc[0]) * w), int(float(fc[1]) * hgt)), 3, 1,
        )

        # Eyes — each ringed by its own closed state, independent of the other.
        open_color = (120, 255, 140)
        closed_color = (255, 110, 110)
        pygame.draw.circle(
            target, closed_color if face.left_eye_closed else open_color,
            face.left_eye_px, 8, 2,
        )
        pygame.draw.circle(
            target, closed_color if face.right_eye_closed else open_color,
            face.right_eye_px, 8, 2,
        )

        # Mouth — ringed yellow when open, dim when shut.
        mouth_open_color = (255, 220, 90)
        mouth_shut_color = (110, 130, 150)
        pygame.draw.circle(
            target, mouth_open_color if face.mouth_open else mouth_shut_color,
            face.mouth_px, 10, 2,
        )

        # Gaze vector from the eye midpoint.
        mx = (face.left_eye_px[0] + face.right_eye_px[0]) // 2
        my = (face.left_eye_px[1] + face.right_eye_px[1]) // 2
        gaze = face.gaze
        ex = int(mx + float(gaze[0]) * config.HUD_DEBUG_GAZE_ARROW_PX)
        ey = int(my + float(gaze[1]) * config.HUD_DEBUG_GAZE_ARROW_PX)
        pygame.draw.line(target, (120, 220, 255), (mx, my), (ex, ey), 2)
        pygame.draw.circle(target, (120, 220, 255), (ex, ey), 4)

    def _draw_hand_debug(self, target: pygame.Surface, h) -> None:
        """Draw one hand's bone skeleton, fingertip states, and a readout.

        Fingertips and the text are colour-coded green/yellow/red for
        extended / ambiguous / folded so you can see exactly which finger the
        classifier thinks is up or down.
        """
        w, hgt = self.width, self.height
        pts = [(int(lm[0] * w), int(lm[1] * hgt)) for lm in h.landmarks]

        for a, b in _HAND_BONES:
            pygame.draw.line(target, (90, 140, 180), pts[a], pts[b], 2)
        for p in pts:
            pygame.draw.circle(target, (200, 220, 255), p, 2)
        for tip, value in zip(_FINGER_TIP_IDX, h.fingers_open, strict=False):
            state = _finger_state_label(float(value))
            pygame.draw.circle(target, _STATE_COLORS[state], pts[tip], 6)

        palm_color = (120, 220, 255) if h.label == "Right" else (255, 180, 120)
        pygame.draw.circle(target, palm_color, h.palm_px, 9, 2)

        # Finger-state readout pinned under the palm.
        cells = "  ".join(
            f"{n}:{float(v):.2f}{_finger_state_label(float(v))[0].upper()}"
            for n, v in zip(_FINGER_NAMES, h.fingers_open, strict=False)
        )
        text = f"{h.label} c={h.tracking_confidence:.2f}  {cells}"
        surf = self.font_small.render(text, True, (235, 242, 255))
        bx = max(4, min(h.palm_px[0] - surf.get_width() // 2, w - surf.get_width() - 4))
        by = min(h.palm_px[1] + 56, hgt - 22)
        bg = pygame.Surface((surf.get_width() + 8, surf.get_height() + 4), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 160))
        target.blit(bg, (bx - 4, by - 2))
        target.blit(surf, (bx, by))
