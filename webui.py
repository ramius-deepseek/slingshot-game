"""Pillow-based frame renderer for the web UI.

Reuses the same world coordinates and palette as the pygame version,
but renders to PIL images so no display server is needed.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from game import Game
from levels import LEVELS, SLING_X, SLING_Y
from physics import GROUND_Y

W, H = 1280, 720
SKY = (135, 206, 235)
GRASS = (94, 160, 64)
DIRT = (120, 86, 52)
WOOD = (196, 140, 72)
STONE = (150, 150, 155)
GLASS = (170, 220, 240)
BIRD_RED = (216, 50, 42)
PIG_GREEN = (110, 190, 80)
SLING_BROWN = (101, 67, 33)
WHITE = (255, 255, 255)
BLACK = (30, 30, 30)
MAT_COLOR = {"wood": WOOD, "stone": STONE, "glass": GLASS}


def aim_from_angle_power(angle_deg: float, power_frac: float):
    """Slider values -> pouch position. Angle is elevation above horizontal,
    pull direction is opposite of launch direction."""
    from game import MAX_PULL
    pull = max(0.0, min(1.0, power_frac)) * MAX_PULL
    rad = math.radians(angle_deg)
    dx = -math.cos(rad) * pull
    dy = math.sin(rad) * pull
    return SLING_X + dx, SLING_Y + dy


def draw_scene(game: Game, show_trajectory: bool = True) -> Image.Image:
    img = Image.new("RGB", (W, H), SKY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, GROUND_Y, W, GROUND_Y + 14], fill=GRASS)
    d.rectangle([0, GROUND_Y + 14, W, H], fill=DIRT)

    _draw_slingshot(d, game, show_trajectory)
    for b in game.world.bodies:
        if b.alive:
            _draw_body(d, b)
    return img


def _draw_slingshot(d: ImageDraw.ImageDraw, game: Game, show_trajectory: bool) -> None:
    sx, sy = int(SLING_X), int(SLING_Y)
    d.line([(sx, int(GROUND_Y)), (sx, sy + 20)], fill=SLING_BROWN, width=12)
    d.line([(sx, sy + 20), (sx - 14, sy)], fill=SLING_BROWN, width=9)
    d.line([(sx, sy + 20), (sx + 14, sy)], fill=SLING_BROWN, width=9)

    if game.state == "aiming":
        px, py = int(game.aim_x), int(game.aim_y)
        d.line([(sx - 14, sy), (px, py)], fill=(60, 40, 20), width=5)
        d.line([(sx + 14, sy), (px, py)], fill=(60, 40, 20), width=5)
        if show_trajectory:
            for tx, ty in game.trajectory_preview(steps=40, dt=0.06):
                if ty > GROUND_Y:
                    break
                d.ellipse([tx - 3, ty - 3, tx + 3, ty + 3], fill=WHITE)
        d.ellipse([px - 18, py - 18, px + 18, py + 18], fill=BIRD_RED, outline=BLACK, width=2)
    elif game.state == "ready":
        d.ellipse([sx - 18, sy - 18, sx + 18, sy + 18], fill=BIRD_RED, outline=BLACK, width=2)


def _draw_body(d: ImageDraw.ImageDraw, b) -> None:
    if b.kind == "block":
        color = MAT_COLOR[b.material]
        d.rectangle([b.x - b.w / 2, b.y - b.h / 2, b.x + b.w / 2, b.y + b.h / 2],
                    fill=color, outline=BLACK, width=2)
    elif b.kind == "pig":
        r = b.radius
        d.ellipse([b.x - r, b.y - r, b.x + r, b.y + r], fill=PIG_GREEN, outline=BLACK, width=2)
        d.ellipse([b.x - r * .4, b.y - r * .4, b.x + r * .4, b.y + r * .4], fill=(80, 150, 60))
        for dx in (-6, 6):
            d.ellipse([b.x + dx - 3, b.y - 3, b.x + dx + 3, b.y + 3], fill=BLACK)
            d.ellipse([b.x + dx - 4, b.y - 14, b.x + dx + 4, b.y - 6], fill=WHITE, outline=BLACK)
    elif b.kind == "bird":
        r = b.radius
        d.ellipse([b.x - r, b.y - r, b.x + r, b.y + r], fill=BIRD_RED, outline=BLACK, width=2)
        d.ellipse([b.x + 1, b.y - 10, b.x + 11, b.y], fill=WHITE)
        d.ellipse([b.x + 4, b.y - 7, b.x + 8, b.y - 3], fill=BLACK)
        d.polygon([(b.x + r, b.y - 3), (b.x + r + 10, b.y), (b.x + r, b.y + 4)],
                  fill=(240, 170, 40))