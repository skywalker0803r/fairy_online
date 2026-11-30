import json
import random
import tempfile
import unittest
from pathlib import Path

from combat import calculate_damage, effective_attack
from entities import Player
from save_system import load_game, save_game
from world import build_map, clear_area, zone_of
from game_data import MAP_W, MAP_H


class CombatTests(unittest.TestCase):
    def test_effective_attack_applies_rally_multiplier(self):
        player = {"atk": 10, "atk_t": 8.0}
        self.assertEqual(effective_attack(player), 15.0)

    def test_damage_stays_in_expected_range(self):
        player = {"atk": 10, "atk_t": 0}
        rng = random.Random(42)
        for _ in range(100):
            dmg = calculate_damage(player, 1.8, rng)
            self.assertGreaterEqual(dmg, 18)
            self.assertLessEqual(dmg, 21)


class WorldTests(unittest.TestCase):
    def test_map_has_expected_dimensions(self):
        grid = build_map(random.Random(7))
        self.assertEqual((len(grid), len(grid[0])), (MAP_H, MAP_W))

    def test_clear_area_opens_tiles(self):
        grid = build_map(random.Random(1))
        clear_area(grid, 10, 20, 3)
        for y in range(17, 24):
            for x in range(7, 14):
                self.assertEqual(grid[y][x], 0)

    def test_zone_boundaries(self):
        self.assertEqual([zone_of(x) for x in (19, 20, 39, 40, 59)], [0, 1, 1, 2, 2])


class SaveTests(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        player = Player("人類", "戰士", "1", (1, 2, 3), (4, 5, 6), 180, 100, 100)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "slot.json"
            save_game(path, player.to_dict(), 1, 3, (336, 656))
            data = load_game(path)
            self.assertEqual(data["quest"], 1)
            self.assertEqual(data["kills"], 3)
            self.assertEqual(data["spawn"], [336, 656])
            restored = Player.from_dict(data["player"])
            self.assertEqual(restored.race, "人類")

    def test_missing_save_returns_none(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(load_game(Path(directory) / "missing.json"))


if __name__ == "__main__":
    unittest.main()
