"""Tests for the mouse-drag web flow: scene payloads and shot simulation."""
import json
import unittest

from game import Game
from levels import SLING_X, SLING_Y
from scene import bodies_payload, scene_payload


def simulate_shot(game, max_frames=400):
    """Mirror of streamlit_app.simulate_shot (kept import-free of streamlit)."""
    frames = []
    for _ in range(max_frames):
        for _ in range(3):
            game.update(1 / 60)
        frames.append(bodies_payload(game.world))
        if game.state != "flying":
            break
    return frames


class ScenePayloadTest(unittest.TestCase):
    def test_payload_is_json_serializable(self):
        payload = scene_payload(Game())
        text = json.dumps(payload, ensure_ascii=False)
        self.assertIn("유리 탑", text)
        back = json.loads(text)
        self.assertEqual(back["state"], "ready")
        self.assertEqual(back["birds_left"], 3)

    def test_bodies_have_required_fields(self):
        bodies = bodies_payload(Game().world)
        kinds = {b["kind"] for b in bodies}
        self.assertEqual(kinds, {"block", "pig"})
        for b in bodies:
            if b["kind"] == "block":
                self.assertIn("material", b)
                self.assertIn("w", b)
            else:
                self.assertIn("radius", b)

    def test_dead_bodies_excluded(self):
        g = Game()
        before = len(bodies_payload(g.world))
        pig = next(b for b in g.world.bodies if b.kind == "pig")
        pig.hp = 0
        g.update(1 / 60)
        self.assertEqual(len(bodies_payload(g.world)), before - 1)

    def test_frames_attached(self):
        g = Game()
        frames = [[{"kind": "bird", "x": 1.0, "y": 2.0, "radius": 18}]]
        payload = scene_payload(g, frames=frames)
        self.assertEqual(payload["frames"], frames)


class DragShotFlowTest(unittest.TestCase):
    def _fire(self, aim_x, aim_y):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(aim_x, aim_y)
        self.assertTrue(g.release())
        return g

    def test_drag_release_scores(self):
        # equivalent of dragging down-left from the sling (35 deg, full pull)
        import math
        pull = 130
        ax = SLING_X - math.cos(math.radians(35)) * pull
        ay = SLING_Y + math.sin(math.radians(35)) * pull
        g = self._fire(ax, ay)
        frames = simulate_shot(g)
        self.assertGreater(len(frames), 5)
        self.assertIn(g.state, ("ready", "won", "lost"))
        self.assertGreater(g.score, 0)

    def test_frames_are_plain_dicts(self):
        g = self._fire(SLING_X - 100, SLING_Y + 60)
        frames = simulate_shot(g)
        json.dumps(frames)  # must not raise
        self.assertTrue(all(isinstance(f, list) for f in frames))

    def test_weak_drag_cancels_in_engine(self):
        g = Game()
        g.begin_aim(SLING_X, SLING_Y)
        g.drag_to(SLING_X - 3, SLING_Y + 2)   # < MIN_PULL
        self.assertFalse(g.release())
        self.assertEqual(g.birds_left, 3)

    def test_shot_terminates_within_cap(self):
        g = self._fire(SLING_X - 20, SLING_Y + 5)
        frames = simulate_shot(g, max_frames=400)
        self.assertLess(len(frames), 400)
        self.assertNotEqual(g.state, "flying")


if __name__ == "__main__":
    unittest.main()