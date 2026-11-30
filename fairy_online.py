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


class Game:
    def __init__(self):
        pygame.init()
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
        clear_area(self.grid, 10, 20, 3)
        clear_area(self.grid, 13, 20, 2)
        self.save_path = default_save_dir() / "slot1.json"
        self.zone_of = zone_of

    def save(self):
        save_game(self.save_path, self.p, self.quest, self.kills, self.spawn)
        self.say(f"遊戲已儲存：{self.save_path}")

    def load(self):
        data = load_game(self.save_path)
        if data is None:
            self.say("找不到存檔。")
            return
        try:
            restored = Player.from_dict(data["player"])
        except (KeyError, TypeError, ValueError) as exc:
            self.say(f"讀取存檔失敗：{exc}")
            return
        self.p = restored.to_dict()
        self.quest = data["quest"]
        self.kills = data["kills"]
        self.spawn = tuple(data["spawn"])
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
        )
        self.quest = 0  # 0 未接 1 進行中 2 完成
        self.kills = 0
        self.log = [f"你是{r['name']}{c['name']}！按 2/3/4 施放技能，按 E 與村長對話。"]
        self.dialog = None
        self.floats = []
        self.fx = []
        self.shots = []
        self.mobs = []
        for _ in range(35):
            self.spawn_mob()
        self.state = "play"

    def walkable_tile(self, tx, ty):
        return 0 <= tx < MAP_W and 0 <= ty < MAP_H and self.grid[ty][tx] == 0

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
        if math.hypot(self.p["x"] - self.npc[0], self.p["y"] - self.npc[1]) > 70:
            return
        if self.quest == 0:
            self.dialog = "村長莉莉安：「旅人，村外的史萊姆越來越多了，請幫我擊倒 5 隻吧！」（已接受任務）"
            self.quest, self.kills = 1, 0
        elif self.quest == 1:
            if self.kills >= 5:
                self.dialog = "村長莉莉安：「太感謝你了！這是謝禮：100 金幣、3 瓶藥水與經驗值。」"
                self.quest = 2
                self.p["gold"] += 100
                self.p["potions"] += 3
                self.gain_exp(40)
            else:
                self.dialog = f"村長莉莉安：「還差 {5 - self.kills} 隻史萊姆，加油！」"
        else:
            self.dialog = "村長莉莉安：「願童話的光芒指引你前往路加斯與克拉芙。」"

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
        return self.p["atk"] * (1.5 if self.p["atk_t"] > 0 else 1.0)

    def calc(self, mult=1.0):
        return int(self.eff_atk() * mult) + self.rng.randint(0, 3)

    def hurt_mob(self, m, dmg, slow=0.0):
        if m not in self.mobs:
            return
        m["hp"] -= dmg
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
            if m["name"] == "史萊姆" and self.quest == 1:
                self.kills += 1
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
        if p["potions"] > 0 and p["hp"] < p["maxhp"]:
            p["potions"] -= 1
            p["hp"] = min(p["maxhp"], p["hp"] + 40)
            self.say("使用了治療藥水，回復 40 HP。")

    # ---------- 更新 ----------
    def update(self, dt):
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
                        dmg = max(1, m["atk"] + self.rng.randint(-1, 2))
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

    def draw_hud(self):
        render_hud(self)

    # ---------- 主迴圈 ----------
    def run(self):
        while True:
            dt = min(self.clock.tick(60) / 1000, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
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
                        if e.key == pygame.K_e:
                            self.talk()
                        elif e.key == pygame.K_1:
                            self.use_potion()
                        elif e.key == pygame.K_F5:
                            self.save()
                        elif e.key == pygame.K_F9:
                            self.load()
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
            pygame.display.flip()


if __name__ == "__main__":
    Game().run()