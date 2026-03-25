import pygame
import random
import math


# ──────────────────────────────────────────────────────────
#  ORIGINAL: explosion-atlas particle (frame animation)
# ──────────────────────────────────────────────────────────
class ExplosionParticle:
    def __init__(self, pos, texture_atlas, atlas_items, frame_count=16, frame_duration=1):
        self.pos = pygame.Vector2(pos)
        self.texture_atlas = texture_atlas
        self.atlas_items = atlas_items
        self.frame_count = frame_count
        self.elapsed_time = 0.0
        self.frame_duration = frame_duration
        self.current_frame = 0
        self.finished = False
        self.rotation = random.uniform(0, 360)

    def update(self, dt):
        if self.finished:
            return
        self.elapsed_time += dt * 1000
        if self.elapsed_time >= self.frame_duration:
            self.elapsed_time -= self.frame_duration
            self.current_frame += 1
            if self.current_frame >= self.frame_count:
                self.finished = True
                self.current_frame = self.frame_count - 1

    def draw(self, screen, camera):
        if self.finished:
            return
        key = f"explosion_{self.current_frame}"
        rect = pygame.Rect(self.atlas_items["particle"][key])
        texture = self.texture_atlas.subsurface(rect)
        texture = pygame.transform.rotate(texture, self.rotation)
        draw_pos = (self.pos.x - camera.offset_x, self.pos.y - camera.offset_y)
        screen.blit(texture, draw_pos)


# ──────────────────────────────────────────────────────────
#  NEW: physics-based coloured debris square
# ──────────────────────────────────────────────────────────
class DebrisParticle:
    def __init__(self, pos, color=(150, 150, 150)):
        self.pos = [float(pos[0]), float(pos[1])]
        self.color = color[:3]
        self.vx = random.uniform(-380, 380)
        self.vy = random.uniform(-520, -60)
        self.gravity = 950.0
        self.size = random.randint(5, 16)
        self.lifetime = random.uniform(700, 1900)
        self.spawn_time = pygame.time.get_ticks()
        self.last_time = self.spawn_time
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-400, 400)
        self.finished = False

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.spawn_time >= self.lifetime:
            self.finished = True
            return
        dt = (now - self.last_time) / 1000.0
        self.last_time = now
        self.vy += self.gravity * dt
        self.pos[0] += self.vx * dt
        self.pos[1] += self.vy * dt
        self.rotation += self.rot_speed * dt

    def draw(self, screen, camera):
        if self.finished:
            return
        age = pygame.time.get_ticks() - self.spawn_time
        alpha = max(0, int(255 * (1.0 - age / self.lifetime)))
        surf = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        surf.fill((*self.color, alpha))
        rot_surf = pygame.transform.rotate(surf, self.rotation)
        x = int(self.pos[0] - camera.offset_x) - rot_surf.get_width() // 2
        y = int(self.pos[1] - camera.offset_y) - rot_surf.get_height() // 2
        screen.blit(rot_surf, (x, y))


# ──────────────────────────────────────────────────────────
#  NEW: fast glowing spark
# ──────────────────────────────────────────────────────────
class SparkParticle:
    def __init__(self, pos, color=(255, 200, 50)):
        self.pos = [float(pos[0]), float(pos[1])]
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(200, 650)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color[:3]
        self.size = random.randint(3, 9)
        self.lifetime = random.uniform(300, 750)
        self.spawn_time = pygame.time.get_ticks()
        self.last_time = self.spawn_time
        self.finished = False

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.spawn_time >= self.lifetime:
            self.finished = True
            return
        dt = (now - self.last_time) / 1000.0
        self.last_time = now
        damping = 0.88 ** (dt * 60)
        self.vx *= damping
        self.vy *= damping
        self.pos[0] += self.vx * dt
        self.pos[1] += self.vy * dt

    def draw(self, screen, camera):
        if self.finished:
            return
        age = pygame.time.get_ticks() - self.spawn_time
        alpha = max(0, int(255 * (1.0 - age / self.lifetime)))
        r, g, b = self.color
        surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (r, g, b, alpha), (self.size, self.size), self.size)
        x = int(self.pos[0] - camera.offset_x) - self.size
        y = int(self.pos[1] - camera.offset_y) - self.size
        screen.blit(surf, (x, y))


