import random


def effective_attack(player):
    return player["atk"] * (1.5 if player["atk_t"] > 0 else 1.0)


def calculate_damage(player, multiplier=1.0, rng=None):
    rng = rng or random
    return int(effective_attack(player) * multiplier) + rng.randint(0, 3)


def projectile_hit(position, target, radius=18):
    import math
    return math.hypot(target["x"] - position[0], target["y"] - position[1]) <= radius
