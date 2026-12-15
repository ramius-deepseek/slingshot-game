"""Tests for the web UI layer: aim mapping, Pillow rendering, shot loop."""
import math
import unittest

from PIL import Image

from game import Game, MAX_PULL
from levels import SLING_X, SLING_Y
from webui import aim_from_angle_power, draw_scene, W, H, SKY


class AimMappingTest(unittest.TestCase):
    def test_full_power_reaches_max_pull(self):
        x, y = aim_from_angle_power(45, 1.0)
        self.assertAlmostEqual(math.hypot(x - SLING_X, y - SLING_Y), MAX_PULL, delta=1e-6)

    def test_zero_power_stays_at_sling(self):
        x, y = aim_from_angle_power(45, 0.0)
        self.assertAlmostEqual(x, SLING_X)
        self.assertAlmostEqual(y, SLING_Y)

    def test_power_clamped(self):
        x, y = aim_from_angle_power(30, 5.0)
        self.assertLessEqual(math.hypot(x - SLING_X, y - SLING_Y), MAX_PULL + 1e-6)

    def test_higher_angle_pulls_lower(self):
        _, y_low = aim_from_angle_power(10, 1.0)
        _, y_high = aim_from_angle_power(70, 1.0)
        self.assertGreater(y_high, y_low)  # pouch pulled further down

    def test_mapped_aim_launches_up_right(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(*aim_from_angle_power(35, 0.75))
        vx, vy = g.launch_velocity()
        self.assertGreater(vx, 0)
        self.assertLess(vy, 0)   # upward


class RenderTest(unittest.TestCase):
    def test_scene_size_and_sky(self):
        img = draw_scene(Game())
        self.assertIsInstance(img, Image.Image)
        self.assertEqual(img.size, (W, H))
        self.assertEqual(img.getpixel((10, 10)), SKY)

    def test_aiming_scene_differs_from_ready(self):
        g = Game()
        ready = draw_scene(g).tobytes()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(*aim_from_angle_power(35, 0.75))
        aiming = draw_scene(g).tobytes()
        self.assertNotEqual(ready, aiming)

    def test_render_all_states_without_error(self):
        g = Game()
        draw_scene(g)                              # ready
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(*aim_from_angle_power(35, 0.75))
        draw_scene(g)                              # aiming
        g.release()
        for _ in range(200):
            g.update(1 / 60)
        draw_scene(g, show_trajectory=False)       # mid/post flight
        for b in g.world.bodies:
            if b.kind == "pig":
                b.hp = 0
        g.update(1 / 60)
        draw_scene(g)                              # won


class ShotLoopTest(unittest.TestCase):
    def test_web_aimed_shot_scores_on_level1(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(*aim_from_angle_power(22, 1.0))
        self.assertTrue(g.release())
        for _ in range(1200):
            g.update(1 / 60)
            if g.state in ("ready", "won", "lost"):
                break
        self.assertGreater(g.score, 0)

    def test_animation_loop_terminates(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(*aim_from_angle_power(60, 0.3))   # weak lob
        g.release()
        frames = 0
        for _ in range(400):                        # same cap as the app
            for _ in range(3):
                g.update(1 / 60)
            frames += 1
            if g.state != "flying":
                break
        self.assertLess(frames, 400)
        self.assertIn(g.state, ("ready", "won", "lost"))


if __name__ == "__main__":
    unittest.main()