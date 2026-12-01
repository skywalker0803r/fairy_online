import math
import pygame

from game_data import TILE, MAP_W, MAP_H, W, H, ZONES, CLASSES, CRAFTING_RECIPES, MATERIALS
from inventory import ITEMS, equipment_bonus
from quests import QUESTS
from world import zone_of


def draw_hero_sprite(surface, x, y, fx=1.0, fy=0.0, slash=0.0, walk_phase=0.0, scale=1.0):
    """繪製 Q 版紫髮戰士（含單邊肩甲、白胸甲、藍長褲、白色護膝與咖啡靴）。"""
    ix, iy = int(x), int(y)
    facing_left = fx < -0.1
    bob = int(math.sin(walk_phase) * 2) if walk_phase else 0
    leg_swing = int(math.sin(walk_phase) * 2) if walk_phase else 0

    base_w, base_h = 48, 54
    sprite = pygame.Surface((base_w, base_h), pygame.SRCALPHA)
    cx = 24

    # 1. 腳底陰影
    pygame.draw.ellipse(sprite, (0, 0, 0, 95), (cx - 12, 43, 24, 8))

    # 2. 藍色長褲、白色護膝與咖啡色戰靴
    # 左腳
    pygame.draw.rect(sprite, (35, 95, 175), (cx - 8, 31 + bob, 6, 10))
    pygame.draw.circle(sprite, (238, 238, 244), (cx - 5, 35 + bob), 2)
    pygame.draw.rect(sprite, (145, 105, 65), (cx - 9, 40 + bob - leg_swing, 7, 6), border_radius=2)
    pygame.draw.line(sprite, (95, 65, 40), (cx - 9, 45 + bob - leg_swing), (cx - 3, 45 + bob - leg_swing), 1)
    # 右腳
    pygame.draw.rect(sprite, (35, 95, 175), (cx + 2, 31 + bob, 6, 10))
    pygame.draw.circle(sprite, (238, 238, 244), (cx + 5, 35 + bob), 2)
    pygame.draw.rect(sprite, (145, 105, 65), (cx + 2, 40 + bob + leg_swing, 7, 6), border_radius=2)
    pygame.draw.line(sprite, (95, 65, 40), (cx + 2, 45 + bob + leg_swing), (cx + 8, 45 + bob + leg_swing), 1)

    # 3. 身體（白色胸甲 + 胸口徽章 + 紅棕腰帶）
    pygame.draw.rect(sprite, (235, 238, 242), (cx - 8, 20 + bob, 16, 10), border_radius=3)
    pygame.draw.rect(sprite, (155, 162, 175), (cx - 8, 20 + bob, 16, 10), 1, border_radius=3)
    pygame.draw.circle(sprite, (175, 125, 55), (cx, 25 + bob), 2)
    # 紅棕腰帶與腰扣
    pygame.draw.rect(sprite, (150, 65, 35), (cx - 8, 29 + bob, 16, 3))
    pygame.draw.rect(sprite, (215, 175, 85), (cx - 2, 29 + bob, 4, 3))

    # 4. 手臂、深藍護腕與手套
    # 左手（無肩甲側）
    pygame.draw.line(sprite, (240, 200, 165), (cx - 9, 22 + bob), (cx - 12, 30 + bob), 4)
    pygame.draw.rect(sprite, (25, 55, 105), (cx - 14, 28 + bob, 5, 4))
    pygame.draw.circle(sprite, (155, 120, 85), (cx - 11, 33 + bob), 2)

    # 右手 + 單側古銅色肩甲
    pygame.draw.line(sprite, (240, 200, 165), (cx + 9, 22 + bob), (cx + 12, 30 + bob), 4)
    pygame.draw.rect(sprite, (25, 55, 105), (cx + 9, 28 + bob, 5, 4))
    pygame.draw.circle(sprite, (155, 120, 85), (cx + 12, 33 + bob), 2)
    # 單側層疊古銅肩甲
    pygame.draw.ellipse(sprite, (155, 125, 85), (cx + 6, 18 + bob, 11, 8))
    pygame.draw.ellipse(sprite, (105, 80, 50), (cx + 6, 18 + bob, 11, 8), 1)
    pygame.draw.arc(sprite, (215, 190, 145), (cx + 7, 19 + bob, 9, 6), 0.2, 2.8, 1)

    # 5. 頭部（膚色臉龐 + 雙眼）
    pygame.draw.circle(sprite, (242, 202, 165), (cx, 14 + bob), 7)
    pygame.draw.circle(sprite, (40, 30, 30), (cx - 3, 15 + bob), 1)
    pygame.draw.circle(sprite, (40, 30, 30), (cx + 2, 15 + bob), 1)

    # 6. 紫色刺蝟頭（多層尖刺髮束與前額瀏海）
    hair_dark = (85, 58, 92)
    hair_main = (115, 80, 122)
    hair_light = (145, 108, 152)

    spikes = [
        [(cx - 4, 8 + bob), (cx - 16, 6 + bob), (cx - 8, 12 + bob)],
        [(cx - 3, 5 + bob), (cx - 14, 1 + bob), (cx - 6, 9 + bob)],
        [(cx + 1, 4 + bob), (cx - 7, 0 + bob), (cx - 1, 8 + bob)],
        [(cx + 4, 5 + bob), (cx + 11, 3 + bob), (cx + 6, 10 + bob)],
        [(cx + 5, 8 + bob), (cx + 13, 9 + bob), (cx + 6, 13 + bob)],
    ]
    for poly in spikes:
        pygame.draw.polygon(sprite, hair_main, poly)
        pygame.draw.polygon(sprite, hair_dark, poly, 1)

    pygame.draw.ellipse(sprite, hair_main, (cx - 9, 3 + bob, 18, 11))
    pygame.draw.polygon(sprite, hair_light, [(cx - 5, 4 + bob), (cx + 2, 3 + bob), (cx - 1, 7 + bob)])
    # 前額瀏海尖刺
    pygame.draw.polygon(sprite, hair_main, [(cx - 5, 10 + bob), (cx - 3, 15 + bob), (cx - 1, 10 + bob)])
    pygame.draw.polygon(sprite, hair_main, [(cx - 1, 10 + bob), (cx + 1, 14 + bob), (cx + 3, 10 + bob)])

    # 7. 揮砍特效
    if slash > 0:
        pygame.draw.arc(sprite, (255, 245, 180), (cx + 4, 10, 20, 28), -1.2, 1.2, 3)

    if facing_left:
        sprite = pygame.transform.flip(sprite, True, False)

    if scale != 1.0:
        sw = int(base_w * scale)
        sh = int(base_h * scale)
        sprite = pygame.transform.scale(sprite, (sw, sh))
        surface.blit(sprite, (ix - sw // 2, iy - int(32 * scale)))
    else:
        surface.blit(sprite, (ix - 24, iy - 32))


def draw_world(game):
    p = game.p
    cx = max(0, min(MAP_W * TILE - W, p["x"] - W / 2))
    cy = max(0, min(MAP_H * TILE - H, p["y"] - H / 2))
    s = game.screen
    s.fill((20, 30, 40))
    for ty in range(int(cy // TILE), int((cy + H) // TILE) + 1):
        for tx in range(int(cx // TILE), int((cx + W) // TILE) + 1):
            if not (0 <= tx < MAP_W and 0 <= ty < MAP_H):
                continue
            tile = game.grid[ty][tx]
            rx, ry = tx * TILE - cx, ty * TILE - cy
            base = ZONES[zone_of(tx)][1]
            value = (tx * 7 + ty * 13) % 3 * 6
            col = (base[0] + value, base[1] + value, base[2] + value)
            if tile == 2:
                col = (60, 120, 200 + value)
            pygame.draw.rect(s, col, (rx, ry, TILE, TILE))
            if tile == 1:
                pygame.draw.rect(s, (110, 75, 45), (rx + 13, ry + 16, 7, 14))
                pygame.draw.circle(s, (50, 130, 60), (int(rx + 16), int(ry + 13)), 14)
            elif tile == 3:
                pygame.draw.rect(s, (126, 84, 48), (rx, ry + 3, TILE, TILE - 6))
                for plank_y in range(int(ry + 7), int(ry + TILE - 5), 7):
                    pygame.draw.line(s, (78, 51, 34), (rx + 1, plank_y), (rx + TILE - 1, plank_y), 1)

    nx, ny = game.npc[0] - cx, game.npc[1] - cy
    pygame.draw.circle(s, (240, 200, 220), (int(nx), int(ny)), 12)
    pygame.draw.polygon(s, (170, 90, 200), [(nx - 12, ny - 8), (nx + 12, ny - 8), (nx, ny - 30)])
    label = game.small.render("村長 莉莉安" + (" ！" if game.quest == 0 else ""), True, (255, 255, 255))
    s.blit(label, (nx - label.get_width() / 2, ny - 50))
    mx, my = game.merchant[0] - cx, game.merchant[1] - cy
    pygame.draw.circle(s, (232, 178, 80), (int(mx), int(my)), 12)
    pygame.draw.rect(s, (100, 65, 35), (mx - 13, my - 25, 26, 10))
    merchant_label = game.small.render("商人", True, (255, 255, 255))
    s.blit(merchant_label, (mx - merchant_label.get_width() / 2, my - 46))

    for monster in game.mobs:
        mx, my = monster["x"] - cx, monster["y"] - cy
        if -40 < mx < W + 40 and -40 < my < H + 40:
            col = (150, 210, 255) if monster["slow"] > 0 else monster["color"]
            pygame.draw.ellipse(s, col, (mx - 13, my - 10, 26, 22))
            pygame.draw.circle(s, (20, 20, 20), (int(mx - 5), int(my - 3)), 2)
            pygame.draw.circle(s, (20, 20, 20), (int(mx + 5), int(my - 3)), 2)
            pygame.draw.rect(s, (60, 0, 0), (mx - 14, my - 20, 28, 4))
            pygame.draw.rect(s, (220, 40, 40), (mx - 14, my - 20, 28 * monster["hp"] / monster["maxhp"], 4))

    for effect in game.fx:
        radius = max(2, int(effect[2] * (1 - effect[3] / effect[4])))
        pygame.draw.circle(s, effect[5], (int(effect[0] - cx), int(effect[1] - cy)), radius, 3)

    px, py = p["x"] - cx, p["y"] - cy
    if p["atk_t"] > 0:
        pygame.draw.circle(s, (255, 110, 70), (int(px), int(py)), 22, 2)
    if p["haste_t"] > 0:
        pygame.draw.circle(s, (120, 220, 255), (int(px), int(py)), 22, 2)

    # 根據玩家座標產生自然的走路擺動相位
    walk_phase = (p["x"] + p["y"]) * 0.18
    draw_hero_sprite(
        s, px, py,
        fx=p["fx"], fy=p["fy"],
        slash=p["slash"], walk_phase=walk_phase, scale=1.05,
    )

    for remote in game.remote_players.values():
        remote_x, remote_y = remote["x"] - cx, remote["y"] - cy
        if -40 < remote_x < W + 40 and -40 < remote_y < H + 40:
            pygame.draw.circle(s, tuple(remote["color"]), (int(remote_x), int(remote_y)), 12)
            name_label = game.small.render(remote["name"], True, (255, 255, 255))
            s.blit(name_label, (remote_x - name_label.get_width() / 2, remote_y - 40))
    if p.get("pet_active"):
        pet_x, pet_y = game.pet_pos[0] - cx, game.pet_pos[1] - cy
        pygame.draw.circle(s, (180, 240, 255), (int(pet_x), int(pet_y)), 8)
        pygame.draw.circle(s, (80, 140, 220), (int(pet_x), int(pet_y)), 8, 2)
    if p["slash"] > 0:
        angle = math.atan2(p["fy"], p["fx"])
        ex, ey = px + math.cos(angle) * 40, py + math.sin(angle) * 40
        pygame.draw.line(s, (255, 255, 255), (px, py), (ex, ey), 5)
        pygame.draw.circle(s, (255, 240, 160), (int(ex), int(ey)), 8, 2)

    for shot in game.shots:
        sx, sy = shot["x"] - cx, shot["y"] - cy
        radius = 8 if shot["aoe"] else 4
        pygame.draw.line(s, shot["col"], (sx, sy), (sx - shot["vx"] * 0.03, sy - shot["vy"] * 0.03), 3)
        pygame.draw.circle(s, shot["col"], (int(sx), int(sy)), radius)
    for floating in game.floats:
        text = game.font.render(floating[2], True, floating[3])
        s.blit(text, (floating[0] - cx - text.get_width() / 2, floating[1] - cy))
    draw_minimap(game)


def draw_minimap(game):
    map_width, map_height = 180, 120
    left, top = W - map_width - 12, 46
    if getattr(game, "_minimap_grid", None) is not game.grid:
        panel = pygame.Surface((map_width, map_height))
        panel.fill((8, 12, 18))
        tile_width, tile_height = map_width / MAP_W, map_height / MAP_H
        for ty, row in enumerate(game.grid):
            for tx, tile in enumerate(row):
                if tile == 1:
                    color = (80, 90, 75)
                elif tile == 2:
                    color = (55, 120, 190)
                elif tile == 3:
                    color = (205, 155, 90)
                else:
                    color = ZONES[zone_of(tx)][1]
                pygame.draw.rect(
                    panel, color,
                    (int(tx * tile_width), int(ty * tile_height),
                     max(1, int(tile_width + 1)), max(1, int(tile_height + 1))),
                )
        game._minimap_grid = game.grid
        game._minimap_surface = panel
    panel = game._minimap_surface.copy()
    tile_width, tile_height = map_width / MAP_W, map_height / MAP_H
    player_pos = (int(game.p["x"] / TILE * tile_width), int(game.p["y"] / TILE * tile_height))
    pygame.draw.circle(panel, (255, 255, 255), player_pos, 3)
    for remote in getattr(game, "remote_players", {}).values():
        point = (int(remote["x"] / TILE * tile_width), int(remote["y"] / TILE * tile_height))
        pygame.draw.circle(panel, (255, 100, 100), point, 2)
    pygame.draw.rect(panel, (235, 230, 205), panel.get_rect(), 1)
    game.screen.blit(panel, (left, top))


def draw_race(screen, font, big, race_defs):
    screen.fill((30, 40, 80))
    title = big.render("童話風 RPG 原型", True, (255, 230, 150))
    screen.blit(title, (W / 2 - title.get_width() / 2, 100))
    screen.blit(font.render("第 1 步：選擇種族（按 1 / 2 / 3）", True, (255, 255, 255)), (W / 2 - 140, 190))
    for i, (key, race) in enumerate(race_defs.items()):
        y = 250 + i * 80
        pygame.draw.circle(screen, race["color"], (W // 2 - 190, y + 12), 16)
        speed = "快" if race["speed"] > 190 else "中" if race["speed"] > 170 else "慢"
        text = font.render(f"{key}. {race['name']}   HP {race['hp']}  攻擊 {race['atk']}  速度 {speed}", True, (255, 255, 255))
        screen.blit(text, (W // 2 - 150, y))


def draw_class(screen, font, big, small, race_key, races, classes):
    screen.fill((40, 30, 70))
    race = races[race_key]
    title = big.render("選擇職業", True, (255, 230, 150))
    screen.blit(title, (W / 2 - title.get_width() / 2, 70))
    screen.blit(font.render(f"種族：{race['name']} （按 1 / 2 / 3 選擇職業，Backspace 返回）", True, (255, 255, 255)),
                (W / 2 - 230, 150))
    for i, (key, cls) in enumerate(classes.items()):
        y = 210 + i * 130
        pygame.draw.polygon(screen, cls["color"], [(W // 2 - 300, y + 40), (W // 2 - 260, y + 40), (W // 2 - 280, y)])
        screen.blit(font.render(f"{key}. {cls['name']} {cls['desc']}", True, (255, 255, 255)), (W // 2 - 230, y))
        names = " ".join(f"Lv.{skill['lvl']} {skill['name']}" for skill in cls["skills"])
        screen.blit(small.render(f"技能：{names}", True, (200, 220, 255)), (W // 2 - 230, y + 34))
        hp = int(race["hp"] * cls["hp_mul"])
        atk = round(race["atk"] * cls["atk_mul"])
        screen.blit(small.render(f"HP {hp} 攻擊 {atk} MP {cls['mp']}", True, (255, 230, 150)), (W // 2 - 230, y + 60))


def draw_hud(game):
    screen, p = game.screen, game.p
    cls = CLASSES[p["ck"]]
    panel = pygame.Surface((280, 112), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 150))
    screen.blit(panel, (10, 10))
    screen.blit(game.font.render(f"{p['race']}{p['cls']}  Lv.{p['lvl']}", True, (255, 255, 255)), (20, 14))
    pygame.draw.rect(screen, (80, 20, 20), (20, 42, 260, 14))
    pygame.draw.rect(screen, (220, 50, 50), (20, 42, 260 * max(0, p["hp"]) / p["maxhp"], 14))
    screen.blit(game.small.render(f"HP {max(0, p['hp'])}/{p['maxhp']}", True, (255, 255, 255)), (24, 41))
    pygame.draw.rect(screen, (20, 30, 80), (20, 60, 260, 12))
    pygame.draw.rect(screen, (70, 120, 240), (20, 60, 260 * p["mp"] / p["maxmp"], 12))
    screen.blit(game.small.render(f"MP {int(p['mp'])}/{p['maxmp']}", True, (255, 255, 255)), (24, 56))
    need = 20 * p["lvl"]
    pygame.draw.rect(screen, (40, 60, 40), (20, 76, 260, 6))
    pygame.draw.rect(screen, (130, 220, 110), (20, 76, 260 * p["exp"] / need, 6))
    screen.blit(game.small.render(
        f"金幣 {p['gold']}   藥水(1) x{p['potions']}   攻擊 {int(game.eff_atk())}",
        True, (255, 230, 150)), (20, 88))

    zone_name = ZONES[zone_of(int(p["x"] // TILE))][0]
    zone_text = game.font.render(zone_name, True, (255, 255, 255))
    screen.blit(zone_text, (W - zone_text.get_width() - 16, 12))
    if game.quest_state["active"]:
        quest = QUESTS[game.quest_state["index"]]
        quest_text = game.small.render(
            f"{quest['name']}：{quest['target']} {game.quest_state['progress']}/{quest['count']}" +
            ("（回莉莉安處回報）" if game.quest_state["progress"] >= quest["count"] else ""),
            True, (255, 255, 160))
        screen.blit(quest_text, (W - quest_text.get_width() - 16, 40))
    for i, line in enumerate(game.log):
        screen.blit(game.small.render(line, True, (255, 255, 255)), (14, H - 28 - (len(game.log) - 1 - i) * 20))

    x0 = W - 400
    for i, skill in enumerate(cls["skills"]):
        rx, ry = x0 + i * 130, H - 72
        locked = p["lvl"] < skill["lvl"]
        slot = pygame.Surface((120, 56), pygame.SRCALPHA)
        slot.fill((0, 0, 0, 170) if not locked else (40, 40, 40, 170))
        screen.blit(slot, (rx, ry))
        pygame.draw.rect(screen, cls["color"] if not locked else (90, 90, 90), (rx, ry, 120, 56), 2)
        col = (255, 255, 255) if not locked else (150, 150, 150)
        screen.blit(game.small.render(f"{i + 2}  {skill['name']}", True, col), (rx + 8, ry + 6))
        if locked:
            info = f"Lv.{skill['lvl']} 解鎖"
        elif p["cd"][i] > 0:
            info = f"冷卻 {p['cd'][i]:.1f}s"
        else:
            info = f"MP {skill['mp']}"
        info_col = (150, 150, 150) if locked else (255, 120, 120) if p["cd"][i] > 0 or p["mp"] < skill["mp"] else (140, 200, 255)
        screen.blit(game.small.render(info, True, info_col), (rx + 8, ry + 30))
    if game.dialog:
        box = pygame.Surface((W - 120, 70), pygame.SRCALPHA)
        box.fill((20, 20, 50, 220))
        screen.blit(box, (60, H - 180))
        screen.blit(game.font.render(game.dialog, True, (255, 255, 255)), (76, H - 160))
    if game.inventory_open:
        draw_inventory_window(screen, game)
    if game.shop_open:
        if game.craft_mode:
            lines = []
            for i, r in enumerate(CRAFTING_RECIPES):
                mats = ", ".join([f"{MATERIALS[m_id]['name']}x{qty}" for m_id, qty in r['materials'].items()])
                lines.append(f"[{i+1}] {r['name']} ({r['gold_cost']}G) - {mats}")
            lines.extend(["[C] 切換購買", "[E] 關閉", f"金幣: {p['gold']}"])
        elif game.sell_mode:
            lines = [
                "販售模式：按 [1] 售出一件可販售道具",
                "[S] 切回購買  [C] 合成模式  [E] 關閉",
                f"目前金幣：{p['gold']}",
            ]
        else:
            lines = [
                f"[1] 治療藥水  {ITEMS['potion']['price']} G",
                f"[2] 鐵劍  {ITEMS['iron_sword']['price']} G",
                f"[3] 皮甲  {ITEMS['leather_armor']['price']} G",
                f"[4] 森林精靈蛋  {ITEMS['pet_egg']['price']} G",
                "[S] 切換販售  [C] 合成模式  [E] 關閉",
                f"目前金幣：{p['gold']}",
            ]
        draw_overlay(screen, game, "村莊商店" + ("（合成中）" if game.craft_mode else ""), lines)


ITEM_LABELS = {item_id: item["name"] for item_id, item in ITEMS.items()}


def draw_item_icon(screen, item_id, x, y, size=40):
    """Draw a visual icon for an item based on its type."""
    item = ITEMS.get(item_id)
    if not item:
        return

    kind = item["kind"]
    cx, cy = x + size // 2, y + size // 2

    if kind == "consumable":
        # Potion - red bottle
        pygame.draw.rect(screen, (180, 40, 40), (cx - 8, cy - 15, 16, 25), border_radius=3)
        pygame.draw.rect(screen, (120, 20, 20), (cx - 8, cy - 15, 16, 25), 2, border_radius=3)
        pygame.draw.rect(screen, (255, 100, 100), (cx - 4, cy - 18, 8, 5), border_radius=2)
        pygame.draw.circle(screen, (255, 150, 150), (cx, cy - 16), 3)
    elif kind == "weapon":
        # Sword
        pygame.draw.line(screen, (180, 180, 190), (cx, cy - 18), (cx, cy + 10), 4)
        pygame.draw.line(screen, (120, 120, 130), (cx - 1, cy - 18), (cx - 1, cy + 10), 2)
        pygame.draw.polygon(screen, (160, 160, 170), [(cx - 10, cy - 18), (cx + 10, cy - 18), (cx, cy - 8)])
        pygame.draw.rect(screen, (100, 70, 40), (cx - 5, cy + 10, 10, 8), border_radius=2)
    elif kind == "armor":
        # Armor vest
        pygame.draw.polygon(screen, (160, 120, 80), [
            (cx - 14, cy - 10), (cx + 14, cy - 10),
            (cx + 16, cy + 12), (cx - 16, cy + 12)
        ])
        pygame.draw.polygon(screen, (100, 70, 40), [
            (cx - 14, cy - 10), (cx + 14, cy - 10),
            (cx + 16, cy + 12), (cx - 16, cy + 12)
        ], 2)
        # Straps
        pygame.draw.rect(screen, (80, 50, 25), (cx - 3, cy - 10, 6, 22), border_radius=2)
        pygame.draw.rect(screen, (200, 180, 140), (cx - 2, cy - 8, 4, 18), border_radius=1)
    elif kind == "material":
        # Material icons based on material type
        mat_icons = {
            "slime_gel": (90, 200, 120),   # Green slime drop
            "wolf_fang": (150, 150, 160),   # Gray wolf tooth
            "gargoyle_stone": (120, 120, 140),  # Gray stone
        }
        color = mat_icons.get(item_id, (180, 180, 180))
        pygame.draw.circle(screen, color, (cx, cy), size // 2 - 2)
        pygame.draw.circle(screen, tuple(max(0, c - 30) for c in color), (cx, cy), size // 2 - 2, 2)
        # Inner detail
        if item_id == "slime_gel":
            pygame.draw.circle(screen, (150, 255, 180), (cx - 3, cy - 3), 4)
        elif item_id == "wolf_fang":
            pygame.draw.polygon(screen, (200, 200, 210), [(cx - 3, cy - 6), (cx + 3, cy - 6), (cx, cy + 4)])
        elif item_id == "gargoyle_stone":
            pygame.draw.rect(screen, (160, 160, 180), (cx - 5, cy - 3, 10, 6), border_radius=2)
    elif kind == "pet":
        # Pet egg
        pygame.draw.ellipse(screen, (180, 240, 255), (cx - 12, cy - 10, 24, 20))
        pygame.draw.ellipse(screen, (100, 180, 220), (cx - 12, cy - 10, 24, 20), 2)
        pygame.draw.ellipse(screen, (200, 255, 255), (cx - 8, cy - 8, 16, 12))


def draw_paper_doll(screen, game, x, y, width, height):
    """Draw character preview (paper doll) with Q-version purple-haired warrior."""
    p = game.p
    cx = x + width // 2
    cy = y + height // 2 + 12

    # 繪製放大版 Q 版紫髮戰士紙娃娃
    draw_hero_sprite(screen, cx, cy, fx=1.0, fy=0.0, scale=2.4)

    # 若有裝備武器，在右側手持處顯示劍刃
    weapon = p.get("equipment", {}).get("weapon")
    if weapon and weapon in ITEMS:
        wx, wy = cx - 28, cy + 6
        angle = -2.2
        pygame.draw.line(screen, (200, 205, 215),
                         (wx, wy),
                         (wx + math.cos(angle) * 44, wy + math.sin(angle) * 44), 4)
        pygame.draw.rect(screen, (120, 80, 45),
                         (wx - 4, wy - 4, 8, 8), border_radius=2)


def draw_equipment_slots(screen, game, x, y, width, height):
    """Draw equipment slots on the left/right of paper doll."""
    p = game.p
    equipment = p.get("equipment", {"weapon": None, "armor": None})

    slot_size = 46
    slot_margin = 8

    # Weapon slot (left side, strictly inside left column)
    wx = x - slot_size - slot_margin
    wy = y + 40
    pygame.draw.rect(screen, (40, 40, 60, 200), (wx, wy, slot_size, slot_size), border_radius=5)
    pygame.draw.rect(screen, (100, 100, 130), (wx, wy, slot_size, slot_size), 2, border_radius=5)
    screen.blit(game.small.render("武器", True, (180, 180, 200)), (wx + 10, wy - 18))

    weapon = equipment.get("weapon")
    if weapon:
        draw_item_icon(screen, weapon, wx + 3, wy + 3, slot_size - 6)

    # Store rect for click detection
    game._inv_weapon_slot_rect = pygame.Rect(wx, wy, slot_size, slot_size)

    # Armor slot (right side, strictly inside left column)
    ax = x + width + slot_margin
    ay = y + 40
    pygame.draw.rect(screen, (40, 40, 60, 200), (ax, ay, slot_size, slot_size), border_radius=5)
    pygame.draw.rect(screen, (100, 100, 130), (ax, ay, slot_size, slot_size), 2, border_radius=5)
    screen.blit(game.small.render("防具", True, (180, 180, 200)), (ax + 10, ay - 18))

    armor = equipment.get("armor")
    if armor:
        draw_item_icon(screen, armor, ax + 3, ay + 3, slot_size - 6)

    # Store rect for click detection
    game._inv_armor_slot_rect = pygame.Rect(ax, ay, slot_size, slot_size)


def draw_stats_panel(screen, game, x, y, width, height):
    """Draw character stats panel in a 2-column compact layout."""
    p = game.p
    eff_atk = int(p["atk"] + equipment_bonus(p, "atk"))
    eff_def = equipment_bonus(p, "def")

    left_lines = [
        f"等級: {p['lvl']}",
        f"HP: {p['hp']}/{p['maxhp']}",
        f"MP: {int(p['mp'])}/{p['maxmp']}",
        f"速度: {p['speed']:.0f}",
    ]
    right_lines = [
        f"攻擊: {eff_atk}",
        f"防禦: {eff_def}",
        f"金幣: {p['gold']}",
        f"經驗: {p['exp']}/{20 * p['lvl']}",
    ]

    panel = pygame.Surface((width, height), pygame.SRCALPHA)
    panel.fill((18, 22, 38, 230))
    screen.blit(panel, (x, y))
    pygame.draw.rect(screen, (80, 100, 140), (x, y, width, height), 2, border_radius=5)

    screen.blit(game.font.render("屬性", True, (255, 225, 140)), (x + 12, y + 6))

    col_w = width // 2 - 8
    for i, line in enumerate(left_lines):
        screen.blit(game.small.render(line, True, (230, 230, 230)), (x + 12, y + 28 + i * 18))
    for i, line in enumerate(right_lines):
        screen.blit(game.small.render(line, True, (230, 230, 230)), (x + 12 + col_w, y + 28 + i * 18))


def draw_inventory_grid(screen, game, x, y, cols, rows, slot_size, margin):
    """Draw the inventory grid with unique items (stack counts on bottom-right)."""
    p = game.p
    inventory = p.get("inventory", {})

    # Unique items list (each unique item_id takes 1 slot)
    unique_items = list(inventory.keys())

    # Draw grid background
    grid_width = cols * (slot_size + margin) - margin
    grid_height = rows * (slot_size + margin) - margin
    grid_x = x
    grid_y = y

    pygame.draw.rect(screen, (12, 16, 28, 220), (grid_x - 5, grid_y - 28, grid_width + 10, grid_height + 34), border_radius=5)
    pygame.draw.rect(screen, (70, 90, 120), (grid_x - 5, grid_y - 28, grid_width + 10, grid_height + 34), 2, border_radius=5)
    screen.blit(game.font.render("背包", True, (255, 225, 140)), (grid_x, grid_y - 24))

    # Draw each slot
    for row in range(rows):
        for col in range(cols):
            idx = row * cols + col
            sx = grid_x + col * (slot_size + margin)
            sy = grid_y + row * (slot_size + margin)

            # Slot background
            pygame.draw.rect(screen, (25, 30, 45), (sx, sy, slot_size, slot_size), border_radius=3)
            pygame.draw.rect(screen, (60, 70, 90), (sx, sy, slot_size, slot_size), 1, border_radius=3)

            # Draw item if exists
            if idx < len(unique_items):
                item_id = unique_items[idx]
                qty = inventory[item_id]
                draw_item_icon(screen, item_id, sx + 3, sy + 3, slot_size - 6)

                # Quantity badge in bottom-right corner
                if qty > 1:
                    qty_text = game.small.render(str(qty), True, (255, 255, 255))
                    badge_w = max(16, qty_text.get_width() + 4)
                    pygame.draw.rect(screen, (0, 0, 0, 200),
                                   (sx + slot_size - badge_w - 2, sy + slot_size - 16,
                                    badge_w, 14), border_radius=2)
                    screen.blit(qty_text, (sx + slot_size - badge_w, sy + slot_size - 16))

    # Return the grid bounds for mouse interaction
    return grid_x, grid_y, grid_width, grid_height


def draw_materials_summary(screen, game, x, y, width, height):
    """Draw materials summary panel."""
    p = game.p
    inventory = p.get("inventory", {})

    panel = pygame.Surface((width, height), pygame.SRCALPHA)
    panel.fill((18, 22, 38, 230))
    screen.blit(panel, (x, y))
    pygame.draw.rect(screen, (70, 90, 120), (x, y, width, height), 2, border_radius=5)

    screen.blit(game.font.render("素材背包", True, (255, 225, 140)), (x + 10, y + 6))

    mat_x = x + 10
    mat_y = y + 32
    col_w = width // 3
    for i, (mat_id, mat_info) in enumerate(MATERIALS.items()):
        count = inventory.get(mat_id, 0)
        cx = mat_x + (i % 3) * col_w
        cy = mat_y + (i // 3) * 26
        draw_item_icon(screen, mat_id, cx, cy, 20)
        text = game.small.render(f"{mat_info['name']} x{count}", True, (230, 230, 230))
        screen.blit(text, (cx + 24, cy + 2))


def draw_inventory_window(screen, game):
    """Draw the full graphical inventory window with strict two-column layout and no overlaps."""
    # Window dimensions - compact and well-proportioned
    win_w, win_h = 700, 460
    win_x = (W - win_w) // 2
    win_y = (H - win_h) // 2

    # Main window background
    panel = pygame.Surface((win_w, win_h), pygame.SRCALPHA)
    panel.fill((15, 18, 30, 245))
    screen.blit(panel, (win_x, win_y))
    pygame.draw.rect(screen, (90, 110, 150), (win_x, win_y, win_w, win_h), 3, border_radius=8)

    # Title bar
    title_bar = pygame.Surface((win_w, 36), pygame.SRCALPHA)
    title_bar.fill((25, 30, 50, 255))
    screen.blit(title_bar, (win_x, win_y))
    pygame.draw.rect(screen, (90, 110, 150), (win_x, win_y, win_w, 36), 2, border_top_left_radius=8, border_top_right_radius=8)
    screen.blit(game.font.render("背包與裝備", True, (255, 225, 140)), (win_x + 16, win_y + 6))

    # Close button
    close_x = win_x + win_w - 36
    close_y = win_y + 4
    pygame.draw.rect(screen, (180, 60, 60), (close_x, close_y, 28, 28), border_radius=4)
    pygame.draw.rect(screen, (255, 150, 150), (close_x, close_y, 28, 28), 2, border_radius=4)
    screen.blit(game.small.render("×", True, (255, 255, 255)), (close_x + 9, close_y + 3))
    game._inv_close_rect = pygame.Rect(close_x, close_y, 28, 28)

    # Left Column (approx 42% width: 280px) relative to win_x, win_y
    left_x = win_x + 16
    content_y = win_y + 50

    # Paper doll & Equipment slots
    doll_w, doll_h = 150, 160
    doll_x = left_x + (280 - doll_w) // 2
    draw_paper_doll(screen, game, doll_x, content_y, doll_w, doll_h)
    draw_equipment_slots(screen, game, doll_x, content_y, doll_w, doll_h)

    # Stats panel (left column lower part)
    stats_y = content_y + doll_h + 12
    stats_w, stats_h = 276, 110
    draw_stats_panel(screen, game, left_x, stats_y, stats_w, stats_h)

    # Right Column (Inventory & Materials)
    right_x = win_x + 308
    right_w = win_w - 324

    # Inventory Grid (6 cols x 3 rows to save vertical space)
    grid_cols, grid_rows = 6, 3
    slot_size = 46
    margin = 5
    grid_y = content_y + 24
    draw_inventory_grid(screen, game, right_x, grid_y, grid_cols, grid_rows, slot_size, margin)

    # Materials Summary (below grid)
    mat_y = grid_y + grid_rows * (slot_size + margin) + 12
    mat_h = 68
    draw_materials_summary(screen, game, right_x, mat_y, right_w, mat_h)

    # Hint text at bottom with safe margin
    hint_y = win_y + win_h - 24
    screen.blit(game.small.render("左鍵點擊背包物品使用/裝備 | 點擊裝備槽卸下 | 懸停看詳情 | I/ESC 關閉", True, (150, 160, 180)), (win_x + 16, hint_y))


def draw_overlay(screen, game, title, lines):
    width, height = 440, 50 + len(lines) * 28
    panel = pygame.Surface((width, height), pygame.SRCALPHA)
    panel.fill((18, 22, 38, 235))
    screen.blit(panel, ((W - width) // 2, (H - height) // 2))
    screen.blit(game.font.render(title, True, (255, 225, 140)), ((W - width) // 2 + 20, (H - height) // 2 + 12))
    for index, line in enumerate(lines):
        screen.blit(
            game.small.render(line, True, (240, 240, 240)),
            ((W - width) // 2 + 20, (H - height) // 2 + 46 + index * 28),
        )