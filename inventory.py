ITEMS = {
    "potion": {"name": "治療藥水", "kind": "consumable", "price": 15, "sell": 5},
    "iron_sword": {"name": "鐵劍", "kind": "weapon", "atk": 4, "price": 80, "sell": 35},
    "leather_armor": {"name": "皮甲", "kind": "armor", "def": 2, "price": 70, "sell": 30},
    "pet_egg": {"name": "森林精靈蛋", "kind": "pet", "price": 120, "sell": 0},
}

EQUIPMENT_SLOTS = ("weapon", "armor")


def new_inventory():
    return {"potion": 3}


def add_item(player, item_id, quantity=1):
    if item_id not in ITEMS or quantity <= 0:
        raise ValueError("無效的道具或數量")
    if ITEMS[item_id]["kind"] == "pet":
        player["owns_pet"] = True
        return
    inventory = player.setdefault("inventory", {})
    inventory[item_id] = inventory.get(item_id, 0) + quantity
    if item_id == "potion":
        player["potions"] = inventory[item_id]


def remove_item(player, item_id, quantity=1):
    inventory = player.setdefault("inventory", {})
    current = inventory.get(item_id, 0)
    if item_id not in ITEMS or quantity <= 0 or current < quantity:
        return False
    remaining = current - quantity
    if remaining:
        inventory[item_id] = remaining
    else:
        inventory.pop(item_id, None)
    if item_id == "potion":
        player["potions"] = remaining
    return True


def equip_item(player, item_id):
    item = ITEMS.get(item_id)
    if item is None or item["kind"] not in EQUIPMENT_SLOTS:
        return False
    if not remove_item(player, item_id):
        return False
    equipment = player.setdefault("equipment", {"weapon": None, "armor": None})
    old_item = equipment.get(item["kind"])
    equipment[item["kind"]] = item_id
    if old_item:
        add_item(player, old_item)
    return True


def equipment_bonus(player, stat):
    equipment = player.get("equipment", {})
    return sum(ITEMS[item_id].get(stat, 0) for item_id in equipment.values() if item_id in ITEMS)


def buy_item(player, item_id):
    item = ITEMS.get(item_id)
    if item is None:
        return False
    if player["gold"] < item["price"]:
        return False
    if item["kind"] == "pet" and player.get("owns_pet"):
        return False
    player["gold"] -= item["price"]
    add_item(player, item_id)
    return True


def sell_item(player, item_id, quantity=1):
    item = ITEMS.get(item_id)
    if item is None or item["sell"] <= 0:
        return False
    if player.get("equipment", {}).get(item["kind"]) == item_id:
        return False
    if not remove_item(player, item_id, quantity):
        return False
    player["gold"] += item["sell"] * quantity
    return True