# ──────────────────────────────────────────────────────────
#  NEW: expanding shockwave ring
# ──────────────────────────────────────────────────────────
class RingParticle:
    def __init__(self, pos, color=(255, 200, 100), max_radius=None, lifetime=600):
        self.pos = pos
        self.color = color[:3]
        self.radius = 10
        self.max_radius = max_radius or random.randint(90, 220)
        self.lifetime = lifetime
        self.spawn_time = pygame.time.get_ticks()
        self.finished = False
        self.thickness = 5

    def update(self):
        now = pygame.time.get_ticks()
        age = now - self.spawn_time
        if age >= self.lifetime:
            self.finished = True
            return
        progress = age / self.lifetime
        self.radius = int(10 + (self.max_radius - 10) * progress)
        self.thickness = max(1, int(5 * (1.0 - progress)))

    def draw(self, screen, camera):
        if self.finished:
            return
        age = pygame.time.get_ticks() - self.spawn_time
        alpha = max(0, int(220 * (1.0 - age / self.lifetime)))
        r, g, b = self.color
        size = self.radius * 2 + 8
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, (r, g, b, alpha),
                           (self.radius + 4, self.radius + 4),
                           self.radius, self.thickness)
        x = int(self.pos[0] - camera.offset_x) - self.radius - 4
        y = int(self.pos[1] - camera.offset_y) - self.radius - 4
        screen.blit(surf, (x, y))


