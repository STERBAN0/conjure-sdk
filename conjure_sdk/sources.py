"""Batteries-included frame source: webcam + MediaPipe → FrameState.

`WebcamSource` opens the camera and the MediaPipe trackers and yields
fully-populated `FrameState` objects ready for `GesturePipeline.update()`. It
reproduces the main app's per-frame assembly — monotonic dt, mirror-corrected
hands, and face detection at a reduced cadence — without any rendering.

This tier pulls in opencv + mediapipe (via `vision/`). If you already have a
tracking source, skip it and build frames with `conjure_sdk.make_frame`.
"""

from __future__ import annotations

import time
from collections.abc import Iterator

import config
from core.state import FaceData, FrameState
from vision.camera import Camera
from vision.face_tracker import FaceTracker
from vision.hand_tracker import HandTracker

_MIN_DT_SECONDS = 1e-3


class WebcamSource:
    """Webcam → `FrameState`, with hand (and optional face) tracking.

    Use as a context manager so the camera and trackers are released:

        with WebcamSource(face=True) as source:
            for frame in source.frames():
                ...

    `face_every_n` controls how often face detection runs (every Nth frame),
    matching `config.FACE_DETECT_EVERY_N_FRAMES` so the 60 Hz budget is kept.
    """

    def __init__(
        self,
        *,
        face: bool = False,
        cam_index: int = config.CAM_INDEX,
        face_every_n: int = config.FACE_DETECT_EVERY_N_FRAMES,
    ) -> None:
        self.camera = Camera(cam_index)
        self.hands = HandTracker()
        self.face_tracker = FaceTracker() if face else None
        self._face_every_n = max(1, face_every_n)
        self._last_face: FaceData | None = None
        self._last_t = time.monotonic()
        self._frame_count = 0

    def read(self) -> FrameState | None:
        """Grab and track one frame. Returns None when no camera frame is ready.

        A `None` result is normal and transient (a webcam held by another app
        reads as empty frames rather than an error); call again.
        """
        frame_bgr = self.camera.read()
        if frame_bgr is None:
            return None

        now = time.monotonic()
        dt = max(_MIN_DT_SECONDS, now - self._last_t)
        self._last_t = now

        hands = self.hands.process(frame_bgr, now)

        self._frame_count += 1
        if (
            self.face_tracker is not None
            and self._frame_count % self._face_every_n == 0
        ):
            self._last_face = self.face_tracker.process(frame_bgr, now)

        return FrameState(
            frame_bgr=frame_bgr,
            timestamp=now,
            dt=dt,
            hands=hands,
            face=self._last_face,
        )

    def frames(self, idle_sleep: float = 0.001) -> Iterator[FrameState]:
        """Yield `FrameState` objects forever, skipping empty camera reads.

        `idle_sleep` keeps a stalled camera from busy-spinning the CPU; set it
        to 0 if you pace the loop yourself.
        """
        while True:
            frame = self.read()
            if frame is None:
                if idle_sleep:
                    time.sleep(idle_sleep)
                continue
            yield frame

    def close(self) -> None:
        self.camera.close()
        self.hands.close()
        if self.face_tracker is not None:
            self.face_tracker.close()

    def __enter__(self) -> WebcamSource:
        return self

    def __exit__(self, *exc: object) -> bool:
        self.close()
        return False
