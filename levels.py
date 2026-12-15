"""Level definitions for the slingshot game.

Coordinates are world pixels; GROUND_Y is the floor. Each level lists
blocks (x, y, w, h, material) and pigs (x, y). Difficulty ramps up.
"""
from __future__ import annotations

from physics import GROUND_Y, World, make_block, make_pig

SLING_X = 180.0
SLING_Y = GROUND_Y - 110.0
BIRDS_PER_LEVEL = 3

# star thresholds as fraction of theoretical max score
STAR_FRACS = (0.45, 0.65, 0.85)


def _tower(x: float, material: str, floors: int = 2) -> list:
    """Two columns + slabs, `floors` stories tall, sitting on ground."""
    parts = []
    col_w, col_h = 18.0, 90.0
    slab_w, slab_h = 130.0, 16.0
    y = GROUND_Y
    for _ in range(floors):
        parts.append((x - 50, y - col_h / 2, col_w, col_h, material))
        parts.append((x + 50, y - col_h / 2, col_w, col_h, material))
        y -= col_h
        parts.append((x, y - slab_h / 2, slab_w, slab_h, material))
        y -= slab_h
    return parts, y  # top surface y for placing pigs


LEVELS: list[dict] = []

# Level 1: single glass tower, one pig on top, one at its base
parts, top = _tower(880, "glass", floors=1)
LEVELS.append({
    "name": "유리 탑",
    "blocks": parts,
    "pigs": [(880, top - 22), (990, GROUND_Y - 22)],
})

# Level 2: wood twin towers with a stone roof, pigs sheltered between
parts_a, top_a = _tower(800, "wood", floors=2)
parts_b, top_b = _tower(1040, "wood", floors=2)
LEVELS.append({
    "name": "나무 쌍둥이 탑",
    "blocks": parts_a + parts_b + [
        (920, top_a - 8, 300.0, 16.0, "stone"),
    ],
    "pigs": [(920, GROUND_Y - 22), (800, top_a - 22), (1040, top_b - 22)],
})

# Level 3: stone outer towers, wood middle tower, four pigs.
# Towers are spaced so pigs on the roofs don't touch neighboring slabs.
outer_a, top_oa = _tower(740, "stone", floors=2)
outer_b, top_ob = _tower(1160, "stone", floors=2)
inner, top_i = _tower(950, "wood", floors=2)
LEVELS.append({
    "name": "돌 요새",
    "blocks": outer_a + outer_b + inner + [
        (950, top_i - 8, 130.0, 16.0, "glass"),
    ],
    "pigs": [(740, top_oa - 22), (1160, top_ob - 22),
             (950, GROUND_Y - 22), (950, top_i - 16 - 22)],
})


def load_level(index: int) -> World:
    if not 0 <= index < len(LEVELS):
        raise IndexError(f"level {index} out of range")
    spec = LEVELS[index]
    world = World()
    for x, y, w, h, material in spec["blocks"]:
        world.add(make_block(x, y, w, h, material))
    for x, y in spec["pigs"]:
        world.add(make_pig(x, y))
    return world


def max_score(index: int) -> int:
    spec = LEVELS[index]
    from physics import MATERIALS, PIG_SCORE
    total = sum(MATERIALS[m]["score"] for *_, m in spec["blocks"])
    return total + PIG_SCORE * len(spec["pigs"])


def stars_for(index: int, score: int) -> int:
    cap = max_score(index)
    stars = 0
    for frac in STAR_FRACS:
        if score >= cap * frac:
            stars += 1
    return stars