# ──────────────────────────────────────────────────────────
#  NEW: rising glowing orb (for ore)
# ──────────────────────────────────────────────────────────
class GlowOrb:
    def __init__(self, pos, color=(255, 220, 80)):
        self.pos = [float(pos[0]) + random.uniform(-60, 60),
                    float(pos[1]) + random.uniform(-40, 40)]
        self.color = color[:3]
        self.vy = random.uniform(-130, -40)
        self.vx = random.uniform(-30, 30)
        self.radius = random.randint(6, 18)
        self.lifetime = random.uniform(800, 1600)
        self.spawn_time = pygame.time.get_ticks()
        self.last_time = self.spawn_time
        self.finished = False

    def update(self):
        now = pygame.time.get_ticks()
        if now - self.spawn_time >= self.lifetime:
            self.finished = True
            return
        dt = (now - self.last_time) / 1000.0
        self.last_time = now
        self.pos[0] += self.vx * dt
        self.pos[1] += self.vy * dt

    def draw(self, screen, camera):
        if self.finished:
            return
        age = pygame.time.get_ticks() - self.spawn_time
        progress = age / self.lifetime
        alpha = max(0, int(220 * (1.0 - progress)))
        scale = 1.0 + 0.3 * math.sin(progress * math.pi)
        r_draw = max(1, int(self.radius * scale))
        r, g, b = self.color
        surf = pygame.Surface((r_draw * 2 + 6, r_draw * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(surf, (r, g, b, alpha // 3), (r_draw + 3, r_draw + 3), r_draw + 3)
        pygame.draw.circle(surf, (min(255, r + 80), min(255, g + 80), min(255, b + 80), alpha),
                           (r_draw + 3, r_draw + 3), max(1, r_draw // 2))
        x = int(self.pos[0] - camera.offset_x) - r_draw - 3
        y = int(self.pos[1] - camera.offset_y) - r_draw - 3
        screen.blit(surf, (x, y))


# ──────────────────────────────────────────────────────────
#  UPDATED: TNT Explosion
# ──────────────────────────────────────────────────────────
class Explosion:
    def __init__(self, pos, texture_atlas, atlas_items, particle_count=20):
        self.particles = []
        for _ in range(particle_count):
            offset = pygame.Vector2(random.randint(-200, 200), random.randint(-200, 200))
            self.particles.append(ExplosionParticle(pos + offset, texture_atlas, atlas_items))
        for _ in range(35):
            self.particles.append(DebrisParticle(pos, (180, 120, 60)))
        for _ in range(25):
            self.particles.append(SparkParticle(pos, (255, random.randint(140, 220), 30)))
        self.particles.append(RingParticle(pos, (255, 200, 80), max_radius=180))
        self.particles.append(RingParticle(pos, (255, 100, 20), max_radius=120, lifetime=400))

    def update(self):
        dt = pygame.time.get_ticks()
        for p in self.particles:
            if isinstance(p, ExplosionParticle):
                p.update(dt)
            else:
                p.update()
        self.particles = [p for p in self.particles if not p.finished]

    def draw(self, screen, camera):
        for p in self.particles:
            p.draw(screen, camera)


# ──────────────────────────────────────────────────────────
#  NEW: DebrisExplosion – block break effect
# ──────────────────────────────────────────────────────────
class DebrisExplosion:
    def __init__(self, pos, color=(150, 150, 150), count=10):
        self.particles = []
        for _ in range(count):
            off = (random.randint(-20, 20), random.randint(-20, 20))
            self.particles.append(DebrisParticle((pos[0] + off[0], pos[1] + off[1]), color))
        bright = tuple(min(255, c + 90) for c in color[:3])
        for _ in range(6):
            self.particles.append(SparkParticle(pos, bright))

    def update(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if not p.finished]

    def draw(self, screen, camera):
        for p in self.particles:
            p.draw(screen, camera)


# ──────────────────────────────────────────────────────────
#  NEW: OreExplosion – sparkly glow burst for ores
# ──────────────────────────────────────────────────────────
class OreExplosion:
    def __init__(self, pos, color=(255, 200, 50), count=22):
        self.particles = []
        for _ in range(count):
            self.particles.append(SparkParticle(pos, color))
        for _ in range(10):
            self.particles.append(DebrisParticle(pos, color))
        for _ in range(8):
            self.particles.append(GlowOrb(pos, color))
        self.particles.append(RingParticle(pos, color, max_radius=100, lifetime=500))

    def update(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if not p.finished]

    def draw(self, screen, camera):
        for p in self.particles:
            p.draw(screen, camera)


# ──────────────────────────────────────────────────────────
#  NEW: PickaxeTrail
# ──────────────────────────────────────────────────────────
class TrailParticle:
    def __init__(self, pos, color=(200, 200, 255)):
        self.pos = [float(pos[0]), float(pos[1])]
        self.color = color[:3]
        self.radius = random.randint(4, 10)
        self.lifetime = random.uniform(200, 500)
        self.spawn_time = pygame.time.get_ticks()
        self.finished = False

    def update(self):
        if pygame.time.get_ticks() - self.spawn_time >= self.lifetime:
            self.finished = True

    def draw(self, screen, camera):
        if self.finished:
            return
        age = pygame.time.get_ticks() - self.spawn_time
        alpha = max(0, int(140 * (1.0 - age / self.lifetime)))
        r, g, b = self.color
        surf = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (r, g, b, alpha), (self.radius, self.radius), self.radius)
        x = int(self.pos[0] - camera.offset_x) - self.radius
        y = int(self.pos[1] - camera.offset_y) - self.radius
        screen.blit(surf, (x, y))


class PickaxeTrail:
    def __init__(self, color=(200, 200, 255)):
        self.particles = []
        self.color = color

    def emit(self, pos):
        self.particles.append(TrailParticle(pos, self.color))
        if len(self.particles) > 80:
            self.particles = self.particles[-80:]

    def set_color(self, color):
        self.color = color

    def update(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if not p.finished]

    def draw(self, screen, camera):
        for p in self.particles:
            p.draw(screen, camera)
