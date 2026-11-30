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

TILE = 32
MAP_W, MAP_H = 60, 40
W, H = 960, 640

# ---------- 設定資料 ----------
ZONES = [
    ("菲洛爾王國", (96, 176, 80)),
    ("路加斯王國", (176, 160, 90)),
    ("克拉芙王國", (120, 150, 170)),
]
# 名稱, 血量, 攻擊, 顏色
MONSTERS = [
    ("史萊姆", 20, 4, (90, 200, 120)),
    ("野狼", 40, 7, (150, 150, 160)),
    ("石像怪", 70, 11, (120, 120, 140)),
]
RACES = {
    "1": dict(name="精靈", hp=80, atk=8, speed=200, color=(150, 230, 190)),
    "2": dict(name="人類", hp=100, atk=10, speed=180, color=(245, 210, 170)),
    "3": dict(name="矮人", hp=130, atk=12, speed=160, color=(210, 150, 110)),
}
# 技能欄位：name 名稱, lvl 解鎖等級, mp 消耗, cd 冷卻秒數, kind 效果種類
CLASSES = {
    "1": dict(
        name="戰士", desc="近戰・血厚", color=(210, 70, 70),
        hp_mul=1.25, atk_mul=1.0, mp=40, mp_regen=2.0, hp_up=20, atk_up=2, mp_up=4,
        skills=[
            dict(name="旋風斬", lvl=1, mp=10, cd=3.0, kind="whirl"),
            dict(name="衝鋒", lvl=3, mp=12, cd=5.0, kind="charge"),
            dict(name="戰吼", lvl=5, mp=15, cd=14.0, kind="rally"),
        ],
    ),
    "2": dict(
        name="法師", desc="遠程魔法・魔力高", color=(120, 90, 230),
        hp_mul=0.8, atk_mul=1.2, mp=60, mp_regen=4.0, hp_up=10, atk_up=3, mp_up=8,
        skills=[
            dict(name="火球術", lvl=1, mp=12, cd=2.5, kind="fireball"),
            dict(name="冰霜新星", lvl=3, mp=16, cd=6.0, kind="nova"),
            dict(name="治癒之光", lvl=5, mp=22, cd=10.0, kind="heal"),
        ],
    ),
    "3": dict(
        name="弓手", desc="遠程物理・射速快", color=(70, 170, 90),
        hp_mul=0.95, atk_mul=1.1, mp=50, mp_regen=3.0, hp_up=14, atk_up=3, mp_up=5,
        skills=[
            dict(name="三連射", lvl=1, mp=10, cd=2.5, kind="multishot"),
            dict(name="穿透箭", lvl=3, mp=12, cd=4.0, kind="pierce"),
            dict(name="迅捷", lvl=5, mp=14, cd=14.0, kind="haste"),
        ],
    ),
}
FONT_NAMES = "microsoftjhenghei,msjh,pingfangtc,heititc,notosanscjktc,notosanscjk,wenquanyi,arialunicode"


def zone_of(tx):
    return 0 if tx < 20 else 1 if tx < 40 else 2


# ---------- 地圖 ----------
def build_map(rng):
    grid = [[0] * MAP_W for _ in range(MAP_H)]
    for y in range(MAP_H):
        for x in range(MAP_W):
            if x in (0, MAP_W - 1) or y in (0, MAP_H - 1):
                grid[y][x] = 1
            else:
                r = rng.random()
                grid[y][x] = 1 if r < 0.08 else 2 if r < 0.12 else 0
    # 王國邊界的河流（留幾處橋）
    for bx in (20, 40):
        for y in range(1, MAP_H - 1):
            grid[y][bx] = 2
        for y in (8, 20, 31):
            for dy in range(-1, 2):
                grid[y + dy][bx] = 0
    return grid


