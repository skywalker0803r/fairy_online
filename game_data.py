TILE = 32
MAP_W, MAP_H = 60, 40
W, H = 960, 640

ZONES = [
    ("菲洛爾王國", (96, 176, 80)),
    ("路加斯王國", (176, 160, 90)),
    ("克拉芙王國", (120, 150, 170)),
]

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

# 合成素材
MATERIALS = {
    "slime_gel": {"name": "史萊姆黏液"},
    "wolf_fang": {"name": "狼牙"},
    "gargoyle_stone": {"name": "石像怪碎片"},
}

# 合成配方
CRAFTING_RECIPES = [
    {
        "id": "crafted_iron_sword",
        "name": "精煉鐵劍",
        "type": "weapon",
        "atk": 15,
        "gold_cost": 150,
        "materials": {"slime_gel": 3, "wolf_fang": 2, "gargoyle_stone": 1},
    },
    {
        "id": "crafted_leather_armor",
        "name": "強化皮甲",
        "type": "armor",
        "def": 10,
        "gold_cost": 120,
        "materials": {"slime_gel": 2, "wolf_fang": 3, "gargoyle_stone": 1},
    },
]
