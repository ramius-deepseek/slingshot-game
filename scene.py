"""Scene serializer: world state -> plain dict for the JS canvas component."""
from __future__ import annotations

from game import Game
from levels import LEVELS, SLING_X, SLING_Y, GROUND_Y
from physics import MATERIALS
from webui import W, H


def bodies_payload(world) -> list[dict]:
    bodies = []
    for b in world.bodies:
        if not b.alive:
            continue
        item = {"kind": b.kind, "x": round(b.x, 1), "y": round(b.y, 1)}
        if b.kind == "block":
            item.update(w=b.w, h=b.h, material=b.material,
                        hp_frac=round(b.hp / MATERIALS[b.material]["hp"], 2))
        else:
            item["radius"] = b.radius
        bodies.append(item)
    return bodies


def scene_payload(game: Game, frames: list[dict] | None = None) -> dict:
    return {
        "width": W,
        "height": H,
        "ground_y": GROUND_Y,
        "sling": {"x": SLING_X, "y": SLING_Y},
        "state": game.state,
        "aim": {"x": round(game.aim_x, 1), "y": round(game.aim_y, 1)},
        "bodies": bodies_payload(game.world),
        "score": game.score,
        "birds_left": game.birds_left,
        "pigs_left": game.world.pigs_left(),
        "level_name": LEVELS[game.level_index]["name"],
        "level_index": game.level_index,
        "stars": game.stars(),
        "frames": frames or [],
    }