import pygame
import random
from constants import INTERNAL_HEIGHT, INTERNAL_WIDTH

class Camera:
    def __init__(self):
        self.offset_y = 0
        self.offset_x = 0
        self.shake_timer = 0
        self.shake_intensity = 0
        self.bias_x = 0
        self.bias_y = 0
        # smooth X target (tracks pickaxe X so viewport stays centred)
        self._target_x = INTERNAL_WIDTH // 2

    def shake(self, duration, intensity, bias_x=0, bias_y=0):
        self.shake_timer = duration
        self.shake_intensity = intensity
        self.bias_x = bias_x
        self.bias_y = bias_y

    def update(self, target_y, target_x=None, smoothing=0.1):
        """Smoothly follow target Y (and optionally X) position."""
        desired_y = target_y - INTERNAL_HEIGHT // 2
        self.offset_y += (desired_y - self.offset_y) * smoothing

        # Smooth X follow (only shake applied to offset_x; X follow is
        # kept separate so viewport can be computed from raw pickaxe X)
        if target_x is not None:
            self._target_x += (target_x - self._target_x) * smoothing

        if self.shake_timer > 0:
            damp = self.shake_timer / (self.shake_timer + 1)
            self.offset_y += (random.uniform(-self.shake_intensity,
                                              self.shake_intensity) * damp + self.bias_y)
            self.offset_x += (random.uniform(-self.shake_intensity,
                                              self.shake_intensity) * damp + self.bias_x) * 0.5
            self.shake_timer -= 1
        else:
            self.offset_x = (0 - self.offset_x) * smoothing
