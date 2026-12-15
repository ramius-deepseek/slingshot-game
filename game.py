"""Headless game state machine: slingshot aiming, turns, win/lose.

Rendering lives in main.py; everything here is testable without pygame.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from levels import BIRDS_PER_LEVEL, LEVELS, SLING_X, SLING_Y, load_level, stars_for
from physics import GRAVITY, World, make_bird

MAX_PULL = 110.0         # max drag distance in px
LAUNCH_POWER = 9.0       # drag px -> launch px/s
FLIGHT_TIMEOUT = 8.0     # force next turn after this many seconds


@dataclass
class Game:
    level_index: int = 0
    world: World = field(default_factory=World)
    birds_left: int = BIRDS_PER_LEVEL
    state: str = "ready"          # ready | aiming | flying | won | lost
    bird: object | None = None
    aim_x: float = SLING_X
    aim_y: float = SLING_Y
    flight_time: float = 0.0
    bonus_per_bird: int = 10000

    def __post_init__(self):
        self.reset(self.level_index)

    def reset(self, level_index: int | None = None) -> None:
        if level_index is not None:
            self.level_index = level_index
        self.world = load_level(self.level_index)
        self.birds_left = BIRDS_PER_LEVEL
        self.state = "ready"
        self.bird = None
        self.flight_time = 0.0
        self.aim_x, self.aim_y = SLING_X, SLING_Y

    # --- aiming -------------------------------------------------------
    def begin_aim(self, x: float, y: float) -> bool:
        if self.state != "ready":
            return False
        if math.hypot(x - SLING_X, y - SLING_Y) > 80:
            return False
        self.state = "aiming"
        self.drag_to(x, y)
        return True

    def drag_to(self, x: float, y: float) -> None:
        if self.state != "aiming":
            return
        dx, dy = x - SLING_X, y - SLING_Y
        dist = math.hypot(dx, dy)
        if dist > MAX_PULL:
            dx *= MAX_PULL / dist
            dy *= MAX_PULL / dist
        self.aim_x, self.aim_y = SLING_X + dx, SLING_Y + dy

    def launch_velocity(self) -> tuple[float, float]:
        return ((SLING_X - self.aim_x) * LAUNCH_POWER,
                (SLING_Y - self.aim_y) * LAUNCH_POWER)

    def release(self) -> bool:
        if self.state != "aiming":
            return False
        vx, vy = self.launch_velocity()
        if math.hypot(vx, vy) < 60:   # too weak: cancel, keep the bird
            self.state = "ready"
            self.aim_x, self.aim_y = SLING_X, SLING_Y
            return False
        self.bird = self.world.add(make_bird(self.aim_x, self.aim_y))
        self.bird.vx, self.bird.vy = vx, vy
        self.birds_left -= 1
        self.state = "flying"
        self.flight_time = 0.0
        return True

    def trajectory_preview(self, steps: int = 24, dt: float = 0.08) -> list:
        vx, vy = self.launch_velocity()
        x, y = self.aim_x, self.aim_y
        points = []
        for _ in range(steps):
            vy += GRAVITY * dt
            x += vx * dt
            y += vy * dt
            points.append((x, y))
        return points

    # --- simulation ---------------------------------------------------
    def update(self, dt: float) -> None:
        if self.state not in ("flying", "ready", "aiming"):
            return
        self.world.step(dt)
        if self.world.pigs_left() == 0:
            self.world.score += self.bonus_per_bird * self.birds_left
            self.state = "won"
            return
        if self.state == "flying":
            self.flight_time += dt
            bird_done = self.bird is not None and self.bird.resting > 0.8
            if bird_done or self.flight_time > FLIGHT_TIMEOUT:
                if self.bird is not None:
                    self.bird.alive = False
                    self.world.bodies = [b for b in self.world.bodies if b.alive]
                    self.bird = None
                if self.birds_left > 0:
                    self.state = "ready"
                    self.aim_x, self.aim_y = SLING_X, SLING_Y
                else:
                    # give structures a moment to finish collapsing
                    if self.world.settled() or self.flight_time > FLIGHT_TIMEOUT + 4:
                        self.state = "lost"

    # --- results ------------------------------------------------------
    @property
    def score(self) -> int:
        return self.world.score

    def stars(self) -> int:
        return stars_for(self.level_index, self.score)

    def has_next_level(self) -> bool:
        return self.level_index + 1 < len(LEVELS)

    def next_level(self) -> bool:
        if not self.has_next_level():
            return False
        self.reset(self.level_index + 1)
        return True