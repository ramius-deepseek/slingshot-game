"""Minimal 2D rigid-body physics for the slingshot game (stdlib only).

Circle (bird/pig) and axis-aligned box (block) bodies with gravity,
impulse-based collision response, and impact damage. Runs headless so
game logic is unit-testable without pygame.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

GRAVITY = 900.0          # px/s^2
AIR_DRAG = 0.12          # velocity damping per second
GROUND_Y = 620.0
WORLD_W = 1280.0

MATERIALS = {
    "wood":  {"hp": 60.0,  "density": 0.6, "restitution": 0.2, "score": 500},
    "stone": {"hp": 160.0, "density": 1.4, "restitution": 0.1, "score": 800},
    "glass": {"hp": 25.0,  "density": 0.4, "restitution": 0.05, "score": 300},
}

PIG_HP = 40.0
PIG_SCORE = 5000
DAMAGE_SCALE = 0.09      # impulse -> hp damage
DAMAGE_THRESHOLD = 120.0  # ignore resting-contact jitter impulses


@dataclass
class Body:
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    mass: float = 1.0
    restitution: float = 0.2
    kind: str = "bird"           # bird | pig | block
    material: str | None = None
    radius: float = 0.0          # circle bodies
    w: float = 0.0               # box bodies
    h: float = 0.0
    hp: float = 100.0
    alive: bool = True
    static: bool = False
    resting: float = 0.0         # seconds spent nearly motionless
    score: int = 0

    @property
    def is_circle(self) -> bool:
        return self.radius > 0

    @property
    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)

    def inv_mass(self) -> float:
        return 0.0 if self.static else 1.0 / self.mass


def make_block(x: float, y: float, w: float, h: float, material: str) -> Body:
    m = MATERIALS[material]
    mass = max(0.5, m["density"] * w * h / 1000.0)
    return Body(x=x, y=y, w=w, h=h, kind="block", material=material,
                mass=mass, hp=m["hp"], restitution=m["restitution"],
                score=m["score"])


def make_pig(x: float, y: float, radius: float = 22.0) -> Body:
    return Body(x=x, y=y, radius=radius, kind="pig", mass=1.2,
                hp=PIG_HP, restitution=0.3, score=PIG_SCORE)


def make_bird(x: float, y: float, radius: float = 18.0) -> Body:
    return Body(x=x, y=y, radius=radius, kind="bird", mass=2.0,
                hp=1e9, restitution=0.35)


def _circle_circle(a: Body, b: Body) -> tuple[float, float, float] | None:
    dx, dy = b.x - a.x, b.y - a.y
    dist = math.hypot(dx, dy)
    overlap = a.radius + b.radius - dist
    if overlap <= 0:
        return None
    if dist < 1e-9:
        return 1.0, 0.0, overlap
    return dx / dist, dy / dist, overlap


def _circle_box(c: Body, box: Body) -> tuple[float, float, float] | None:
    """Normal points from circle toward box."""
    hw, hh = box.w / 2, box.h / 2
    cx = max(box.x - hw, min(c.x, box.x + hw))
    cy = max(box.y - hh, min(c.y, box.y + hh))
    dx, dy = cx - c.x, cy - c.y
    dist = math.hypot(dx, dy)
    if dist > c.radius:
        return None
    if dist > 1e-9:
        return dx / dist, dy / dist, c.radius - dist
    # circle center inside box: push out along shallowest axis
    ox = hw + c.radius - abs(c.x - box.x)
    oy = hh + c.radius - abs(c.y - box.y)
    if ox < oy:
        return (1.0 if box.x > c.x else -1.0), 0.0, ox
    return 0.0, (1.0 if box.y > c.y else -1.0), oy


def collide(a: Body, b: Body) -> tuple[float, float, float] | None:
    if a.is_circle and b.is_circle:
        return _circle_circle(a, b)
    if a.is_circle:
        return _circle_box(a, b)
    if b.is_circle:
        hit = _circle_box(b, a)
        if hit is None:
            return None
        nx, ny, overlap = hit
        return -nx, -ny, overlap
    # box vs box (AABB)
    ox = a.w / 2 + b.w / 2 - abs(b.x - a.x)
    oy = a.h / 2 + b.h / 2 - abs(b.y - a.y)
    if ox <= 0 or oy <= 0:
        return None
    if ox < oy:
        return (1.0 if b.x > a.x else -1.0), 0.0, ox
    return 0.0, (1.0 if b.y > a.y else -1.0), oy


def resolve(a: Body, b: Body, nx: float, ny: float, overlap: float) -> float:
    """Separate bodies and apply impulse. Returns impulse magnitude."""
    ia, ib = a.inv_mass(), b.inv_mass()
    total = ia + ib
    if total == 0:
        return 0.0
    # positional correction
    a.x -= nx * overlap * (ia / total)
    a.y -= ny * overlap * (ia / total)
    b.x += nx * overlap * (ib / total)
    b.y += ny * overlap * (ib / total)

    rvx, rvy = b.vx - a.vx, b.vy - a.vy
    vel_n = rvx * nx + rvy * ny
    if vel_n > 0:
        return 0.0
    e = min(a.restitution, b.restitution)
    j = -(1 + e) * vel_n / total
    a.vx -= j * nx * ia
    a.vy -= j * ny * ia
    b.vx += j * nx * ib
    b.vy += j * ny * ib

    # tangential friction
    tx, ty = -ny, nx
    vel_t = rvx * tx + rvy * ty
    jt = -vel_t * 0.25 / total
    a.vx -= jt * tx * ia
    a.vy -= jt * ty * ia
    b.vx += jt * tx * ib
    b.vy += jt * ty * ib
    return j


@dataclass
class World:
    bodies: list[Body] = field(default_factory=list)
    destroyed: list[Body] = field(default_factory=list)
    score: int = 0

    def add(self, body: Body) -> Body:
        self.bodies.append(body)
        return body

    def step(self, dt: float) -> None:
        for b in self.bodies:
            if not b.alive or b.static:
                continue
            b.vy += GRAVITY * dt
            drag = max(0.0, 1.0 - AIR_DRAG * dt)
            b.vx *= drag
            b.vy *= drag
            b.x += b.vx * dt
            b.y += b.vy * dt
            self._ground(b)

        for _ in range(3):  # solver iterations for stacked stability
            for i, a in enumerate(self.bodies):
                if not a.alive:
                    continue
                for b in self.bodies[i + 1:]:
                    if not b.alive:
                        continue
                    hit = collide(a, b)
                    if hit is None:
                        continue
                    nx, ny, overlap = hit
                    j = resolve(a, b, nx, ny, overlap)
                    self._damage(a, j)
                    self._damage(b, j)

        # ground pass after solving: contact impulses can push bodies
        # back into the floor, which would otherwise jitter every frame
        for b in self.bodies:
            if b.alive and not b.static:
                self._ground(b)

        # measure rest after solving so contact-canceled velocities count
        for b in self.bodies:
            if b.static:
                continue
            if b.speed < 20.0:
                b.resting += dt
            else:
                b.resting = 0.0

        dead = [b for b in self.bodies if b.hp <= 0 and b.alive]
        for b in dead:
            b.alive = False
            self.score += b.score
            self.destroyed.append(b)
        self.bodies = [b for b in self.bodies if b.alive]

    def _ground(self, b: Body) -> None:
        bottom = b.y + (b.radius if b.is_circle else b.h / 2)
        if bottom < GROUND_Y:
            return
        penetration = bottom - GROUND_Y
        b.y -= penetration
        if b.vy > 0:
            impact = b.vy * b.mass
            if impact > DAMAGE_THRESHOLD:
                self._damage(b, impact)
            b.vy = -b.vy * b.restitution
            if abs(b.vy) < 30:
                b.vy = 0.0
        b.vx *= 0.92  # ground friction

    def _damage(self, b: Body, impulse: float) -> None:
        if b.kind == "bird" or b.static or impulse <= DAMAGE_THRESHOLD:
            return
        b.hp -= impulse * DAMAGE_SCALE

    def pigs_left(self) -> int:
        return sum(1 for b in self.bodies if b.kind == "pig" and b.alive)

    def settled(self) -> bool:
        return all(b.static or b.resting > 0.6 for b in self.bodies)