import pygame
import math
import pymunk
from constants import BLOCK_SIZE, CHUNK_WIDTH
import random

# ──────────────────────────────────────────────────────────
#  Pickaxe hitbox: vertices defined in BLOCK_SIZE units
#  The sprite is BLOCK_SIZE × BLOCK_SIZE pixels.
#  Local space is centred at body origin (0,0).
#  Vertices therefore span roughly –BS/2 … +BS/2.
# ──────────────────────────────────────────────────────────
BS = BLOCK_SIZE
H  = BS / 2   # half-size for centring

def _make_hitbox_verts():
    """
    Two convex shapes that together trace the pickaxe L-silhouette
    within a BS×BS square, centred on origin.

    Visualised (32×32):
      ┌──┐
      │  │← head (top-left quadrant, wide)
      └──┼──────┐
         │handle│   (diagonal band, thin)
         └──────┘
    """
    S = BS / 32.0   # scale-unit: 1 pixel at 32 px block

    # Shape A – main diagonal shaft (top-left to bottom-right)
    shaft = [
        (-H + S*0,  -H + S*0),
        (-H + S*8,  -H + S*0),
        ( H - S*0,   H - S*8),
        ( H - S*0,   H - S*0),
        (-H + S*0,   H - S*0),
        (-H + S*0,  -H + S*8),
    ]

    # Shape B – pickaxe head (top horizontal prong)
    head = [
        (-H + S*0,  -H + S*0),
        ( H - S*0,  -H + S*0),
        ( H - S*0,  -H + S*12),
        (-H + S*8,  -H + S*12),
        (-H + S*0,  -H + S*8),
    ]

    return shaft, head


