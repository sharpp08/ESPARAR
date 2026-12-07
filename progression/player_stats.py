"""Player statistics wrapper over the raw save dict."""
from combat.weapons import Weapon
from progression.save_manager import load_save, save_game, xp_to_level


class PlayerStats:
    def __init__(self, data=None):
        self.data = data or load_save()

    # --- level / xp ---
    @property
    def level(self):
        return xp_to_level(self.data["xp"])

    @property
    def xp(self):
        return self.data["xp"]

    @property
    def coins(self):
        return self.data["coins"]

    def gain_xp(self, amount):
        self.data["xp"] = int(self.data["xp"] + amount)

    def gain_coins(self, amount):
        self.data["coins"] = int(self.data["coins"] + amount)

    def spend_coins(self, amount):
        if self.data["coins"] < amount:
            return False
        self.data["coins"] -= amount
        return True

    # --- weapons / abilities ---
    @property
    def weapon(self):
        return Weapon(self.data["equipped_weapon"], 0)

    @property
    def weapons_unlocked(self):
        return set(self.data["unlocked_weapons"])

    @property
    def unlocked_abilities(self):
        return list(self.data["unlocked_abilities"])

    def unlock_weapon(self, key, cost):
        if self.spend_coins(cost):
            if key not in self.data["unlocked_weapons"]:
                self.data["unlocked_weapons"].append(key)
            return True
        return False

    def unlock_ability(self, key):
        if key not in self.data["unlocked_abilities"]:
            self.data["unlocked_abilities"].append(key)

    def set_weapon(self, key):
        if key in self.data["unlocked_weapons"]:
            self.data["equipped_weapon"] = key

    # --- campaign / stats ---
    @property
    def campaign_stage(self):
        return self.data["campaign_stage"]

    def record_win(self, mode, xp, coins, max_combo=0):
        s = self.data["stats"]
        s["wins"] = s.get("wins", 0) + 1
        s["matches"] = s.get("matches", 0) + 1
        s["max_combo"] = max(s.get("max_combo", 0), max_combo)
        self.gain_xp(xp)
        self.gain_coins(coins)
        return xp, coins

    def record_loss(self):
        s = self.data["stats"]
        s["losses"] = s.get("losses", 0) + 1
        s["matches"] = s.get("matches", 0) + 1

    def record_kill(self):
        self.data["stats"]["kills"] = self.data["stats"].get("kills", 0) + 1

    def record_boss(self):
        self.data["stats"]["bosses_defeated"] = \
            self.data["stats"].get("bosses_defeated", 0) + 1

    def advance_campaign(self, stage):
        self.data["campaign_stage"] = max(self.data["campaign_stage"], stage)
        if stage not in self.data["campaign_cleared"]:
            self.data["campaign_cleared"].append(stage)

    # --- persistence ---
    def save(self):
        save_game(self.data)
