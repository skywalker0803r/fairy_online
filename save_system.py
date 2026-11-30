import json
from pathlib import Path


SAVE_VERSION = 2


def default_save_dir():
    return Path.home() / ".fairy_online"


def save_game(path, player, quest, kills, spawn, quest_state=None):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "version": SAVE_VERSION,
        "player": player,
        "quest": quest,
        "kills": kills,
        "spawn": list(spawn),
        "quest_state": quest_state,
    }
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    return target


def load_game(path):
    source = Path(path)
    if not source.exists():
        return None
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("version") not in (1, SAVE_VERSION):
        raise ValueError("不支援的存檔版本")
    if data["version"] == 1:
        data["quest_state"] = None
        data["version"] = SAVE_VERSION
    return data
