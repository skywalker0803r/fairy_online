"""
童話風 2D RPG 原型 v2（致敬《童話 Online》）— 新增職業與技能
執行：python fairy_online.py

操作：
  方向鍵 / WASD  移動
  空白鍵         普通攻擊（可按住連續攻擊）
  2 / 3 / 4      施放技能（等級到了才會解鎖）
  1              使用治療藥水
  E              與 NPC 對話
  ESC            離開
"""
import math
import random
import sys

import pygame
from entities import Player
from game_data import (
    TILE, MAP_W, MAP_H, W, H, ZONES, MONSTERS, RACES, CLASSES, FONT_NAMES,
)
from save_system import default_save_dir, load_game, save_game
from world import zone_of, build_map, clear_area
from renderer import (
    draw_world as render_world,
    draw_race as render_race,
    draw_class as render_class,
    draw_hud as render_hud,
)
from inventory import (
    ITEMS, add_item, buy_item, equip_item, equipment_bonus, new_inventory,
    remove_item, sell_item,
)
from quests import (
    QUESTS, accept_current, current_quest, new_quest_state,
    record_kill, turn_in_current,
)
from audio import ProceduralAudio
from multiplayer import MultiplayerClient


class Game:
    def __init__(self, server_address=None):
        pygame.init()
        self.audio = ProceduralAudio()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("童話風 RPG 原型")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(FONT_NAMES, 20)
        self.big = pygame.font.SysFont(FONT_NAMES, 44, bold=True)
        self.small = pygame.font.SysFont(FONT_NAMES, 16)
        self.state = "race"
        self.race_key = None
        self.rng = random.Random(7)
        self.grid = build_map(self.rng)
        self.spawn = (10 * TILE + 16, 20 * TILE + 16)
        self.npc = (13 * TILE + 16, 20 * TILE + 16)
        self.merchant = (17 * TILE + 16, 15 * TILE + 16)
        clear_area(self.grid, 10, 20, 3)
        clear_area(self.grid, 13, 20, 2)
        clear_area(self.grid, 17, 15, 1)
        self.save_path = default_save_dir() / "slot1.json"
        self.server_address = server_address
        self.multiplayer = MultiplayerClient()
        self.remote_players = {}
        self.network_tick = 0.0

    def save(self):
        save_game(
            self.save_path, self.p, self.quest, self.kills, self.spawn,
            self.quest_state,
        )
        self.say(f"遊戲已儲存：{self.save_path}")

    def load(self):
        try:
            data = load_game(self.save_path)
        except (OSError, ValueError) as exc:
            self.say(f"存檔讀取失敗：{exc}")
            return
        if data is None:
            self.say("找不到存檔。")
            return
        try:
            player_data = data["player"]
            restored = Player.from_dict(data["player"])
            quest = int(data["quest"])
            kills = int(data["kills"])
            if quest not in (0, 1, 2) or kills < 0:
                raise ValueError("任務資料格式錯誤")
            spawn_data = data["spawn"]
            if not isinstance(spawn_data, list) or len(spawn_data) != 2:
                raise ValueError("出生點資料格式錯誤")
            spawn = tuple(float(value) for value in spawn_data)
            if not all(math.isfinite(value) for value in spawn):
                raise ValueError("出生點資料格式錯誤")
            inventory = player_data.get("inventory", new_inventory())
            equipment = player_data.get("equipment", {"weapon": None, "armor": None})
            if not isinstance(inventory, dict) or any(
                item_id not in ITEMS or type(quantity) is not int or quantity < 0
                for item_id, quantity in inventory.items()
            ):
                raise ValueError("背包資料格式錯誤")
            if not isinstance(equipment, dict) or set(equipment) - {"weapon", "armor"} or any(
                equipment.get(slot) is not None
                and (equipment[slot] not in ITEMS or ITEMS[equipment[slot]]["kind"] != slot)
                for slot in ("weapon", "armor")
            ):
                raise ValueError("裝備資料格式錯誤")
            owns_pet = player_data.get("owns_pet", False)
            pet_active = player_data.get("pet_active", False)
            if type(owns_pet) is not bool or type(pet_active) is not bool or pet_active and not owns_pet:
                raise ValueError("寵物資料格式錯誤")
            quest_state = data.get("quest_state")
            if quest_state is not None:
                required = {"index", "progress", "active", "complete"}
                if (
                    not required.issubset(quest_state)
                    or type(quest_state["index"]) is not int
                    or not 0 <= quest_state["index"] <= len(QUESTS)
                    or type(quest_state["progress"]) is not int
                    or quest_state["progress"] < 0
                    or type(quest_state["active"]) is not bool
                    or type(quest_state["complete"]) is not bool
                    or quest_state["complete"] != (quest_state["index"] == len(QUESTS))
                    or (quest_state["active"] and quest_state["complete"])
                    or (quest_state["active"] and quest_state["progress"] > QUESTS[quest_state["index"]]["count"])
                    or (not quest_state["active"] and quest_state["progress"] != 0)
                ):
                    raise ValueError("任務進度資料格式錯誤")
            else:
                quest_state = new_quest_state()
                if quest == 1:
                    quest_state.update(active=True, progress=kills)
                elif quest == 2:
                    quest_state.update(index=1)
        except (KeyError, TypeError, ValueError) as exc:
            self.say(f"讀取存檔失敗：{exc}")
            return
        self.p = restored.to_dict()
        self.quest = quest
        self.kills = kills
        self.quest_state = quest_state
        self.spawn = spawn
        if "inventory" not in player_data:
            if self.p["potions"] > 0:
                inventory["potion"] = self.p["potions"]
            else:
                inventory.pop("potion", None)
        self.p["inventory"] = inventory
        self.p["equipment"] = equipment
        self.p.setdefault("owns_pet", False)
        self.p.setdefault("pet_active", False)
        self.p["potions"] = self.p["inventory"].get("potion", 0)
        self.pet_pos = [self.p["x"] - 32, self.p["y"] - 24]
        self.dialog = None
        self.state = "play"
        self.say("存檔讀取完成。")

    # ---------- 開始遊戲 ----------
    def start(self, race_key, class_key):
        r, c = RACES[race_key], CLASSES[class_key]
        hp = int(r["hp"] * c["hp_mul"])
        self.p = dict(
            race=r["name"], cls=c["name"], ck=class_key, color=r["color"], hat=c["color"],
            speed=r["speed"], x=self.spawn[0], y=self.spawn[1], fx=1, fy=0,
            lvl=1, exp=0, hp=hp, maxhp=hp, atk=round(r["atk"] * c["atk_mul"]),
            mp=c["mp"], maxmp=c["mp"], gold=0, potions=3,
            atk_cd=0.0, slash=0.0, cd=[0.0, 0.0, 0.0], atk_t=0.0, haste_t=0.0,
            inventory=new_inventory(), equipment={"weapon": None, "armor": None},
            owns_pet=False, pet_active=False,
        )
        self.quest = 0  # 0 未接 1 進行中 2 完成
        self.kills = 0
        self.quest_state = new_quest_state()
        self.log = [f"你是{r['name']}{c['name']}！按 2/3/4 施放技能，按 E 與村長對話。"]
        if self.audio.error:
            self.log.append(f"音效裝置不可用：{self.audio.error}")
        self.dialog = None
        self.floats = []
        self.fx = []
        self.shots = []
        self.mobs = []
        self.shop_open = False
        self.inventory_open = False
        self.sell_mode = False
        self.pet_attack_cd = 0.0
        self.pet_pos = [self.p["x"] - 32, self.p["y"] - 24]
        self.remote_players = {}
        for _ in range(35):
            self.spawn_mob()
        self.state = "play"
        if self.server_address:
            self.toggle_online()

    def walkable_tile(self, tx, ty):
        return 0 <= tx < MAP_W and 0 <= ty < MAP_H and self.grid[ty][tx] in (0, 3)

    def blocked(self, x, y, r=10):
        for dx, dy in ((-r, -r), (r, -r), (-r, r), (r, r)):
            if not self.walkable_tile(int((x + dx) // TILE), int((y + dy) // TILE)):
                return True
        return False

    def spawn_mob(self):
        for _ in range(200):
            tx, ty = self.rng.randint(1, MAP_W - 2), self.rng.randint(1, MAP_H - 2)
            if not self.walkable_tile(tx, ty):
                continue
            x, y = tx * TILE + 16, ty * TILE + 16
            if math.hypot(x - self.spawn[0], y - self.spawn[1]) < 200:
                continue
            z = zone_of(tx)
            name, hp, atk, col = MONSTERS[z]
            self.mobs.append(dict(x=x, y=y, hp=hp, maxhp=hp, atk=atk, name=name, color=col,
                                  zone=z, cd=0.0, wx=0.0, wy=0.0, wt=0.0, slow=0.0))
            return

    def say(self, text):
        self.log.append(text)
        self.log = self.log[-4:]

    def float_text(self, x, y, text, col):
        self.floats.append([x, y - 20, text, col, 0.8])

    # ---------- 對話 / 任務 ----------
    def talk(self):
        if math.hypot(self.p["x"] - self.merchant[0], self.p["y"] - self.merchant[1]) <= 70:
            self.shop_open = True
            self.sell_mode = False
            self.dialog = "商人：「歡迎光臨！按 1-4 購買，按 S 切換販售。」"
            return
        if math.hypot(self.p["x"] - self.npc[0], self.p["y"] - self.npc[1]) > 70:
            return
        if not self.quest_state["active"] and not self.quest_state["complete"]:
            quest = accept_current(self.quest_state)
            self.quest = 1
            self.kills = 0
            if quest["id"] == "slime_trouble":
                self.dialog = "村長莉莉安：「村外的史萊姆越來越多了，請幫我擊倒 5 隻！」"
            elif quest["id"] == "wolf_road":
                self.dialog = "莉莉安：「商道仍不安全，請清除 3 隻野狼，讓商隊能往返路加斯。」"
            else:
                self.dialog = "莉莉安：「克拉芙的石像怪守著古代遺跡，請擊倒 2 隻並找回王國的勇氣。」"
            return
        if self.quest_state["complete"]:
            self.dialog = "莉莉安：「三國商道再次安全了。童話的光芒與你同在！」"
            return
        quest = current_quest(self.quest_state)
        if self.quest_state["progress"] < quest["count"]:
            remain = quest["count"] - self.quest_state["progress"]
            self.dialog = f"莉莉安：「{quest['name']}：還需要擊倒 {remain} 隻{quest['target']}。」"
            return
        reward = turn_in_current(self.quest_state)
        self.audio.play("quest")
        self.p["gold"] += reward["reward_gold"]
        self.gain_exp(reward["reward_exp"])
        for item_id, quantity in reward["reward_items"].items():
            add_item(self.p, item_id, quantity)
        self.quest = 2 if self.quest_state["complete"] else 0
        self.kills = 0
        self.dialog = (
            f"莉莉安：「{reward['name']}完成！獲得 {reward['reward_gold']} 金幣、"
            f"{reward['reward_exp']} 經驗與補給。」"
        )

    def gain_exp(self, n):
        p = self.p
        c = CLASSES[p["ck"]]
        p["exp"] += n
        while p["exp"] >= 20 * p["lvl"]:
            p["exp"] -= 20 * p["lvl"]
            p["lvl"] += 1
            p["maxhp"] += c["hp_up"]
            p["atk"] += c["atk_up"]
            p["maxmp"] += c["mp_up"]
            p["hp"], p["mp"] = p["maxhp"], p["maxmp"]
            self.say(f"升級了！現在是 Lv.{p['lvl']}")
            for sk in c["skills"]:
                if sk["lvl"] == p["lvl"]:
                    self.say(f"解鎖新技能：{sk['name']}！")

    # ---------- 戰鬥 ----------
    def eff_atk(self):
        return (self.p["atk"] + equipment_bonus(self.p, "atk")) * (1.5 if self.p["atk_t"] > 0 else 1.0)

    def calc(self, mult=1.0):
        return int(self.eff_atk() * mult) + self.rng.randint(0, 3)

    def hurt_mob(self, m, dmg, slow=0.0):
        if m not in self.mobs:
            return
        m["hp"] -= dmg
        self.audio.play("hit")
        if slow:
            m["slow"] = slow
        self.float_text(m["x"], m["y"], str(dmg), (255, 240, 120))
        if m["hp"] <= 0:
            p = self.p
            self.mobs.remove(m)
            gold = self.rng.randint(2, 6) * (m["zone"] + 1)
            p["gold"] += gold
            self.gain_exp(m["maxhp"] // 3)
            self.say(f"擊倒 {m['name']}！獲得 {gold} 金幣。")
            record_kill(self.quest_state, m["name"])
            self.kills = self.quest_state["progress"] if self.quest_state["active"] else 0
            self.spawn_mob()

    def shoot(self, ang, dmg, speed, life, col, pierce=False, aoe=0, slow=0.0):
        p = self.p
        self.shots.append(dict(x=p["x"], y=p["y"], vx=math.cos(ang) * speed, vy=math.sin(ang) * speed,
                               dmg=dmg, life=life, col=col, pierce=pierce, aoe=aoe, slow=slow, hit=set()))

    def explode(self, x, y, r, dmg, col, slow=0.0):
        self.fx.append([x, y, r, 0.35, 0.35, col])
        for m in self.mobs[:]:
            if math.hypot(m["x"] - x, m["y"] - y) < r + 12:
                self.hurt_mob(m, dmg, slow)

    def attack(self):
        p = self.p
        if p["atk_cd"] > 0:
            return
        ang = math.atan2(p["fy"], p["fx"])
        if p["ck"] == "1":  # 戰士：近戰
            p["atk_cd"], p["slash"] = 0.4, 0.15
            for m in self.mobs[:]:
                vx, vy = m["x"] - p["x"], m["y"] - p["y"]
                d = math.hypot(vx, vy)
                if d < 56 and (d < 1 or (vx * p["fx"] + vy * p["fy"]) / d > 0.2):
                    self.hurt_mob(m, self.calc(1.0))
        elif p["ck"] == "2":  # 法師：魔法彈
            p["atk_cd"] = 0.55
            self.shoot(ang, self.calc(1.0), 420, 0.8, (130, 190, 255))
        else:  # 弓手：箭矢
            p["atk_cd"] = 0.35
            self.shoot(ang, self.calc(1.0), 560, 0.9, (235, 215, 150))

    def use_skill(self, i):
        p = self.p
        sk = CLASSES[p["ck"]]["skills"][i]
        if p["lvl"] < sk["lvl"]:
            self.say(f"{sk['name']} 需要 Lv.{sk['lvl']} 才能使用。")
            return
        if p["cd"][i] > 0:
            return
        if p["mp"] < sk["mp"]:
            self.say("魔力不足！")
            return
        p["mp"] -= sk["mp"]
        p["cd"][i] = sk["cd"]
        k = sk["kind"]
        ang = math.atan2(p["fy"], p["fx"])
        if k == "whirl":
            self.fx.append([p["x"], p["y"], 90, 0.3, 0.3, (255, 200, 120)])
            for m in self.mobs[:]:
                if math.hypot(m["x"] - p["x"], m["y"] - p["y"]) < 100:
                    self.hurt_mob(m, self.calc(1.8))
        elif k == "charge":
            x, y, hit = p["x"], p["y"], set()
            for _ in range(15):
                nx, ny = x + p["fx"] * 10, y + p["fy"] * 10
                if self.blocked(nx, ny):
                    break
                x, y = nx, ny
                for m in self.mobs[:]:
                    if id(m) not in hit and math.hypot(m["x"] - x, m["y"] - y) < 34:
                        hit.add(id(m))
                        self.hurt_mob(m, self.calc(1.5))
            self.fx.append([p["x"], p["y"], 30, 0.25, 0.25, (255, 255, 255)])
            p["x"], p["y"] = x, y
        elif k == "rally":
            p["atk_t"] = 8.0
            self.fx.append([p["x"], p["y"], 60, 0.5, 0.5, (255, 120, 80)])
            self.say("戰吼！攻擊力提升 8 秒。")
        elif k == "fireball":
            self.shoot(ang, self.calc(2.2), 360, 0.9, (255, 140, 40), aoe=70)
        elif k == "nova":
            self.explode(p["x"], p["y"], 110, self.calc(1.2), (140, 220, 255), slow=3.0)
        elif k == "heal":
            heal = int(p["maxhp"] * 0.4)
            p["hp"] = min(p["maxhp"], p["hp"] + heal)
            self.float_text(p["x"], p["y"], f"+{heal}", (120, 255, 140))
            self.fx.append([p["x"], p["y"], 60, 0.5, 0.5, (140, 255, 170)])
        elif k == "multishot":
            for off in (-0.25, 0.0, 0.25):
                self.shoot(ang + off, self.calc(0.9), 560, 0.9, (235, 215, 150))
        elif k == "pierce":
            self.shoot(ang, self.calc(2.0), 640, 1.0, (255, 255, 200), pierce=True)
        elif k == "haste":
            p["haste_t"] = 8.0
            self.fx.append([p["x"], p["y"], 60, 0.5, 0.5, (120, 220, 255)])
            self.say("迅捷！移動速度提升 8 秒。")

    def use_potion(self):
        p = self.p
        if p["inventory"].get("potion", 0) > 0 and p["hp"] < p["maxhp"]:
            remove_item(p, "potion")
            p["hp"] = min(p["maxhp"], p["hp"] + 40)
            self.say("使用了治療藥水，回復 40 HP。")

    def toggle_pet(self):
        if not self.p.get("owns_pet"):
            self.say("你還沒有寵物，村莊商人有販售森林精靈蛋。")
            return
        self.p["pet_active"] = not self.p.get("pet_active", False)
        self.audio.play("pet")
        self.say("森林精靈跟上來了。" if self.p["pet_active"] else "森林精靈回到精靈森林休息。")

    def toggle_online(self):
        if self.multiplayer.connected:
            self.multiplayer.disconnect()
            self.remote_players = {}
            self.say("已離開多人連線。")
            return
        host, port = self.server_address or ("127.0.0.1", 8765)
        name = f"{self.p['race']}{self.p['cls']}"
        try:
            self.multiplayer.connect(host, port, name)
        except OSError as exc:
            self.say(f"連線失敗：{exc}")
            return
        self.say(f"已連線至 {host}:{port}。")

    def update_network(self, dt):
        for event in self.multiplayer.poll():
            if event["type"] == "error":
                self.say(f"多人連線錯誤：{event['message']}")
            elif event["type"] == "disconnected" and not self.multiplayer.connected:
                self.remote_players = {}
                self.say("多人伺服器已中斷連線。")
        self.remote_players = self.multiplayer.remote_players
        if not self.multiplayer.connected:
            return
        self.network_tick -= dt
        if self.network_tick <= 0:
            self.network_tick = 0.1
            self.multiplayer.send_position(
                self.p["x"], self.p["y"], self.p["color"], self.p["lvl"],
            )

    def buy_from_shop(self, index):
        item_ids = ("potion", "iron_sword", "leather_armor", "pet_egg")
        if not 0 <= index < len(item_ids):
            return
        item_id = item_ids[index]
        if buy_item(self.p, item_id):
            self.audio.play("buy")
            self.say(f"購買了{ITEMS[item_id]['name']}。")
        elif item_id == "pet_egg" and self.p.get("owns_pet"):
            self.say("你已經有森林精靈了。")
        else:
            self.say("金幣不足。")

    def sell_from_shop(self):
        for item_id, quantity in sorted(self.p.get("inventory", {}).items()):
            if quantity > 0 and sell_item(self.p, item_id):
                self.say(f"售出{ITEMS[item_id]['name']}，獲得 {ITEMS[item_id]['sell']} 金幣。")
                return
        self.say("沒有可販售的道具。")

    def handle_panel_key(self, key):
        if self.shop_open:
            if key == pygame.K_e or key == pygame.K_ESCAPE:
                self.shop_open = False
                self.dialog = None
            elif key == pygame.K_s:
                self.sell_mode = not self.sell_mode
                self.say("販售模式已開啟。" if self.sell_mode else "購買模式已開啟。")
            elif self.sell_mode and key in (pygame.K_1, pygame.K_RETURN):
                self.sell_from_shop()
            elif not self.sell_mode and pygame.K_1 <= key <= pygame.K_4:
                self.buy_from_shop(key - pygame.K_1)
            return True
        if self.inventory_open:
            if key in (pygame.K_i, pygame.K_ESCAPE):
                self.inventory_open = False
            elif key == pygame.K_q:
                self.use_potion()
            elif key == pygame.K_z and self.p["inventory"].get("iron_sword", 0):
                if equip_item(self.p, "iron_sword"):
                    self.say("裝備了鐵劍，攻擊力提升。")
            elif key == pygame.K_x and self.p["inventory"].get("leather_armor", 0):
                if equip_item(self.p, "leather_armor"):
                    self.say("裝備了皮甲，受到的傷害降低。")
            return True
        if key == pygame.K_i:
            self.inventory_open = True
            return True
        return False

    # ---------- 更新 ----------
    def update(self, dt):
        self.update_network(dt)
        if self.shop_open or self.inventory_open:
            return
        p = self.p
        c = CLASSES[p["ck"]]
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        if dx or dy:
            n = math.hypot(dx, dy)
            p["fx"], p["fy"] = dx / n, dy / n
            self.dialog = None
            spd = p["speed"] * (1.5 if p["haste_t"] > 0 else 1.0)
            nx = p["x"] + p["fx"] * spd * dt
            if not self.blocked(nx, p["y"]):
                p["x"] = nx
            ny = p["y"] + p["fy"] * spd * dt
            if not self.blocked(p["x"], ny):
                p["y"] = ny
        if keys[pygame.K_SPACE]:
            self.attack()

        for k in ("atk_cd", "slash", "atk_t", "haste_t"):
            p[k] = max(0.0, p[k] - dt)
        p["cd"] = [max(0.0, t - dt) for t in p["cd"]]
        p["mp"] = min(p["maxmp"], p["mp"] + c["mp_regen"] * dt)

        # 怪物
        for m in self.mobs:
            d = math.hypot(p["x"] - m["x"], p["y"] - m["y"])
            m["cd"] = max(0.0, m["cd"] - dt)
            m["slow"] = max(0.0, m["slow"] - dt)
            sp = (70 + 15 * m["zone"]) * (0.4 if m["slow"] > 0 else 1.0)
            if d < 160:
                vx, vy = (p["x"] - m["x"]) / max(d, 1), (p["y"] - m["y"]) / max(d, 1)
                if d < 28:
                    vx = vy = 0
                    if m["cd"] <= 0:
                        m["cd"] = 1.0
                        dmg = max(1, m["atk"] + self.rng.randint(-1, 2) - equipment_bonus(p, "def"))
                        p["hp"] -= dmg
                        self.float_text(p["x"], p["y"], f"-{dmg}", (255, 90, 90))
            else:
                m["wt"] -= dt
                if m["wt"] <= 0:
                    m["wt"] = self.rng.uniform(1, 3)
                    a = self.rng.uniform(0, math.tau)
                    m["wx"], m["wy"] = math.cos(a) * 0.5, math.sin(a) * 0.5
                vx, vy = m["wx"], m["wy"]
            nx, ny = m["x"] + vx * sp * dt, m["y"] + vy * sp * dt
            # 怪物不會離開自己的王國
            if not self.blocked(nx, m["y"], 9) and zone_of(int(nx // TILE)) == m["zone"]:
                m["x"] = nx
            if not self.blocked(m["x"], ny, 9):
                m["y"] = ny

        if p.get("pet_active"):
            self.pet_attack_cd = max(0.0, self.pet_attack_cd - dt)
            target_x, target_y = p["x"] - p["fx"] * 28, p["y"] - p["fy"] * 28
            pet_dx, pet_dy = target_x - self.pet_pos[0], target_y - self.pet_pos[1]
            pet_distance = math.hypot(pet_dx, pet_dy)
            if pet_distance > 8:
                step = min(150 * dt, pet_distance)
                next_x = self.pet_pos[0] + pet_dx / pet_distance * step
                next_y = self.pet_pos[1] + pet_dy / pet_distance * step
                if not self.blocked(next_x, self.pet_pos[1], 6):
                    self.pet_pos[0] = next_x
                if not self.blocked(self.pet_pos[0], next_y, 6):
                    self.pet_pos[1] = next_y
            nearby = min(
                self.mobs,
                key=lambda mob: math.hypot(mob["x"] - self.pet_pos[0], mob["y"] - self.pet_pos[1]),
                default=None,
            )
            if nearby and self.pet_attack_cd <= 0 and math.hypot(
                nearby["x"] - self.pet_pos[0], nearby["y"] - self.pet_pos[1]
            ) < 62:
                self.pet_attack_cd = 1.8
                self.hurt_mob(nearby, 3)

        # 投射物
        for s in self.shots[:]:
            s["x"] += s["vx"] * dt
            s["y"] += s["vy"] * dt
            s["life"] -= dt
            gone = False
            if s["life"] <= 0 or self.blocked(s["x"], s["y"], 2):
                if s["aoe"]:
                    self.explode(s["x"], s["y"], s["aoe"], s["dmg"], s["col"], s["slow"])
                gone = True
            else:
                for m in self.mobs[:]:
                    if id(m) in s["hit"] or math.hypot(m["x"] - s["x"], m["y"] - s["y"]) > 18:
                        continue
                    if s["aoe"]:
                        self.explode(s["x"], s["y"], s["aoe"], s["dmg"], s["col"], s["slow"])
                        gone = True
                        break
                    self.hurt_mob(m, s["dmg"], s["slow"])
                    s["hit"].add(id(m))
                    if not s["pierce"]:
                        gone = True
                        break
            if gone:
                self.shots.remove(s)

        if p["hp"] <= 0:
            p["hp"], p["mp"] = p["maxhp"], p["maxmp"]
            p["x"], p["y"] = self.spawn
            p["gold"] //= 2
            self.say("你倒下了…在出生點復活，損失一半金幣。")

        for f in self.floats:
            f[1] -= 30 * dt
            f[4] -= dt
        self.floats = [f for f in self.floats if f[4] > 0]
        for e in self.fx:
            e[3] -= dt
        self.fx = [e for e in self.fx if e[3] > 0]

    # ---------- 主迴圈 ----------
    def run(self):
        while True:
            dt = min(self.clock.tick(60) / 1000, 0.05)
            for e in pygame.event.get():
                escape_closes_panel = (
                    e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE
                    and self.state == "play" and (self.shop_open or self.inventory_open)
                )
                if e.type == pygame.QUIT or (
                    e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and not escape_closes_panel
                ):
                    self.multiplayer.disconnect()
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN:
                    if self.state == "race" and e.unicode in RACES:
                        self.race_key, self.state = e.unicode, "class"
                    elif self.state == "class":
                        if e.unicode in CLASSES:
                            self.start(self.race_key, e.unicode)
                        elif e.key == pygame.K_BACKSPACE:
                            self.state = "race"
                    elif self.state == "play":
                        if self.handle_panel_key(e.key):
                            continue
                        if e.key == pygame.K_e:
                            self.talk()
                        elif e.key == pygame.K_1:
                            self.use_potion()
                        elif e.key == pygame.K_F5:
                            self.save()
                        elif e.key == pygame.K_F9:
                            self.load()
                        elif e.key == pygame.K_p:
                            self.toggle_pet()
                        elif e.key == pygame.K_m:
                            enabled = self.audio.toggle()
                            self.say("音效已開啟。" if enabled else "音效已關閉。")
                        elif e.key == pygame.K_F2:
                            self.toggle_online()
                        elif e.key in (pygame.K_2, pygame.K_3, pygame.K_4):
                            self.use_skill(e.key - pygame.K_2)
            if self.state == "race":
                render_race(self.screen, self.font, self.big, RACES)
            elif self.state == "class":
                render_class(
                    self.screen, self.font, self.big, self.small,
                    self.race_key, RACES, CLASSES,
                )
            else:
                self.update(dt)
                render_world(self)
                render_hud(self)
            pygame.display.flip()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="童話風單機 / 多人 RPG 原型")
    parser.add_argument("--server", metavar="HOST:PORT", help="啟動後連線至多人伺服器")
    args = parser.parse_args()
    server_address = None
    if args.server:
        host, separator, port_text = args.server.rpartition(":")
        if not separator or not host:
            parser.error("--server 格式必須是 HOST:PORT")
        try:
            port = int(port_text)
        except ValueError:
            parser.error("--server 的 PORT 必須是數字")
        if not 1 <= port <= 65535:
            parser.error("--server 的 PORT 必須介於 1 到 65535")
        server_address = (host, port)
    Game(server_address).run()


if __name__ == "__main__":
    main()