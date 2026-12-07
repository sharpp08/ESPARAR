"""JSON save/load with backup and validation."""
import json
import os
import shutil

import settings as S

DEFAULTS = {
    "level": 1,
    "xp": 0,
    "coins": 0,
    "equipped_weapon": "fists",
    "unlocked_weapons": ["fists"],
    "unlocked_abilities": ["teleport", "slash"],
    "ability_upgrades": {},
    "campaign_stage": 0,
    "campaign_cleared": [],
    "stats": {"wins": 0, "losses": 0, "matches": 0, "max_combo": 0,
              "kills": 0, "bosses_defeated": 0},
    "settings": {"master_volume": 80, "music_volume": 60, "sfx_volume": 80},
    "achievements": [],
}


def _deep_update(dst, src):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _deep_update(dst[k], v)
        else:
            dst[k] = v
    return dst


def load_save(path=None):
    path = path or S.SAVE_FILE
    if not os.path.exists(path):
        return json.loads(json.dumps(DEFAULTS))
    try:
        with open(path, "r") as fh:
            data = json.load(fh)
        return _deep_update(json.loads(json.dumps(DEFAULTS)), data)
    except Exception:
        # corrupted: attempt backup
        backup = path + ".bak"
        if os.path.exists(backup):
            try:
                with open(backup, "r") as fh:
                    data = json.load(fh)
                return _deep_update(json.loads(json.dumps(DEFAULTS)), data)
            except Exception:
                pass
        return json.loads(json.dumps(DEFAULTS))


def save_game(data, path=None):
    path = path or S.SAVE_FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        try:
            shutil.copy2(path, path + ".bak")
        except Exception:
            pass
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def xp_to_level(xp):
    level = 1
    need = 100
    while xp >= need:
        xp -= need
        level += 1
        need = 100 + (level - 1) * 50
    return level


def xp_in_level(xp):
    level = 1
    need = 100
    while xp >= need:
        xp -= need
        level += 1
        need = 100 + (level - 1) * 50
    return xp, level, need


def level_progress(xp):
    cur, level, need = xp_in_level(xp)
    return cur / need
