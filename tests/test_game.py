"""Headless tests for the slingshot game: physics, levels, state machine."""
import math
import unittest

from game import Game, MAX_PULL
from levels import LEVELS, SLING_X, SLING_Y, load_level, max_score, stars_for
from physics import (GRAVITY, GROUND_Y, Body, World, collide, make_block,
                     make_bird, make_pig, resolve)


class PhysicsTest(unittest.TestCase):
    def test_gravity_accelerates_falling_body(self):
        w = World()
        b = w.add(make_bird(300, 100))
        for _ in range(60):
            w.step(1 / 60)
        self.assertGreater(b.vy, 400)
        self.assertGreater(b.y, 100)

    def test_body_lands_on_ground(self):
        w = World()
        b = w.add(make_pig(400, 100))
        for _ in range(300):
            w.step(1 / 60)
        self.assertAlmostEqual(b.y + b.radius, GROUND_Y, delta=2.0)

    def test_circle_circle_collision_separates(self):
        a, b = make_bird(100, 100), make_pig(130, 100)
        hit = collide(a, b)
        self.assertIsNotNone(hit)
        nx, ny, overlap = hit
        resolve(a, b, nx, ny, overlap)
        self.assertGreaterEqual(math.hypot(b.x - a.x, b.y - a.y),
                                a.radius + b.radius - 1e-6)

    def test_impulse_transfers_momentum(self):
        a, b = make_bird(100, 300), make_pig(135, 300)
        a.vx = 500
        nx, ny, overlap = collide(a, b)
        j = resolve(a, b, nx, ny, overlap)
        self.assertGreater(j, 0)
        self.assertGreater(b.vx, 100)
        self.assertLess(a.vx, 500)

    def test_circle_box_collision(self):
        bird = make_bird(115, 300)   # overlaps box edge at x=120
        box = make_block(140, 300, 40, 80, "wood")
        hit = collide(bird, box)
        self.assertIsNotNone(hit)
        self.assertIsNone(collide(make_bird(50, 300), box))

    def test_fast_bird_destroys_glass(self):
        w = World()
        block = w.add(make_block(400, GROUND_Y - 40, 40, 80, "glass"))
        bird = w.add(make_bird(300, GROUND_Y - 40))
        bird.vx = 900
        for _ in range(120):
            w.step(1 / 120)
        self.assertFalse(block.alive)
        self.assertIn(block, w.destroyed)
        self.assertGreaterEqual(w.score, 300)

    def test_stone_survives_weak_hit(self):
        w = World()
        block = w.add(make_block(400, GROUND_Y - 40, 40, 80, "stone"))
        bird = w.add(make_bird(340, GROUND_Y - 40))
        bird.vx = 120
        for _ in range(120):
            w.step(1 / 120)
        self.assertTrue(block.alive)

    def test_stacked_blocks_stay_stable(self):
        w = World()
        lower = w.add(make_block(600, GROUND_Y - 45, 18, 90, "stone"))
        upper = w.add(make_block(600, GROUND_Y - 90 - 45, 18, 90, "stone"))
        for _ in range(240):
            w.step(1 / 60)
        self.assertTrue(lower.alive and upper.alive)
        self.assertLess(upper.y, lower.y)
        self.assertTrue(w.settled())


class LevelsTest(unittest.TestCase):
    def test_three_levels_defined(self):
        self.assertGreaterEqual(len(LEVELS), 3)

    def test_each_level_loads_with_pigs_and_blocks(self):
        for i in range(len(LEVELS)):
            w = load_level(i)
            self.assertGreater(w.pigs_left(), 0)
            self.assertTrue(any(b.kind == "block" for b in w.bodies))

    def test_levels_increase_difficulty(self):
        counts = [load_level(i).pigs_left() for i in range(len(LEVELS))]
        self.assertEqual(counts, sorted(counts))
        self.assertLess(counts[0], counts[-1])

    def test_invalid_level_raises(self):
        with self.assertRaises(IndexError):
            load_level(99)

    def test_star_thresholds(self):
        cap = max_score(0)
        self.assertEqual(stars_for(0, 0), 0)
        self.assertEqual(stars_for(0, cap), 3)
        self.assertEqual(stars_for(0, int(cap * 0.5)), 1)

    def test_levels_start_stable(self):
        # structures must not self-destruct before any shot
        for i in range(len(LEVELS)):
            w = load_level(i)
            pigs_before = w.pigs_left()
            for _ in range(180):
                w.step(1 / 60)
            self.assertEqual(w.pigs_left(), pigs_before,
                             f"level {i} lost pigs without a shot")