class Pickaxe:
    def __init__(self, space, x, y, texture, sound_manager,
                 damage=2, velocity=0, rotation=0, mass=80):
        self.texture      = texture
        self.velocity     = velocity
        self.rotation     = rotation
        self.space        = space
        self.damage       = damage
        self.is_enlarged  = False
        self.sound_manager = sound_manager

        # Per-block damage cooldown: block_id → last_hit_ms
        self._hit_cooldowns = {}
        self._hit_interval  = 120   # ms between damage ticks per block

        shaft_verts, head_verts = _make_hitbox_verts()

        moment = pymunk.moment_for_poly(mass, shaft_verts)
        self.body = pymunk.Body(mass, moment)
        self.body.position = (x, y)
        self.body.angle    = math.radians(rotation)
        # Angular damping – feels like a real tool, not a frisbee
        self.body.angular_damping = 0.55

        self.shapes = []
        for verts in (shaft_verts, head_verts):
            s = pymunk.Poly(self.body, verts)
            s.elasticity      = 0.30   # less bouncy → heavier feel
            s.friction        = 0.85
            s.collision_type  = 1
            self.shapes.append(s)

        self.space.add(self.body, *self.shapes)

        handler = space.add_collision_handler(1, 2)
        handler.post_solve = self.on_collision

    # ── Collision ─────────────────────────────────────────
    def on_collision(self, arbiter, space, data):
        block_shape = arbiter.shapes[1]
        block = block_shape.block_ref

        now = pygame.time.get_ticks()
        bid = id(block)

        # Rate-limit damage so we don't destroy blocks in 1 frame
        if now - self._hit_cooldowns.get(bid, 0) < self._hit_interval:
            return
        self._hit_cooldowns[bid] = now

        block.first_hit_time = now
        block.last_heal_time = now
        block.hp -= self.damage

        if block.name in ("grass_block", "dirt"):
            self.sound_manager.play_sound("grass" + str(random.randint(1, 4)))
        else:
            self.sound_manager.play_sound("stone" + str(random.randint(1, 4)))

        # Tiny rotation nudge only – not a spin
        imp = arbiter.total_impulse
        self.body.angle += random.uniform(-0.005, 0.005) * (abs(imp.x) + abs(imp.y)) / 5000

    # ── Pickaxe type helpers ───────────────────────────────
    _DAMAGE = {
        "wooden_pickaxe":2, "stone_pickaxe":4, "iron_pickaxe":6,
        "golden_pickaxe":8, "diamond_pickaxe":10, "netherite_pickaxe":12,
    }

    def random_pickaxe(self, texture_atlas, atlas_items):
        name = random.choice(list(atlas_items["pickaxe"].keys()))
        self._apply_pickaxe(name, texture_atlas, atlas_items)

    def pickaxe(self, name, texture_atlas, atlas_items):
        self._apply_pickaxe(name, texture_atlas, atlas_items)

    def _apply_pickaxe(self, name, texture_atlas, atlas_items):
        self.texture = texture_atlas.subsurface(atlas_items["pickaxe"][name])
        if self.is_enlarged:
            self.texture = pygame.transform.scale(
                self.texture, (BLOCK_SIZE*3, BLOCK_SIZE*3))
        self.damage = self._DAMAGE.get(name, 2)
        print("Pickaxe →", name)

    # ── Update ────────────────────────────────────────────
    def update(self):
        # Terminal velocity
        if self.body.velocity.y > 1000:
            self.body.velocity = (self.body.velocity.x, 1000)

        # Clamp horizontal to stay between bedrock walls
        all_v = [self.body.local_to_world(v)
                 for s in self.shapes for v in s.get_vertices()]
        min_x = min(v.x for v in all_v)
        max_x = max(v.x for v in all_v)

        L = BLOCK_SIZE
        R = BLOCK_SIZE * (CHUNK_WIDTH - 1)
        if min_x < L:
            self.body.position = (self.body.position.x + (L - min_x), self.body.position.y)
            self.body.velocity  = (max(0, self.body.velocity.x), self.body.velocity.y)
        if max_x > R:
            self.body.position = (self.body.position.x - (max_x - R), self.body.position.y)
            self.body.velocity  = (min(0, self.body.velocity.x), self.body.velocity.y)

        # Enlarge timeout
        if hasattr(self, "enlarge_end_time") and pygame.time.get_ticks() > self.enlarge_end_time:
            self.reset_size()

    # ── Draw ──────────────────────────────────────────────
    def draw(self, screen, camera):
        rotated = pygame.transform.rotate(
            self.texture, -math.degrees(self.body.angle))
        rect = rotated.get_rect(
            center=(self.body.position.x, self.body.position.y))
        rect.x -= int(camera.offset_x)
        rect.y -= int(camera.offset_y)
        screen.blit(rotated, rect)

    # ── Enlarge / reset ───────────────────────────────────
    def enlarge(self, duration=5000):
        if self.is_enlarged:
            self.enlarge_end_time += duration
            return

        self.original_texture = self.texture.copy()
        self.original_shapes  = self.shapes[:]
        self.is_enlarged      = True

        self.texture = pygame.transform.scale(
            self.original_texture, (BLOCK_SIZE*3, BLOCK_SIZE*3))

        self.space.remove(*self.shapes)
        new_shapes = []
        for sh in self.original_shapes:
            sv = [(x*3, y*3) for x,y in sh.get_vertices()]
            ns = pymunk.Poly(self.body, sv)
            ns.elasticity     = sh.elasticity
            ns.friction       = sh.friction
            ns.collision_type = sh.collision_type
            new_shapes.append(ns)
        self.shapes = new_shapes
        self.space.add(*self.shapes)
        self.enlarge_end_time = pygame.time.get_ticks() + duration

    def reset_size(self):
        if not hasattr(self, "original_shapes"):
            return
        self.texture = self.original_texture.copy()
        self.space.remove(*self.shapes)
        self.shapes = self.original_shapes[:]
        self.space.add(*self.shapes)
        self.is_enlarged = False
        del self.enlarge_end_time
