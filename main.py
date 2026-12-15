"""Pygame rendering + input loop for the slingshot game.

Run:  python project-1/main.py
Requires: pip install pygame  (game logic itself is stdlib-only)
"""
from __future__ import annotations

import math
import sys

try:
    import pygame
except ImportError:
    print("pygame is required to play: pip install pygame")
    sys.exit(1)

from game import Game, MAX_PULL
from levels import LEVELS, SLING_X, SLING_Y
from physics import GROUND_Y, WORLD_W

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


def draw_body(surface, b, font):
    if b.kind == "block":
        color = MAT_COLOR[b.material]
        rect = pygame.Rect(int(b.x - b.w / 2), int(b.y - b.h / 2), int(b.w), int(b.h))
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, BLACK, rect, 2)
    elif b.kind == "pig":
        pos = (int(b.x), int(b.y))
        pygame.draw.circle(surface, PIG_GREEN, pos, int(b.radius))
        pygame.draw.circle(surface, BLACK, pos, int(b.radius), 2)
        pygame.draw.circle(surface, (80, 150, 60), pos, int(b.radius * 0.4))
        for dx in (-6, 6):
            pygame.draw.circle(surface, BLACK, (pos[0] + dx, pos[1]), 3)
            pygame.draw.circle(surface, WHITE, (pos[0] + dx, pos[1] - 10), 4)
            pygame.draw.circle(surface, BLACK, (pos[0] + dx, pos[1] - 10), 2)
    elif b.kind == "bird":
        pos = (int(b.x), int(b.y))
        pygame.draw.circle(surface, BIRD_RED, pos, int(b.radius))
        pygame.draw.circle(surface, BLACK, pos, int(b.radius), 2)
        pygame.draw.circle(surface, WHITE, (pos[0] + 5, pos[1] - 5), 5)
        pygame.draw.circle(surface, BLACK, (pos[0] + 6, pos[1] - 5), 2)
        pygame.draw.polygon(surface, (240, 170, 40),
                            [(pos[0] + b.radius, pos[1] - 3),
                             (pos[0] + b.radius + 10, pos[1]),
                             (pos[0] + b.radius, pos[1] + 4)])


def draw_slingshot(surface, game):
    base = (int(SLING_X), int(GROUND_Y))
    fork_l = (int(SLING_X) - 14, int(SLING_Y))
    fork_r = (int(SLING_X) + 14, int(SLING_Y))
    pygame.draw.line(surface, SLING_BROWN, base, (int(SLING_X), int(SLING_Y) + 20), 12)
    pygame.draw.line(surface, SLING_BROWN, (int(SLING_X), int(SLING_Y) + 20), fork_l, 9)
    pygame.draw.line(surface, SLING_BROWN, (int(SLING_X), int(SLING_Y) + 20), fork_r, 9)
    if game.state == "aiming":
        pouch = (int(game.aim_x), int(game.aim_y))
        pygame.draw.line(surface, (60, 40, 20), fork_l, pouch, 5)
        pygame.draw.line(surface, (60, 40, 20), fork_r, pouch, 5)
        pygame.draw.circle(surface, BIRD_RED, pouch, 18)
        pygame.draw.circle(surface, BLACK, pouch, 18, 2)
        for px, py in game.trajectory_preview():
            if py > GROUND_Y:
                break
            pygame.draw.circle(surface, WHITE, (int(px), int(py)), 3)
    elif game.state == "ready":
        pygame.draw.circle(surface, BIRD_RED, (int(SLING_X), int(SLING_Y)), 18)
        pygame.draw.circle(surface, BLACK, (int(SLING_X), int(SLING_Y)), 18, 2)


def draw_hud(surface, game, font, big):
    name = LEVELS[game.level_index]["name"]
    hud = font.render(f"Level {game.level_index + 1}: {name}   Score: {game.score}", True, BLACK)
    surface.blit(hud, (16, 12))
    for i in range(game.birds_left):
        pygame.draw.circle(surface, BIRD_RED, (40 + i * 34, H - 30), 13)
        pygame.draw.circle(surface, BLACK, (40 + i * 34, H - 30), 13, 2)
    hint = font.render("Drag the bird to aim, release to fire.  R: restart  N: next level  1-3: select", True, BLACK)
    surface.blit(hint, (16, H - 60) if game.birds_left == 0 else (150, H - 40))

    if game.state in ("won", "lost"):
        overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        surface.blit(overlay, (0, 0))
        title = "LEVEL CLEARED!" if game.state == "won" else "LEVEL FAILED"
        text = big.render(title, True, WHITE)
        surface.blit(text, text.get_rect(center=(W // 2, H // 2 - 60)))
        stars = game.stars() if game.state == "won" else 0
        star_text = big.render("* " * stars if stars else "-", True, (255, 215, 0))
        surface.blit(star_text, star_text.get_rect(center=(W // 2, H // 2)))
        msg = font.render(f"Score {game.score}   |   N: next   R: retry   1-3: level select", True, WHITE)
        surface.blit(msg, msg.get_rect(center=(W // 2, H // 2 + 60)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Slingshot Birds - project-1")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("malgungothic,arial", 22)
    big = pygame.font.SysFont("malgungothic,arial", 56, bold=True)
    game = Game()

    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 1 / 30)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.begin_aim(*event.pos)
            elif event.type == pygame.MOUSEMOTION and game.state == "aiming":
                game.drag_to(*event.pos)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                game.release()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    game.reset()
                elif event.key == pygame.K_n and game.state == "won":
                    game.next_level()
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    idx = event.key - pygame.K_1
                    if idx < len(LEVELS):
                        game.reset(idx)

        # fixed-step simulation for determinism
        game.update(dt)

        screen.fill(SKY)
        pygame.draw.rect(screen, GRASS, (0, GROUND_Y, W, 14))
        pygame.draw.rect(screen, DIRT, (0, GROUND_Y + 14, W, H - GROUND_Y - 14))
        draw_slingshot(screen, game)
        for b in game.world.bodies:
            draw_body(screen, b, font)
        draw_hud(screen, game, font, big)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()