class GameFlowTest(unittest.TestCase):
    def test_initial_state(self):
        g = Game()
        self.assertEqual(g.state, "ready")
        self.assertEqual(g.birds_left, 3)

    def test_aim_requires_grab_near_sling(self):
        g = Game()
        self.assertFalse(g.begin_aim(900, 300))
        self.assertTrue(g.begin_aim(SLING_X, SLING_Y))
        self.assertEqual(g.state, "aiming")

    def test_drag_clamped_to_max_pull(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 500, SLING_Y + 500)
        dist = math.hypot(g.aim_x - SLING_X, g.aim_y - SLING_Y)
        self.assertAlmostEqual(dist, MAX_PULL, delta=1e-6)

    def test_weak_release_cancels_without_losing_bird(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 2, SLING_Y)
        self.assertFalse(g.release())
        self.assertEqual(g.state, "ready")
        self.assertEqual(g.birds_left, 3)

    def test_launch_consumes_bird_and_flies(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 90, SLING_Y + 40)
        self.assertTrue(g.release())
        self.assertEqual(g.state, "flying")
        self.assertEqual(g.birds_left, 2)
        self.assertIsNotNone(g.bird)
        self.assertGreater(g.bird.vx, 0)

    def test_trajectory_preview_moves_right_and_down(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 90, SLING_Y + 30)
        pts = g.trajectory_preview()
        self.assertGreater(pts[-1][0], pts[0][0])
        self.assertGreater(pts[-1][1], pts[0][1])

    def test_turn_returns_to_ready_after_bird_settles(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 30, SLING_Y + 60)   # weak lob, hits nothing
        g.release()
        for _ in range(1200):
            g.update(1 / 60)
            if g.state != "flying":
                break
        self.assertIn(g.state, ("ready", "won", "lost"))

    def test_killing_all_pigs_wins_with_bonus(self):
        g = Game()
        base = g.score
        for b in g.world.bodies:
            if b.kind == "pig":
                b.hp = 0
        g.update(1 / 60)
        self.assertEqual(g.state, "won")
        self.assertGreaterEqual(g.score, base + 3 * g.bonus_per_bird)
        self.assertGreaterEqual(g.stars(), 1)

    def test_exhausting_birds_loses(self):
        g = Game()
        for _ in range(3):
            g.begin_aim(SLING_X, SLING_Y)
            g.drag_to(SLING_X - 25, SLING_Y + 5)   # dud shots
            g.release()
            for _ in range(1500):
                g.update(1 / 60)
                if g.state != "flying":
                    break
        self.assertEqual(g.birds_left, 0)
        self.assertEqual(g.state, "lost")

    def test_reset_and_next_level(self):
        g = Game()
        self.assertTrue(g.has_next_level())
        self.assertTrue(g.next_level())
        self.assertEqual(g.level_index, 1)
        self.assertEqual(g.state, "ready")
        g.reset(0)
        self.assertEqual(g.level_index, 0)
        self.assertEqual(g.birds_left, 3)

    def test_straight_shot_at_level1_scores(self):
        # aim slightly up-right with full pull toward the glass tower
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 100, SLING_Y + 45)
        g.release()
        for _ in range(1200):
            g.update(1 / 60)
            if g.state in ("won", "lost", "ready"):
                break
        self.assertGreater(g.score, 0)


if __name__ == "__main__":
    unittest.main()