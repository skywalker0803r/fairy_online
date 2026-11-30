QUESTS = [
    {
        "id": "slime_trouble",
        "name": "村外的騷動",
        "target": "史萊姆",
        "count": 5,
        "reward_gold": 100,
        "reward_exp": 40,
        "reward_items": {"potion": 3},
    },
    {
        "id": "wolf_road",
        "name": "商道清理",
        "target": "野狼",
        "count": 3,
        "reward_gold": 120,
        "reward_exp": 60,
        "reward_items": {"potion": 2},
    },
    {
        "id": "gargoyle_relic",
        "name": "克拉芙的石像",
        "target": "石像怪",
        "count": 2,
        "reward_gold": 180,
        "reward_exp": 90,
        "reward_items": {"potion": 2},
    },
]


def new_quest_state():
    return {"index": 0, "progress": 0, "active": False, "complete": False}


def record_kill(state, monster_name):
    if state["complete"] or not state["active"]:
        return False
    quest = QUESTS[state["index"]]
    if monster_name != quest["target"]:
        return False
    state["progress"] += 1
    return state["progress"] >= quest["count"]


def accept_current(state):
    if state["complete"] or state["active"]:
        return None
    state["active"] = True
    state["progress"] = 0
    return QUESTS[state["index"]]


def turn_in_current(state):
    if state["complete"] or not state["active"]:
        return None
    quest = QUESTS[state["index"]]
    if state["progress"] < quest["count"]:
        return None
    state["active"] = False
    state["index"] += 1
    state["progress"] = 0
    if state["index"] >= len(QUESTS):
        state["complete"] = True
    return quest


def current_quest(state):
    if state["complete"]:
        return None
    return QUESTS[state["index"]]
