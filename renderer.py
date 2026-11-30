import math
import pygame

from game_data import TILE, MAP_W, MAP_H, W, H, ZONES, CLASSES
from inventory import ITEMS
from quests import QUESTS
from world import zone_of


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
        pygame.draw.circle(s, (255, 110, 70), (int(px), int(py)), 18, 2)
    if p["haste_t"] > 0:
        pygame.draw.circle(s, (120, 220, 255), (int(px), int(py)), 18, 2)
    pygame.draw.circle(s, p["color"], (int(px), int(py)), 12)
    pygame.draw.polygon(s, p["hat"], [(px - 12, py - 6), (px + 12, py - 6), (px, py - 26)])
    pygame.draw.circle(s, (30, 30, 30), (int(px + p["fx"] * 5 - 3), int(py)), 2)
    pygame.draw.circle(s, (30, 30, 30), (int(px + p["fx"] * 5 + 4), int(py)), 2)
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
    screen.blit(font.render(f"種族：{race['name']}　（按 1 / 2 / 3 選擇職業，Backspace 返回）", True, (255, 255, 255)),
                (W / 2 - 230, 150))
    for i, (key, cls) in enumerate(classes.items()):
        y = 210 + i * 130
        pygame.draw.polygon(screen, cls["color"], [(W // 2 - 300, y + 40), (W // 2 - 260, y + 40), (W // 2 - 280, y)])
        screen.blit(font.render(f"{key}. {cls['name']}　{cls['desc']}", True, (255, 255, 255)), (W // 2 - 230, y))
        names = "　".join(f"Lv.{skill['lvl']} {skill['name']}" for skill in cls["skills"])
        screen.blit(small.render(f"技能：{names}", True, (200, 220, 255)), (W // 2 - 230, y + 34))
        hp = int(race["hp"] * cls["hp_mul"])
        atk = round(race["atk"] * cls["atk_mul"])
        screen.blit(small.render(f"HP {hp}　攻擊 {atk}　MP {cls['mp']}", True, (255, 230, 150)), (W // 2 - 230, y + 60))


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
        draw_overlay(screen, game, "背包 / 裝備", [
            f"藥水 x{p['inventory'].get('potion', 0)}  [Q] 使用",
            f"鐵劍 x{p['inventory'].get('iron_sword', 0)}  [Z] 裝備",
            f"皮甲 x{p['inventory'].get('leather_armor', 0)}  [X] 裝備",
            f"已裝備：武器 {ITEM_LABELS.get(p['equipment'].get('weapon'), '無')} / "
            f"防具 {ITEM_LABELS.get(p['equipment'].get('armor'), '無')}",
            f"森林精靈：{'已擁有' if p.get('owns_pet') else '未擁有'}  [P] 召喚/收回",
            "[I] 或 [ESC] 關閉",
        ])
    if game.shop_open:
        if game.sell_mode:
            lines = [
                "販售模式：按 [1] 售出一件可販售道具",
                "每次售出背包中第一件可售物品",
                "[S] 切回購買  [E] 關閉",
                f"目前金幣：{p['gold']}",
            ]
        else:
            lines = [
                f"[1] 治療藥水  {ITEMS['potion']['price']} 金幣",
                f"[2] 鐵劍（攻擊 +4）  {ITEMS['iron_sword']['price']} 金幣",
                f"[3] 皮甲（防禦 +2）  {ITEMS['leather_armor']['price']} 金幣",
                f"[4] 森林精靈蛋  {ITEMS['pet_egg']['price']} 金幣",
                "[S] 切換販售  [E] 關閉",
                f"目前金幣：{p['gold']}",
            ]
        draw_overlay(screen, game, "村莊商店", lines)


ITEM_LABELS = {item_id: item["name"] for item_id, item in ITEMS.items()}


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
