"""Event names emitted by the ability router onto the HookBus.

These are the SDK's event interface: subscribe with ``pipeline.on(name, fn)``.
Payloads (positional args passed to your callback):

    ability_enter   (name: str, frame: FrameState, signals: GestureSignals)
    ability_charge  (name: str, charge: float, frame: FrameState, signals: GestureSignals)
    ability_active  (name: str, frame: FrameState, signals: GestureSignals)
    ability_release (name: str, intensity: float, frame: FrameState)
    ability_exit    (name: str)
    projectile_spawn(spawn: ProjectileSpawn)

`charge` and `intensity` are 0..1. `name` is the ability id (e.g. "chidori").
The reference renderer (effects/) subscribes to exactly these.
"""

from __future__ import annotations

ABILITY_ENTER = "ability_enter"
ABILITY_CHARGE = "ability_charge"
ABILITY_ACTIVE = "ability_active"
ABILITY_RELEASE = "ability_release"
ABILITY_EXIT = "ability_exit"
PROJECTILE_SPAWN = "projectile_spawn"

# Every event the router can emit. Useful for bulk subscription / logging.
ALL_EVENTS: tuple[str, ...] = (
    ABILITY_ENTER,
    ABILITY_CHARGE,
    ABILITY_ACTIVE,
    ABILITY_RELEASE,
    ABILITY_EXIT,
    PROJECTILE_SPAWN,
)
