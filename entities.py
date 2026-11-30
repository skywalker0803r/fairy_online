from dataclasses import dataclass, field
from typing import Set


@dataclass
class Player:
    race: str
    cls: str
    ck: str
    color: tuple
    hat: tuple
    speed: float
    x: float
    y: float
    lvl: int = 1
    exp: int = 0
    hp: int = 100
    maxhp: int = 100
    atk: int = 10
    mp: float = 50
    maxmp: int = 50
    gold: int = 0
    potions: int = 3
    fx: float = 1.0
    fy: float = 0.0
    atk_cd: float = 0.0
    slash: float = 0.0
    cd: list = field(default_factory=lambda: [0.0, 0.0, 0.0])
    atk_t: float = 0.0
    haste_t: float = 0.0
    inventory: dict = field(default_factory=lambda: {"potion": 3})
    equipment: dict = field(default_factory=lambda: {"weapon": None, "armor": None})
    owns_pet: bool = False
    pet_active: bool = False

    def to_dict(self):
        return {
            "race": self.race, "cls": self.cls, "ck": self.ck,
            "color": list(self.color), "hat": list(self.hat), "speed": self.speed,
            "x": self.x, "y": self.y, "fx": self.fx, "fy": self.fy,
            "lvl": self.lvl, "exp": self.exp, "hp": self.hp, "maxhp": self.maxhp,
            "atk": self.atk, "mp": self.mp, "maxmp": self.maxmp,
            "gold": self.gold, "potions": self.potions,
            "atk_cd": self.atk_cd, "slash": self.slash, "cd": self.cd,
            "atk_t": self.atk_t, "haste_t": self.haste_t,
            "inventory": self.inventory, "equipment": self.equipment,
            "owns_pet": self.owns_pet, "pet_active": self.pet_active,
        }

    @classmethod
    def from_dict(cls, data):
        data = dict(data)
        data["color"] = tuple(data["color"])
        data["hat"] = tuple(data["hat"])
        return cls(**data)


@dataclass
class Monster:
    x: float
    y: float
    hp: int
    maxhp: int
    atk: int
    name: str
    color: tuple
    zone: int
    cd: float = 0.0
    wx: float = 0.0
    wy: float = 0.0
    wt: float = 0.0
    slow: float = 0.0


@dataclass
class Projectile:
    x: float
    y: float
    vx: float
    vy: float
    dmg: int
    life: float
    col: tuple
    pierce: bool = False
    aoe: int = 0
    slow: float = 0.0
    hit: Set[int] = field(default_factory=set)