def clear_area(grid, cx, cy, r):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if 0 < x < MAP_W - 1 and 0 < y < MAP_H - 1:
                grid[y][x] = 0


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

    # ---------- 繪製 ----------
    def draw_world(self):
        p = self.p
        cx = max(0, min(MAP_W * TILE - W, p["x"] - W / 2))
        cy = max(0, min(MAP_H * TILE - H, p["y"] - H / 2))
        s = self.screen
        s.fill((20, 30, 40))
        for ty in range(int(cy // TILE), int((cy + H) // TILE) + 1):
            for tx in range(int(cx // TILE), int((cx + W) // TILE) + 1):
                if not (0 <= tx < MAP_W and 0 <= ty < MAP_H):
                    continue
                t = self.grid[ty][tx]
                rx, ry = tx * TILE - cx, ty * TILE - cy
                base = ZONES[zone_of(tx)][1]
                v = (tx * 7 + ty * 13) % 3 * 6
                col = (base[0] + v, base[1] + v, base[2] + v)
                if t == 2:
                    col = (60, 120, 200 + v)
                pygame.draw.rect(s, col, (rx, ry, TILE, TILE))
                if t == 1:
                    pygame.draw.rect(s, (110, 75, 45), (rx + 13, ry + 16, 7, 14))
                    pygame.draw.circle(s, (50, 130, 60), (int(rx + 16), int(ry + 13)), 14)
        # NPC
        nx, ny = self.npc[0] - cx, self.npc[1] - cy
        pygame.draw.circle(s, (240, 200, 220), (int(nx), int(ny)), 12)
        pygame.draw.polygon(s, (170, 90, 200), [(nx - 12, ny - 8), (nx + 12, ny - 8), (nx, ny - 30)])
        t = self.small.render("村長 莉莉安" + (" ！" if self.quest == 0 else ""), True, (255, 255, 255))
        s.blit(t, (nx - t.get_width() / 2, ny - 50))
        # 怪物
        for m in self.mobs:
            mx, my = m["x"] - cx, m["y"] - cy
            if -40 < mx < W + 40 and -40 < my < H + 40:
                col = (150, 210, 255) if m["slow"] > 0 else m["color"]
                pygame.draw.ellipse(s, col, (mx - 13, my - 10, 26, 22))
                pygame.draw.circle(s, (20, 20, 20), (int(mx - 5), int(my - 3)), 2)
                pygame.draw.circle(s, (20, 20, 20), (int(mx + 5), int(my - 3)), 2)
                pygame.draw.rect(s, (60, 0, 0), (mx - 14, my - 20, 28, 4))
                pygame.draw.rect(s, (220, 40, 40), (mx - 14, my - 20, 28 * m["hp"] / m["maxhp"], 4))
        # 特效圈
        for e in self.fx:
            r = max(2, int(e[2] * (1 - e[3] / e[4])))
            pygame.draw.circle(s, e[5], (int(e[0] - cx), int(e[1] - cy)), r, 3)
        # 玩家
        px, py = p["x"] - cx, p["y"] - cy
        if p["atk_t"] > 0:
            pygame.draw.circle(s, (255, 110, 70), (int(px), int(py)), 18, 2)
        if p["haste_t"] > 0:
            pygame.draw.circle(s, (120, 220, 255), (int(px), int(py)), 18, 2)
        pygame.draw.circle(s, p["color"], (int(px), int(py)), 12)
        pygame.draw.polygon(s, p["hat"], [(px - 12, py - 6), (px + 12, py - 6), (px, py - 26)])
        pygame.draw.circle(s, (30, 30, 30), (int(px + p["fx"] * 5 - 3), int(py)), 2)
        pygame.draw.circle(s, (30, 30, 30), (int(px + p["fx"] * 5 + 4), int(py)), 2)
        if p["slash"] > 0:
            a = math.atan2(p["fy"], p["fx"])
            ex, ey = px + math.cos(a) * 40, py + math.sin(a) * 40
            pygame.draw.line(s, (255, 255, 255), (px, py), (ex, ey), 5)
            pygame.draw.circle(s, (255, 240, 160), (int(ex), int(ey)), 8, 2)
        # 投射物
        for sh in self.shots:
            sx, sy = sh["x"] - cx, sh["y"] - cy
            r = 8 if sh["aoe"] else 4
            pygame.draw.line(s, sh["col"], (sx, sy), (sx - sh["vx"] * 0.03, sy - sh["vy"] * 0.03), 3)
            pygame.draw.circle(s, sh["col"], (int(sx), int(sy)), r)
        for f in self.floats:
            t = self.font.render(f[2], True, f[3])
            s.blit(t, (f[0] - cx - t.get_width() / 2, f[1] - cy))

    def draw_hud(self):
        s, p = self.screen, self.p
        c = CLASSES[p["ck"]]
        panel = pygame.Surface((280, 112), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 150))
        s.blit(panel, (10, 10))
        s.blit(self.font.render(f"{p['race']}{p['cls']}  Lv.{p['lvl']}", True, (255, 255, 255)), (20, 14))
        pygame.draw.rect(s, (80, 20, 20), (20, 42, 260, 14))
        pygame.draw.rect(s, (220, 50, 50), (20, 42, 260 * max(0, p["hp"]) / p["maxhp"], 14))
        s.blit(self.small.render(f"HP {max(0, p['hp'])}/{p['maxhp']}", True, (255, 255, 255)), (24, 41))
        pygame.draw.rect(s, (20, 30, 80), (20, 60, 260, 12))
        pygame.draw.rect(s, (70, 120, 240), (20, 60, 260 * p["mp"] / p["maxmp"], 12))
        s.blit(self.small.render(f"MP {int(p['mp'])}/{p['maxmp']}", True, (255, 255, 255)), (24, 56))
        need = 20 * p["lvl"]
        pygame.draw.rect(s, (40, 60, 40), (20, 76, 260, 6))
        pygame.draw.rect(s, (130, 220, 110), (20, 76, 260 * p["exp"] / need, 6))
        s.blit(self.small.render(f"金幣 {p['gold']}   藥水(1) x{p['potions']}   攻擊 {int(self.eff_atk())}",
                                 True, (255, 230, 150)), (20, 88))
        # 區域與任務
        zname = ZONES[zone_of(int(p["x"] // TILE))][0]
        t = self.font.render(zname, True, (255, 255, 255))
        s.blit(t, (W - t.get_width() - 16, 12))
        if self.quest == 1:
            q = self.small.render(f"任務：擊倒史萊姆 {min(self.kills, 5)}/5" +
                                  ("（回村長處回報）" if self.kills >= 5 else ""), True, (255, 255, 160))
            s.blit(q, (W - q.get_width() - 16, 40))
        # 訊息欄
        for i, line in enumerate(self.log):
            s.blit(self.small.render(line, True, (255, 255, 255)), (14, H - 28 - (len(self.log) - 1 - i) * 20))
        # 技能列
        x0 = W - 400
        for i, sk in enumerate(c["skills"]):
            rx, ry = x0 + i * 130, H - 72
            slot = pygame.Surface((120, 56), pygame.SRCALPHA)
            locked = p["lvl"] < sk["lvl"]
            slot.fill((0, 0, 0, 170) if not locked else (40, 40, 40, 170))
            s.blit(slot, (rx, ry))
            pygame.draw.rect(s, c["color"] if not locked else (90, 90, 90), (rx, ry, 120, 56), 2)
            col = (255, 255, 255) if not locked else (150, 150, 150)
            s.blit(self.small.render(f"{i + 2}  {sk['name']}", True, col), (rx + 8, ry + 6))
            if locked:
                info = f"Lv.{sk['lvl']} 解鎖"
            elif p["cd"][i] > 0:
                info = f"冷卻 {p['cd'][i]:.1f}s"
            else:
                info = f"MP {sk['mp']}"
            icol = (150, 150, 150) if locked else (255, 120, 120) if p["cd"][i] > 0 or p["mp"] < sk["mp"] else (140, 200, 255)
            s.blit(self.small.render(info, True, icol), (rx + 8, ry + 30))
        if self.dialog:
            box = pygame.Surface((W - 120, 70), pygame.SRCALPHA)
            box.fill((20, 20, 50, 220))
            s.blit(box, (60, H - 180))
            s.blit(self.font.render(self.dialog, True, (255, 255, 255)), (76, H - 160))

    def draw_race(self):
        s = self.screen
        s.fill((30, 40, 80))
        t = self.big.render("童話風 RPG 原型", True, (255, 230, 150))
        s.blit(t, (W / 2 - t.get_width() / 2, 100))
        s.blit(self.font.render("第 1 步：選擇種族（按 1 / 2 / 3）", True, (255, 255, 255)), (W / 2 - 140, 190))
        for i, (k, r) in enumerate(RACES.items()):
            y = 250 + i * 80
            pygame.draw.circle(s, r["color"], (W // 2 - 190, y + 12), 16)
            sp = "快" if r["speed"] > 190 else "中" if r["speed"] > 170 else "慢"
            s.blit(self.font.render(f"{k}. {r['name']}   HP {r['hp']}  攻擊 {r['atk']}  速度 {sp}",
                                    True, (255, 255, 255)), (W // 2 - 150, y))

    def draw_class(self):
        s = self.screen
        s.fill((40, 30, 70))
        r = RACES[self.race_key]
        t = self.big.render("選擇職業", True, (255, 230, 150))
        s.blit(t, (W / 2 - t.get_width() / 2, 70))
        s.blit(self.font.render(f"種族：{r['name']}　（按 1 / 2 / 3 選擇職業，Backspace 返回）", True, (255, 255, 255)),
               (W / 2 - 230, 150))
        for i, (k, c) in enumerate(CLASSES.items()):
            y = 210 + i * 130
            pygame.draw.polygon(s, c["color"], [(W // 2 - 300, y + 40), (W // 2 - 260, y + 40), (W // 2 - 280, y)])
            s.blit(self.font.render(f"{k}. {c['name']}　{c['desc']}", True, (255, 255, 255)), (W // 2 - 230, y))
            names = "　".join(f"Lv.{sk['lvl']} {sk['name']}" for sk in c["skills"])
            s.blit(self.small.render(f"技能：{names}", True, (200, 220, 255)), (W // 2 - 230, y + 34))
            hp = int(r["hp"] * c["hp_mul"])
            atk = round(r["atk"] * c["atk_mul"])
            s.blit(self.small.render(f"HP {hp}　攻擊 {atk}　MP {c['mp']}", True, (255, 230, 150)), (W // 2 - 230, y + 60))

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
                        elif e.key in (pygame.K_2, pygame.K_3, pygame.K_4):
                            self.use_skill(e.key - pygame.K_2)
            if self.state == "race":
                self.draw_race()
            elif self.state == "class":
                self.draw_class()
            else:
                self.update(dt)
                self.draw_world()
                self.draw_hud()
            pygame.display.flip()


if __name__ == "__main__":
    Game().run()