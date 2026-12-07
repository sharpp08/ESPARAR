"""Camera: tracks two fighters and applies shake offsets."""
import settings as S


class Camera:
    def __init__(self, stage_width):
        self.stage_width = stage_width
        self.offset = 0.0
        self.shake_magnitude = 0.0
        self._shake_timer = 0.0

    def follow(self, a, b):
        center = (a.x + b.x) / 2.0
        half = S.SCREEN_WIDTH / 2.0
        target = center - half
        target = max(0.0, min(target, self.stage_width - S.SCREEN_WIDTH))
        # smooth follow
        self.offset += (target - self.offset) * 0.15

    def shake(self, magnitude, duration=0.25):
        self.shake_magnitude = max(self.shake_magnitude, magnitude)
        self._shake_timer = max(self._shake_timer, duration)

    def update(self, dt):
        if self._shake_timer > 0:
            self._shake_timer -= dt
            if self._shake_timer <= 0:
                self.shake_magnitude = 0.0
        else:
            self.shake_magnitude *= max(0.0, 1.0 - 6.0 * dt)

    @property
    def sx(self):
        import math
        if self.shake_magnitude > 0.5:
            return int(self.offset + (math.sin(self._shake_timer * 60) * self.shake_magnitude))
        return int(self.offset)

    @property
    def sy(self):
        if self.shake_magnitude > 0.5:
            import math
            return int(-abs(math.cos(self._shake_timer * 50)) * self.shake_magnitude * 0.4)
        return 0
