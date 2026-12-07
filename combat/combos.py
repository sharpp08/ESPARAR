"""Combo tracking: per-fighter combo counter, timer, and scoring."""
from combat.attacks import COMBO_WINDOW


class ComboTracker:
    def __init__(self):
        self.reset()

    def reset(self):
        self.count = 0
        self.timer = 0.0
        self.last_attack = None
        self.best = 0
        self.total_hits = 0

    def register_hit(self, attack_key, dt):
        """Call when a hit lands. Returns the new combo count."""
        self.timer = COMBO_WINDOW
        self.count += 1
        self.total_hits += 1
        self.best = max(self.best, self.count)
        self.last_attack = attack_key
        return self.count

    def decay(self, dt):
        if self.timer > 0:
            self.timer -= dt
            if self.timer <= 0:
                self.count = 0

    @property
    def active(self):
        return self.count >= 2 and self.timer > 0

    def multiplier(self):
        return 1.0 + 0.05 * max(0, self.count - 1)
