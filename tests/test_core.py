import json
import random
import tempfile
import time
import unittest
from pathlib import Path

from audio import SAMPLE_RATE, synthesize_tone
from combat import calculate_damage, effective_attack
from entities import Player
from inventory import buy_item, equipment_bonus, equip_item, new_inventory, sell_item
from quests import accept_current, current_quest, new_quest_state, record_kill, turn_in_current
from multiplayer import MultiplayerClient, MultiplayerServer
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

    def test_bridges_are_walkable_tiles_over_river(self):
        grid = build_map(random.Random(7))
        self.assertEqual([grid[7][x] for x in (19, 20, 21)], [3, 3, 3])


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.player = {
            "gold": 200,
            "potions": 0,
            "inventory": new_inventory(),
            "equipment": {"weapon": None, "armor": None},
            "owns_pet": False,
        }

    def test_purchase_equip_and_stat_bonus(self):
        self.assertTrue(buy_item(self.player, "iron_sword"))
        self.assertTrue(equip_item(self.player, "iron_sword"))
        self.assertEqual(equipment_bonus(self.player, "atk"), 4)
        self.assertEqual(self.player["gold"], 120)

    def test_cannot_sell_equipped_item(self):
        self.player["inventory"]["iron_sword"] = 1
        equip_item(self.player, "iron_sword")
        self.assertFalse(sell_item(self.player, "iron_sword"))

    def test_buy_fails_without_funds(self):
        self.player["gold"] = 0
        self.assertFalse(buy_item(self.player, "pet_egg"))
        self.assertFalse(self.player["owns_pet"])

    def test_potions_stay_in_sync_between_inventory_and_legacy_counter(self):
        self.assertTrue(buy_item(self.player, "potion"))
        self.assertEqual(self.player["potions"], self.player["inventory"]["potion"])
        self.assertTrue(sell_item(self.player, "potion"))
        self.assertEqual(self.player["potions"], self.player["inventory"]["potion"])


class QuestTests(unittest.TestCase):
    def test_quest_unlocks_in_order_and_requires_turn_in(self):
        state = new_quest_state()
        quest = accept_current(state)
        self.assertEqual(quest["target"], "史萊姆")
        for _ in range(quest["count"]):
            ready = record_kill(state, "史萊姆")
        self.assertTrue(ready)
        completed = turn_in_current(state)
        self.assertEqual(completed["id"], "slime_trouble")
        self.assertEqual(current_quest(state)["target"], "野狼")
        self.assertEqual(state["progress"], 0)


class AudioTests(unittest.TestCase):
    def test_procedural_tone_contains_expected_sample_count(self):
        audio = synthesize_tone(440, 0.1)
        self.assertEqual(len(audio), int(SAMPLE_RATE * 0.1) * 2)


class MultiplayerTests(unittest.TestCase):
    def test_clients_exchange_player_presence_and_position(self):
        server = MultiplayerServer(port=0)
        _, port = server.start()
        first, second = MultiplayerClient(), MultiplayerClient()
        try:
            first.connect("127.0.0.1", port, "第一位")
            second.connect("127.0.0.1", port, "第二位")
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                first.poll()
                second.poll()
                if first.player_id and second.player_id:
                    break
                time.sleep(0.01)
            self.assertTrue(first.player_id)
            self.assertTrue(second.player_id)
            second.send_position(250, 300, (20, 40, 60), 2)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                first.poll()
                if second.player_id in first.remote_players:
                    break
                time.sleep(0.01)
            self.assertEqual(first.remote_players[second.player_id]["x"], 250)
            second.send_position(5000, 300, (20, 40, 60), 2)
            time.sleep(0.05)
            first.poll()
            self.assertEqual(first.remote_players[second.player_id]["x"], 250)
        finally:
            first.disconnect()
            second.disconnect()
            server.stop()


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
            self.assertEqual(data["player"]["inventory"], {"potion": 3})
            restored = Player.from_dict(data["player"])
            self.assertEqual(restored.race, "人類")

    def test_missing_save_returns_none(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(load_game(Path(directory) / "missing.json"))

    def test_v1_save_is_migrated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.json"
            path.write_text(json.dumps({
                "version": 1, "player": {}, "quest": 1, "kills": 2, "spawn": [1, 2],
            }), encoding="utf-8")
            loaded = load_game(path)
            self.assertEqual(loaded["version"], 2)
            self.assertIsNone(loaded["quest_state"])


if __name__ == "__main__":
    unittest.main()
