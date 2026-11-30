import math
from game_data import MAP_W, MAP_H, TILE, MONSTERS


def zone_of(tx):
    return 0 if tx < 20 else 1 if tx < 40 else 2


def build_map(rng):
    grid = [[0] * MAP_W for _ in range(MAP_H)]
    for y in range(MAP_H):
        for x in range(MAP_W):
            if x in (0, MAP_W - 1) or y in (0, MAP_H - 1):
                grid[y][x] = 1
            else:
                r = rng.random()
                grid[y][x] = 1 if r < 0.08 else 2 if r < 0.12 else 0
    for bx in (20, 40):
        for y in range(1, MAP_H - 1):
            for x in range(bx - 1, bx + 2):
                grid[y][x] = 2
        for y in (8, 20, 31):
            for dy in range(-1, 2):
                for x in range(bx - 1, bx + 2):
                    grid[y + dy][x] = 3
    return grid


def clear_area(grid, cx, cy, r):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if 0 < x < MAP_W - 1 and 0 < y < MAP_H - 1:
                grid[y][x] = 0
