"""
Starship Math - גרסת pygame למשחק החללית (State Pattern)

התקנה:   pip install pygame
הרצה:    python pygame_game.py

שליטה:
    מספרים / מינוס  - הקלדת תשובה
    ENTER           - שליחת תשובה / התחלת משחק
    BACKSPACE       - מחיקה
    R               - משחק חדש (אחרי סיום)
    M               - השתקה / הפעלת סאונד
    F11             - מסך מלא ברזולוציה המלאה של המסך
    ESC             - יציאה
"""
import array
import math
import operator
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from abc import ABC, abstractmethod

import pygame
import pygame.gfxdraw

# ב-Windows: מבקש לרנדר ברזולוציה האמיתית של המסך (בלי טשטוש של DPI scaling)
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

# ---------------------------------------------------------------- הגדרות
BASE_W, BASE_H = 1920, 1080      # רזולוציית הציור הפנימית (Full HD)
FPS = 60
MAX_LEVEL = 3
START_LIFE = 50
DAMAGE = 10
DISTRESS_LIMIT = 30

WHITE = (240, 245, 255)
DIM = (150, 165, 195)
CYAN = (80, 220, 255)
GREEN = (90, 240, 150)
ORANGE = (255, 160, 60)
RED = (255, 70, 70)
GOLD = (255, 215, 90)

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.floordiv}
SYMBOL = {"+": "+", "-": "-", "*": "×", "/": "÷"}


# ---------------------------------------------------------------- עזרי ציור
def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


_glow_cache = {}


def glow_sprite(radius, color):
    radius = max(2, int(radius) // 2 * 2)
    key = (radius, color)
    sprite = _glow_cache.get(key)
    if sprite is None:
        if len(_glow_cache) > 2500:
            _glow_cache.clear()
        sprite = pygame.Surface((radius * 2, radius * 2))
        sprite.fill((0, 0, 0))
        for i in range(radius, 0, -1):
            k = (1 - i / radius) ** 2
            pygame.draw.circle(sprite, tuple(int(ch * k) for ch in color), (radius, radius), i)
        _glow_cache[key] = sprite
    return sprite


def blit_glow(surf, pos, radius, color):
    """זוהר אור (blend חיבורי) - בסיס לכל האפקטים."""
    sprite = glow_sprite(radius, color)
    w = sprite.get_width() // 2
    surf.blit(sprite, (int(pos[0]) - w, int(pos[1]) - w), special_flags=pygame.BLEND_ADD)


_smoke_cache = {}


def smoke_sprite(radius):
    radius = max(2, int(radius) // 2 * 2)
    sprite = _smoke_cache.get(radius)
    if sprite is None:
        sprite = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(radius, 0, -1):
            a = int(255 * (1 - i / radius) ** 1.5)
            pygame.draw.circle(sprite, (70, 70, 78, a), (radius, radius), i)
        _smoke_cache[radius] = sprite
    return sprite


def poly(surf, pts, color):
    pts = [(int(round(x)), int(round(y))) for x, y in pts]
    pygame.gfxdraw.filled_polygon(surf, pts, color)
    pygame.gfxdraw.aapolygon(surf, pts, color)


def ellipse_pts(cx, cy, rx, ry, n=28):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def mirror(pts):
    return [(-x, y) for x, y in pts]


def transform(pts, x, y, s, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s) for px, py in pts]


def load_font(size, bold=False):
    return pygame.font.SysFont("segoeui,bahnschrift,arial,dejavusans", size, bold=bold)


def draw_text(surf, text, font, color, pos, anchor="topleft"):
    img = font.render(text, True, color)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    surf.blit(img, rect)
    return rect


def draw_glow_text(surf, text, font, color, center, strength=2):
    txt = font.render(text, True, color, (0, 0, 0))
    w, h = txt.get_size()
    img = pygame.Surface((w, h), depth=32)
    img.blit(txt, (0, 0))
    blur = pygame.transform.smoothscale(img, (max(1, w // 8), max(1, h // 8)))
    blur = pygame.transform.smoothscale(blur, (w, h))
    rect = img.get_rect(center=(int(center[0]), int(center[1])))
    for _ in range(strength):
        surf.blit(blur, rect, special_flags=pygame.BLEND_ADD)
    surf.blit(font.render(text, True, color), rect)


def glass_panel(surf, rect, border=(90, 160, 255), alpha=160):
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (8, 14, 32, alpha), s.get_rect(), border_radius=18)
    pygame.draw.rect(s, (*border, 210), s.get_rect(), 2, border_radius=18)
    pygame.draw.line(s, (255, 255, 255, 30), (18, 2), (rect.w - 18, 2), 1)
    surf.blit(s, rect.topleft)


# ---------------------------------------------------------------- רקע
def make_background():
    bg = pygame.Surface((BASE_W, BASE_H))
    top, bottom = (3, 5, 18), (16, 8, 34)
    for y in range(BASE_H):
        pygame.draw.line(bg, lerp_color(top, bottom, y / BASE_H), (0, y), (BASE_W, y))

    # ערפיליות
    for (x, y, r, c) in [(350, 300, 420, (38, 16, 70)), (1500, 800, 480, (8, 36, 78)),
                         (900, 600, 360, (50, 12, 52)), (200, 900, 300, (10, 30, 60))]:
        blit_glow(bg, (x, y), r, c)

    # כוכב לכת עם טבעת
    cx, cy, r = 1660, 250, 170
    ring = pygame.Surface((int(r * 3.6), int(r * 0.9)), pygame.SRCALPHA)
    rr = ring.get_rect()
    for i, a in enumerate((60, 110, 70)):
        pygame.draw.ellipse(ring, (170, 185, 230, a), rr.inflate(-i * 14, -i * 4), 3)
    ring_pos = (cx - rr.w // 2, cy - rr.h // 2)
    bg.blit(ring, ring_pos, area=pygame.Rect(0, 0, rr.w, rr.h // 2))       # חצי אחורי

    blit_glow(bg, (cx, cy), r * 1.35, (25, 45, 105))
    planet = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    for i in range(r, 0, -1):
        t = 1 - i / r
        off = -r * 0.35 * t
        pygame.draw.circle(planet, lerp_color((28, 38, 92), (120, 160, 235), t ** 0.8), (r + off, r + off), i)
    shade = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    pygame.draw.circle(shade, (0, 0, 10, 175), (int(r * 1.75), int(r * 1.6)), int(r * 1.25))
    mask = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (r, r), r)
    planet.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    shade.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    planet.blit(shade, (0, 0))
    bg.blit(planet, (cx - r, cy - r))
    bg.blit(ring, (ring_pos[0], ring_pos[1] + rr.h // 2),
            area=pygame.Rect(0, rr.h // 2, rr.w, rr.h - rr.h // 2))        # חצי קדמי
    return bg


def make_vignette(color, strength):
    v = pygame.Surface((BASE_W, BASE_H), pygame.SRCALPHA)
    small = pygame.Surface((192, 108), pygame.SRCALPHA)
    for y in range(108):
        for x in range(192):
            dx, dy = (x - 96) / 96, (y - 54) / 54
            d = min(1.0, math.sqrt(dx * dx + dy * dy) / 1.25)
            small.set_at((x, y), (*color, int(strength * d ** 2.4)))
    return pygame.transform.smoothscale(small, (BASE_W, BASE_H))


# ---------------------------------------------------------------- אובייקטים
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size",
                 "drag", "gravity", "kind", "front")

    def __init__(self, x, y, vx, vy, life, color, size, drag=0.96, gravity=0.0, kind="glow", front=True):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size = color, size
        self.drag, self.gravity, self.kind, self.front = drag, gravity, kind, front

    def update(self, dt):
        f = self.drag ** (dt * 60)
        self.vx *= f
        self.vy = self.vy * f + self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surf):
        k = max(0.0, self.life / self.max_life)
        if self.kind == "glow":
            kq = round(k * 8) / 8
            c = tuple(int(ch * kq) for ch in self.color)
            blit_glow(surf, (self.x, self.y), self.size * (0.4 + 0.6 * k), c)
        else:  # smoke
            r = self.size * (1.8 - k)
            sprite = smoke_sprite(r)
            sprite.set_alpha(int(150 * k))
            w = sprite.get_width() // 2
            surf.blit(sprite, (int(self.x) - w, int(self.y) - w))


class Asteroid:
    def __init__(self, target, lethal):
        side = random.choice((-1, 1))
        self.x = BASE_W / 2 + side * random.uniform(700, 1000)
        self.y = random.uniform(-150, 150)
        self.tx, self.ty = target
        self.speed = 1500
        self.rot = 0
        self.spin = random.uniform(-4, 4)
        self.r = random.uniform(48, 62)
        self.lethal = lethal
        n = 11
        self.shape = [(math.cos(2 * math.pi * i / n) * random.uniform(0.75, 1.1),
                       math.sin(2 * math.pi * i / n) * random.uniform(0.75, 1.1)) for i in range(n)]
        self.craters = [(random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0.12, 0.22))
                        for _ in range(3)]

    def update(self, dt, game):
        dx, dy = self.tx - self.x, self.ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 40:
            return False
        step = min(dist, self.speed * dt)
        self.x += dx / dist * step
        self.y += dy / dist * step
        self.rot += self.spin * dt
        game.particles.append(Particle(self.x, self.y, -dx / dist * 120 + random.uniform(-40, 40),
                                       -dy / dist * 120 + random.uniform(-40, 40), 0.45,
                                       (255, 130, 40), random.uniform(18, 30), front=False))
        return True

    def draw(self, surf):
        blit_glow(surf, (self.x, self.y), self.r * 2.2, (90, 40, 10))
        pts = transform(self.shape, self.x, self.y, self.r, self.rot)
        poly(surf, pts, (105, 92, 84))
        hi = transform([(px * 0.8 - 0.12, py * 0.8 - 0.12) for px, py in self.shape], self.x, self.y, self.r, self.rot)
        poly(surf, hi, (140, 124, 110))
        for cx, cy, cr in self.craters:
            p = transform([(cx, cy)], self.x, self.y, self.r, self.rot)[0]
            pygame.gfxdraw.filled_circle(surf, int(p[0]), int(p[1]), int(cr * self.r), (70, 60, 56))
            pygame.gfxdraw.aacircle(surf, int(p[0]), int(p[1]), int(cr * self.r), (70, 60, 56))


class Debris:
    def __init__(self, x, y):
        a = random.uniform(0, 2 * math.pi)
        sp = random.uniform(200, 700)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * sp, math.sin(a) * sp
        self.rot, self.spin = random.uniform(0, 6), random.uniform(-8, 8)
        self.life = self.max_life = random.uniform(1.5, 3.0)
        s = random.uniform(8, 22)
        self.shape = [(random.uniform(-s, s), random.uniform(-s, s)) for _ in range(4)]
        self.color = random.choice([(200, 208, 225), (120, 130, 155), (80, 88, 108)])

    def update(self, dt, game):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.99
        self.vy *= 0.99
        self.rot += self.spin * dt
        self.life -= dt
        if random.random() < 0.5:
            game.particles.append(Particle(self.x, self.y, 0, 0, 0.5, (255, 120, 40), 10))
        return self.life > 0

    def draw(self, surf):
        k = self.life / self.max_life
        poly(surf, transform(self.shape, self.x, self.y, 1, self.rot), lerp_color((20, 20, 25), self.color, k))


# ---------------------------------------------------------------- החללית
FUSELAGE = [(0, -135), (14, -110), (24, -70), (32, -10), (30, 50), (22, 88), (0, 96)]
WING = [(28, -5), (118, 48), (128, 62), (126, 80), (30, 66)]
WING_HI = [(30, 2), (112, 48), (106, 54), (30, 22)]
WING_STRIPE = [(62, 33), (102, 56), (100, 63), (60, 41)]
FIN = [(110, 44), (121, 14), (128, 66)]
POD = [(37, 28), (57, 28), (61, 96), (57, 108), (37, 108), (33, 96)]
BAND = [(-31, -24), (31, -24), (31.5, -13), (-31.5, -13)]
SCORCH = [(14, 8, 10), (-18, 44, 8), (74, 52, 11), (-60, 40, 7)]


def draw_ship(surf, x, y, s, ang, t, accent, thrust=1.0, damaged=False):
    T = lambda pts: transform(pts, x, y, s, ang)

    # --- להבות מנוע (מאחורי החללית)
    core_c, outer_c = ((255, 225, 160), (255, 80, 20)) if damaged else ((170, 215, 255), (40, 90, 255))
    for i, side in enumerate((-1, 1)):
        flicker = 0.55 + 0.45 * random.random() if damaged else 1.0
        L = (58 + 14 * math.sin(t * 40 + i * 2) + random.uniform(0, 8)) * thrust * flicker
        for k in range(9):
            f = k / 8
            p = T([(side * 47, 108 + L * f)])[0]
            blit_glow(surf, p, (30 - 20 * f) * s * (0.8 + 0.2 * thrust),
                      tuple(int(c * (1 - f * 0.85)) for c in lerp_color(core_c, outer_c, f)))
        poly(surf, T([(side * 47 - 7, 106), (side * 47 + 7, 106), (side * 47, 106 + L * 0.7)]),
             (240, 248, 255) if not damaged else (255, 240, 200))

    # --- כנפיים
    for side, base, hi in ((1, (120, 131, 158), (160, 172, 198)), (-1, (92, 101, 126), (128, 138, 162))):
        m = (lambda p: p) if side == 1 else mirror
        poly(surf, T(m(WING)), base)
        poly(surf, T(m(WING_HI)), hi)
        poly(surf, T(m(WING_STRIPE)), accent)
        poly(surf, T(m(FIN)), (70, 78, 98))

    # --- תאי מנוע
    for side, c in ((1, (84, 92, 114)), (-1, (66, 72, 92))):
        m = (lambda p: p) if side == 1 else mirror
        poly(surf, T(m(POD)), c)
        poly(surf, T(ellipse_pts(side * 47, 107, 11, 4, 16)), (35, 36, 46))
        blit_glow(surf, T([(side * 47, 107)])[0], 16 * s, outer_c)

    # --- גוף (שני גוונים = תאורה מימין)
    poly(surf, T(FUSELAGE), (222, 228, 242))
    poly(surf, T(mirror(FUSELAGE)), (168, 178, 200))
    poly(surf, T(BAND), accent)
    poly(surf, T([(-4, 4), (4, 4), (4, 44), (-4, 44)]), (130, 140, 162))
    for yy, w in ((22, 30), (58, 27)):
        a, b = T([(-w, yy), (w, yy)])
        pygame.draw.aaline(surf, (120, 130, 152), a, b)

    # --- תא טייס
    poly(surf, T(ellipse_pts(0, -62, 13, 31)), (60, 70, 92))
    poly(surf, T(ellipse_pts(0, -62, 11, 28)), (22, 48, 92))
    poly(surf, T(ellipse_pts(-4, -72, 3.5, 12, 16)), (165, 228, 255))
    blit_glow(surf, T([(0, -60)])[0], 26 * s, (10, 40, 70))

    # --- נזק
    if damaged:
        for sx, sy, sr in SCORCH:
            p = T([(sx, sy)])[0]
            pygame.gfxdraw.filled_circle(surf, int(p[0]), int(p[1]), int(sr * s), (35, 26, 24, 200))

    # --- נורות מהבהבות
    if (t % 1.0) < 0.5:
        blit_glow(surf, T([(126, 72)])[0], 22 * s, (40, 255, 120))
        blit_glow(surf, T([(-126, 72)])[0], 22 * s, (255, 40, 40))
    if (t % 1.6) < 0.12:
        blit_glow(surf, T([(0, -135)])[0], 30 * s, (220, 220, 255))



# ================================================================ סאונד
class SoundBank:
    """כל הצלילים נוצרים מתמטית בזמן ההפעלה - בלי קבצי שמע חיצוניים."""

    def __init__(self):
        self.ok = False
        self.muted = False
        self.engine_on = False
        try:
            init = pygame.mixer.get_init()
            if not init or abs(init[1]) != 16:
                pygame.mixer.quit()
                pygame.mixer.init(44100, -16, 2, 512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(2)
            self.engine_channel = pygame.mixer.Channel(0)
            self.music_channel = pygame.mixer.Channel(1)
            self.music, self._music_future, self.want_music = None, None, False
            self.music_vol, self.music_target = 0.0, 1.0
            self.sounds = {
                "click": self._make(self._click, 0.22),
                "launch": self._make(self._launch, 0.55),
                "warp": self._make(self._warp, 0.6),
                "wrong": self._make(self._wrong, 0.35),
                "hit": self._make(self._hit, 0.8),
                "explosion": self._make(self._explosion, 1.0),
                "alarm": self._make(self._alarm, 0.32),
                "win": self._make(self._win, 0.5),
                "engine": self._make(self._engine, 0.35),
            }
            self.ok = True
            # המוזיקה לוקחת כמה שניות לחישוב, אז היא נבנית בתהליך נפרד
            # כדי שהמשחק לא ייתקע בינתיים
            self._pool = ProcessPoolExecutor(max_workers=1)
            self._music_future = self._pool.submit(render_music, self.rate, self.ch)
        except Exception as e:
            print("Sound disabled:", e)

    # ----- המרה ל-Sound של pygame
    def _make(self, gen, volume):
        return pygame.mixer.Sound(buffer=self._to_bytes(gen(self.rate), volume))

    def _to_bytes(self, samples, volume):
        return samples_to_bytes(samples, volume, self.ch)

    # ----- מחוללי צלילים
    @staticmethod
    def _click(rate):
        n = int(rate * 0.035)
        return [math.sin(2 * math.pi * 1900 * i / rate) * math.exp(-i / rate * 140) for i in range(n)]

    @staticmethod
    def _launch(rate):
        n, out, lp, phase = int(rate * 0.9), [], 0.0, 0.0
        for i in range(n):
            t = i / rate
            f = 110 + 520 * (t / 0.9) ** 2
            phase += 2 * math.pi * f / rate
            lp += 0.08 * (random.uniform(-1, 1) - lp)
            env = min(1.0, t / 0.05) * (1 - t / 0.9)
            out.append(env * (0.6 * math.sin(phase) + 0.25 * math.sin(phase * 2) + 0.9 * lp))
        return out

    @staticmethod
    def _warp(rate):
        n, out, lp, phase = int(rate * 1.0), [], 0.0, 0.0
        for i in range(n):
            t = i / rate
            f = 180 * math.exp(t * 2.3)
            phase += 2 * math.pi * f / rate
            lp += (0.02 + 0.25 * t) * (random.uniform(-1, 1) - lp)
            env = min(1.0, t / 0.08) * math.exp(-max(0.0, t - 0.25) * 4)
            out.append(env * (0.5 * math.sin(phase) + 0.2 * math.sin(phase * 1.5) + 1.2 * lp))
        return out

    @staticmethod
    def _wrong(rate):
        n, out, phase = int(rate * 0.32), [], 0.0
        for i in range(n):
            t = i / rate
            phase += 2 * math.pi * (320 if t < 0.16 else 220) / rate
            sq = math.copysign(1, math.sin(phase))
            local = t % 0.16
            env = min(1.0, local / 0.005) * max(0.0, 1 - local / 0.15)
            out.append(env * (0.35 * sq + 0.65 * math.sin(phase)))
        return out

    @staticmethod
    def _hit(rate):
        n, out, lp, lp2 = int(rate * 0.8), [], 0.0, 0.0
        for i in range(n):
            t = i / rate
            lp += 0.25 * (random.uniform(-1, 1) - lp)
            lp2 += 0.05 * (lp - lp2)
            thump = math.sin(2 * math.pi * (95 - 50 * t) * t) * math.exp(-t * 9)
            out.append(1.1 * thump + 1.4 * lp * math.exp(-t * 18) + 2.5 * lp2 * math.exp(-t * 5))
        return out

    @staticmethod
    def _explosion(rate):
        n, out, lp, lp2 = int(rate * 2.6), [], 0.0, 0.0
        for i in range(n):
            t = i / rate
            lp += 0.12 * (random.uniform(-1, 1) - lp)
            lp2 += 0.025 * (lp - lp2)
            rumble = math.sin(2 * math.pi * (60 - 18 * t) * t) * math.exp(-t * 1.6)
            env = min(1.0, t / 0.01)
            out.append(env * (0.9 * rumble + 1.2 * lp * math.exp(-t * 4) + 3.5 * lp2 * math.exp(-t * 1.3)))
        return out

    @staticmethod
    def _alarm(rate):
        out = []
        for f in (880, 660):
            n = int(rate * 0.2)
            for i in range(n):
                t = i / rate
                ph = 2 * math.pi * f * t
                env = min(1.0, t / 0.008) * min(1.0, (0.2 - t) / 0.02)
                out.append(env * (0.6 * math.sin(ph) + 0.3 * math.copysign(1, math.sin(ph)) + 0.15 * math.sin(ph * 3)))
            out.extend([0.0] * int(rate * 0.03))
        return out

    @staticmethod
    def _win(rate):
        notes = [(523.25, 0.13), (659.25, 0.13), (783.99, 0.13), (1046.5, 0.13), (783.99, 0.1), (1046.5, 0.7)]
        total = sum(d for _, d in notes) + 0.6
        out = [0.0] * int(rate * total)
        start = 0.0
        for f, d in notes:
            s0 = int(start * rate)
            for i in range(int((d + 0.6) * rate)):
                if s0 + i >= len(out):
                    break
                t = i / rate
                ph = 2 * math.pi * f * t
                env = min(1.0, t / 0.01) * math.exp(-t * (2.5 if d > 0.5 else 6))
                out[s0 + i] += env * (math.sin(ph) + 0.4 * math.sin(2 * ph) + 0.15 * math.sin(3 * ph))
            start += d
        return out

    @staticmethod
    def _engine(rate):
        L = 2.0  # לולאה של 2 שניות - כל התדרים נסגרים במחזור שלם, אז אין "קפיצה" בחזרה
        n, out, lp = int(rate * L), [], 0.0
        for i in range(n):
            t = i / rate
            lp += 0.03 * (random.uniform(-1, 1) - lp)
            hum = (0.6 * math.sin(2 * math.pi * 55 * t) + 0.35 * math.sin(2 * math.pi * 110 * t)
                   + 0.2 * math.sin(2 * math.pi * 82.5 * t))
            throb = 0.85 + 0.15 * math.sin(2 * math.pi * 2 * t)
            out.append(throb * hum + 2.2 * lp * math.sin(math.pi * t / L) ** 2)
        return out

    @staticmethod
    def _music(rate):
        """אמביינט חללי ב-D מינור: דרון, פדים איטיים, סונאר ופעמונים עם הד. לולאה של 16 שניות."""
        L = 16.0
        N = int(L * rate)
        buf = [0.0] * N
        sin, exp, tau = math.sin, math.exp, 2 * math.pi
        rnd = random.Random(7)
        mf = lambda m: 440 * 2 ** ((m - 69) / 12)
        q = lambda f: round(f * L) / L          # תדר שנסגר במחזור שלם בתוך הלולאה

        def add(start, dur, fn):
            s0 = int(start * rate)
            for i in range(int(dur * rate)):
                buf[(s0 + i) % N] += fn(i / rate)

        # 1. דרון נמוך שנושם לאט (D1 + A1)
        d1, a1 = tau * q(mf(26)), tau * q(mf(33))
        for i in range(N):
            t = i / rate
            breath = 0.75 + 0.25 * sin(tau * t / L * 2)
            buf[i] += breath * (0.32 * sin(d1 * t) + 0.18 * sin(2 * d1 * t) + 0.16 * sin(a1 * t))

        # 2. פדים: Dm(add9) -> Bbmaj7 -> Gm9 -> Asus4, כל אקורד 4 שניות
        chords = [(50, 57, 62, 64), (46, 53, 57, 62), (43, 50, 58, 62), (45, 52, 57, 62)]
        for k, chord in enumerate(chords):
            for m in chord:
                f = mf(m)
                w1, w2 = tau * f, tau * f * 1.003

                def pad(t, w1=w1, w2=w2):
                    env = min(1.0, t / 1.8) * (1.0 if t < 4.0 else max(0.0, 1 - (t - 4.0) / 2.2))
                    return 0.055 * env * (sin(w1 * t) + 0.7 * sin(w2 * t) + 0.12 * sin(2 * w1 * t))
                add(k * 4.0, 6.2, pad)

        # 3. סונאר: פינג גבוה כל 4 שניות עם הדים שמתרחקים
        for k in range(4):
            for e, amp in enumerate((0.20, 0.09, 0.04)):
                w = tau * mf(86)
                add(k * 4.0 + 0.5 + e * 0.6, 1.6, lambda t, w=w, amp=amp: amp * sin(w * t) * exp(-t * 3.2) * min(1.0, t / 0.004))

        beat = 60 / 70

        # 4. מלודיית פעמונים דלילה (D מינור פנטטוני) עם הד
        scale = [62, 65, 67, 69, 72, 74, 77]
        t_pos = 1.0
        while t_pos < L - 0.5:
            f = mf(rnd.choice(scale))
            w, wi = tau * f, tau * f * 2.76     # חלק לא הרמוני = צליל של פעמון/קריסטל
            for e, amp in enumerate((0.10, 0.045, 0.02)):
                add(t_pos + e * beat * 0.75, 2.2,
                    lambda t, w=w, wi=wi, amp=amp: amp * min(1.0, t / 0.003) *
                    (sin(w * t) * exp(-t * 1.8) + 0.35 * sin(wi * t) * exp(-t * 5)))
            t_pos += rnd.choice((beat * 2, beat * 3, beat * 4))
        return buf


    # ----- API
    def play(self, name):
        if self.ok and not self.muted:
            self.sounds[name].play()

    def engine_start(self):
        if self.ok and not self.engine_on:
            self.engine_channel.play(self.sounds["engine"], loops=-1, fade_ms=600)
            self.engine_channel.set_volume(0.6)
            self.engine_on = True

    def engine_stop(self, fade_ms=300):
        if self.ok and self.engine_on:
            self.engine_channel.fadeout(fade_ms)
            self.engine_on = False

    def engine_volume(self, v):
        if self.ok and self.engine_on:
            self.engine_channel.set_volume(max(0.0, min(1.0, v)))

    def toggle_mute(self):
        if not self.ok:
            return
        self.muted = not self.muted
        if self.muted:
            pygame.mixer.pause()
        else:
            pygame.mixer.unpause()

    def music_start(self):
        self.want_music = True

    def music_stop(self, fade_ms=900):
        self.want_music = False
        if self.ok:
            self.music_channel.fadeout(fade_ms)

    def poll(self, dt=0.0):
        """נקרא כל פריים: מפעיל את המוזיקה כשהיא מוכנה ומעדכן את העוצמה בהדרגה."""
        if not self.ok:
            return
        self.music_vol += (self.music_target - self.music_vol) * min(1.0, dt * 1.5)
        self.music_channel.set_volume(self.music_vol)
        if self.music is None and self._music_future is not None and self._music_future.done():
            try:
                self.music = pygame.mixer.Sound(buffer=self._music_future.result())
            except Exception as e:
                print("Music disabled:", e)
            self._music_future = None
            self._pool.shutdown(wait=False)
        if self.want_music and self.music and not self.muted and not self.music_channel.get_busy():
            self.music_vol = 0.0
            self.music_channel.play(self.music, loops=-1)

    def stop_all(self):
        if self.ok:
            pygame.mixer.stop()
            self.engine_on = False


def samples_to_bytes(samples, volume, ch):
    peak = max(1e-6, max(abs(v) for v in samples))
    k = volume * 32767 / peak
    mono = array.array("h", (int(v * k) for v in samples))
    if ch == 1:
        return mono.tobytes()
    multi = array.array("h", bytes(len(mono) * 2 * ch))
    for c in range(ch):
        multi[c::ch] = mono
    return multi.tobytes()


def render_music(rate, ch):
    """רץ בתהליך נפרד ומחזיר את מוזיקת הרקע כ-bytes מוכנים לניגון."""
    return samples_to_bytes(SoundBank._music(rate), 0.5, ch)


# ================================================================ STATE PATTERN
class State(ABC):
    name = "State"
    color = WHITE
    accepts_answers = False

    def is_over(self):
        return False

    def enter(self, game):
        pass

    def handle_key(self, game, event):
        pass

    @abstractmethod
    def handle_answer(self, game, correct):
        pass


class NewGameState(State):
    name = "New game"
    color = CYAN

    def handle_key(self, game, event):
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            game.sfx.play("launch")
            game.set_state(GoodWorkingState())

    def handle_answer(self, game, correct):
        pass


class GoodWorkingState(State):
    name = "Good working"
    color = GREEN
    accepts_answers = True

    def enter(self, game):
        game.sfx.engine_start()
        game.new_question()

    def handle_answer(self, game, correct):
        if correct:
            game.level += 1
            if game.level > MAX_LEVEL:
                game.set_state(WinState())
                return
            game.fx_level_up()
        else:
            game.life -= DAMAGE
            game.fx_hit(lethal=False)
            if game.life < DISTRESS_LIMIT:
                game.set_state(DistressState())
                return
        game.new_question()


class DistressState(State):
    name = "Distress"
    color = ORANGE
    accepts_answers = True

    def enter(self, game):
        game.alarm_t = 0.9
        game.new_question()

    def handle_answer(self, game, correct):
        if correct:
            game.level += 1
            if game.level > MAX_LEVEL:
                game.set_state(WinState())
                return
            game.fx_level_up()
        else:
            game.life -= DAMAGE
            if game.life <= 0:
                game.life = 0
                game.fx_hit(lethal=True)
                game.set_state(GameOverState())
                return
            game.fx_hit(lethal=False)
        game.new_question()


class GameOverState(State):
    name = "Game over - lose"
    color = RED

    def is_over(self):
        return True

    def enter(self, game):
        game.over_t = 0

    def handle_key(self, game, event):
        if event.key == pygame.K_r:
            game.reset()

    def handle_answer(self, game, correct):
        pass


class WinState(State):
    name = "Game over - win"
    color = GOLD

    def is_over(self):
        return True

    def enter(self, game):
        game.over_t = 0
        game.flyaway = True
        game.fx_level_up()
        game.sfx.play("win")

    def handle_key(self, game, event):
        if event.key == pygame.K_r:
            game.reset()

    def handle_answer(self, game, correct):
        pass


# ================================================================ Context
class Game:
    def __init__(self):
        self.f_title = load_font(150, True)
        self.f_banner = load_font(110, True)
        self.f_huge = load_font(88, True)
        self.f_big = load_font(46, True)
        self.f_med = load_font(32, True)
        self.f_small = load_font(24)
        self.f_tiny = load_font(20)
        self.bg = make_background()
        self.vignette = make_vignette((0, 0, 0), 230)
        self.red_vignette = make_vignette((200, 0, 0), 255)
        self.world = pygame.Surface((BASE_W, BASE_H))
        self.sfx = SoundBank()
        self.stars = []
        for layer, (count, speed, size) in enumerate(((260, 0.25, 1), (130, 0.6, 1.6), (45, 1.2, 2.4))):
            for _ in range(count):
                self.stars.append([random.uniform(0, BASE_W), random.uniform(0, BASE_H),
                                   speed, size, random.randint(110, 255), layer])
        self.reset()

    # ----- מצב
    def reset(self):
        self.sfx.stop_all()
        self.sfx.music_start()
        self.alarm_t = 0.0
        self.life, self.level = START_LIFE, 1
        self.particles, self.asteroids, self.debris, self.rings = [], [], [], []
        self.question, self.result, self.answer = "", None, ""
        self.feedback, self.feedback_color, self.feedback_t = "", WHITE, 0.0
        self.shake = self.flash = self.warp = self.t = 0.0
        self.level_banner_t = self.input_lock = self.over_t = self.firework_t = 0.0
        self.ship_x, self.ship_y = BASE_W / 2, 905.0
        self.ship_visible, self.flyaway, self.fly_speed = True, False, 0.0
        self.log = ["Start  ->  New game"]
        self.state = NewGameState()

    def set_state(self, new_state):
        self.log.append(f"{self.state.name}  ->  {new_state.name}")
        self.state = new_state
        new_state.enter(self)

    def new_question(self):
        sign = random.choice(list(OPS))
        a, b = random.randint(1, 9), random.randint(1, 9)
        if sign == "/":
            a *= b
        self.result = OPS[sign](a, b)
        self.question = f"{a} {SYMBOL[sign]} {b} ="
        self.answer = ""

    def submit(self):
        if self.answer in ("", "-"):
            return
        correct = int(self.answer) == self.result
        if correct:
            self.feedback, self.feedback_color = "CORRECT!  WARP JUMP ENGAGED", GREEN
        else:
            self.feedback, self.feedback_color = f"WRONG  -  the answer was {self.result}", RED
            self.sfx.play("wrong")
        self.feedback_t = 2.2
        self.answer = ""
        self.state.handle_answer(self, correct)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_m:
            self.sfx.toggle_mute()
            return
        if self.state.accepts_answers and self.input_lock <= 0:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.submit()
                return
            if event.key == pygame.K_BACKSPACE and self.answer:
                self.answer = self.answer[:-1]
                self.sfx.play("click")
            elif event.unicode.isdigit() and len(self.answer) < 6:
                self.answer += event.unicode
                self.sfx.play("click")
            elif event.unicode == "-" and not self.answer:
                self.answer = "-"
                self.sfx.play("click")
        self.state.handle_key(self, event)

    # ----- אפקטים
    def fx_level_up(self):
        self.sfx.play("warp")
        self.warp = 1.0
        self.level_banner_t = 1.8
        for i in range(3):
            self.rings.append([0.0, 0.9 + i * 0.15, GREEN if not self.state.is_over() else GOLD, i * 0.12])
        for _ in range(70):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(150, 600)
            self.particles.append(Particle(self.ship_x, self.ship_y, math.cos(a) * sp, math.sin(a) * sp,
                                           random.uniform(0.5, 1.0), random.choice((GREEN, CYAN, WHITE)),
                                           random.uniform(10, 20)))

    def fx_hit(self, lethal):
        self.asteroids.append(Asteroid((self.ship_x + random.uniform(-40, 40), self.ship_y - 20), lethal))
        self.input_lock = 0.75

    def impact(self, ast):
        self.sfx.play("hit")
        self.shake, self.flash = 26, 0.55
        for _ in range(80):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(150, 900)
            self.particles.append(Particle(ast.x, ast.y, math.cos(a) * sp, math.sin(a) * sp,
                                           random.uniform(0.3, 0.9),
                                           random.choice(((255, 200, 80), (255, 120, 40), (255, 240, 200))),
                                           random.uniform(8, 18), drag=0.93))
        for _ in range(14):
            self.particles.append(Particle(ast.x, ast.y, random.uniform(-80, 80), random.uniform(-80, 80),
                                           random.uniform(1.0, 1.8), (0, 0, 0), random.uniform(30, 50), kind="smoke"))
        if ast.lethal:
            self.explode_ship()

    def explode_ship(self):
        self.sfx.engine_stop(150)
        self.sfx.play("explosion")
        self.ship_visible = False
        self.shake, self.flash = 50, 1.0
        x, y = self.ship_x, self.ship_y
        for i in range(4):
            self.rings.append([0.0, 1.2 + i * 0.2, (255, 150, 60), i * 0.1])
        for _ in range(320):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(100, 1300)
            self.particles.append(Particle(x, y, math.cos(a) * sp, math.sin(a) * sp, random.uniform(0.5, 1.8),
                                           random.choice(((255, 220, 120), (255, 120, 30), (255, 60, 20),
                                                          (255, 250, 230))), random.uniform(10, 30), drag=0.94))
        for _ in range(30):
            self.particles.append(Particle(x + random.uniform(-60, 60), y + random.uniform(-60, 60),
                                           random.uniform(-120, 120), random.uniform(-120, 120),
                                           random.uniform(1.5, 3.0), (0, 0, 0), random.uniform(50, 80), kind="smoke"))
        self.debris = [Debris(x, y) for _ in range(26)]

    def firework(self):
        x, y = random.uniform(250, BASE_W - 250), random.uniform(150, 650)
        color = random.choice((GOLD, CYAN, GREEN, (255, 110, 200), (180, 140, 255), WHITE))
        for _ in range(110):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(80, 520)
            self.particles.append(Particle(x, y, math.cos(a) * sp, math.sin(a) * sp, random.uniform(0.9, 1.7),
                                           color, random.uniform(8, 15), drag=0.95, gravity=160))

    # ----- עדכון
    def update(self, dt):
        # עוצמת המוזיקה לפי המצב: מלאה בפתיח, שקטה בזמן משחק (לריכוז), כבויה בהפסד
        self.sfx.music_target = {NewGameState: 1.0, GoodWorkingState: 0.5, DistressState: 0.35,
                                 WinState: 0.8, GameOverState: 0.0}.get(type(self.state), 0.5)
        self.sfx.poll(dt)
        self.t += dt
        for name in ("feedback_t", "level_banner_t", "input_lock", "flash"):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        self.warp = max(0.0, self.warp - dt * 1.1)
        self.shake *= 0.88 ** (dt * 60)
        distress = isinstance(self.state, DistressState)

        # סאונד: אזעקה במצוקה, מנוע מקרטע, דעיכה בטיסת הניצחון
        if distress and self.ship_visible:
            self.alarm_t -= dt
            if self.alarm_t <= 0:
                self.sfx.play("alarm")
                self.alarm_t = 1.5
            self.sfx.engine_volume(random.uniform(0.2, 0.75) if random.random() < 0.3 else 0.55)
        elif self.flyaway:
            self.sfx.engine_volume(max(0.0, 1.0 - self.over_t / 2.5))
        else:
            self.sfx.engine_volume(0.6 + self.warp * 0.4)

        # כוכבים
        speed = 140 * (1 + 0.6 * (min(self.level, MAX_LEVEL) - 1)) + self.warp * 2600 + self.fly_speed * 0.5
        for st in self.stars:
            st[1] += speed * st[2] * dt
            if st[1] > BASE_H + 40:
                st[1] = random.uniform(-60, -5)
                st[0] = random.uniform(0, BASE_W)

        # מיקום חללית
        if self.flyaway:
            self.fly_speed += 1100 * dt
            self.ship_y -= self.fly_speed * dt
        else:
            target = 905 if isinstance(self.state, NewGameState) else 545
            target += math.sin(self.t * 1.6) * 12
            self.ship_y = lerp(self.ship_y, target, min(1.0, dt * 3))
            self.ship_x = BASE_W / 2 + math.sin(self.t * 0.7) * 18

        # עשן וניצוצות במצב מצוקה
        if self.ship_visible and distress:
            if random.random() < dt * 14:
                self.particles.append(Particle(self.ship_x + random.uniform(-60, 60), self.ship_y + random.uniform(-20, 60),
                                               random.uniform(-30, 30), random.uniform(80, 160),
                                               random.uniform(1.2, 2.0), (0, 0, 0), random.uniform(16, 28),
                                               kind="smoke", front=False))
            if random.random() < dt * 6:
                for _ in range(12):
                    self.particles.append(Particle(self.ship_x + random.uniform(-50, 50), self.ship_y + random.uniform(-40, 50),
                                                   random.uniform(-300, 300), random.uniform(-300, 200),
                                                   random.uniform(0.2, 0.5), (255, 210, 120), 7, drag=0.9))

        # שובל מנוע
        if self.ship_visible:
            for side in (-1, 1):
                self.particles.append(Particle(self.ship_x + side * 47 * 1.15, self.ship_y + 150,
                                               random.uniform(-20, 20), random.uniform(250, 420),
                                               0.35, (255, 120, 30) if distress else (60, 120, 255),
                                               random.uniform(10, 16), front=False))

        # זיקוקים בניצחון
        if isinstance(self.state, WinState):
            self.firework_t -= dt
            if self.firework_t <= 0:
                self.firework()
                self.firework_t = random.uniform(0.2, 0.45)
        if self.state.is_over():
            self.over_t += dt

        self.particles = [p for p in self.particles if p.update(dt)]
        alive = []
        for a in self.asteroids:
            if a.update(dt, self):
                alive.append(a)
            else:
                self.impact(a)
        self.asteroids = alive
        self.debris = [d for d in self.debris if d.update(dt, self)]
        for r in self.rings:
            r[3] -= dt
            if r[3] <= 0:
                r[0] += dt
        self.rings = [r for r in self.rings if r[0] < r[1]]

    # ----- ציור
    def draw(self, canvas):
        w = self.world
        w.blit(self.bg, (0, 0))
        for x, y, sp, size, br, layer in self.stars:
            c = (br, br, min(255, br + 25))
            if self.warp > 0.05 and layer > 0:
                pygame.draw.line(w, c, (x, y), (x, y - self.warp * 140 * sp), max(1, int(size)))
            elif layer == 2:
                blit_glow(w, (x, y), 7, (br // 32 * 32 // 2, br // 32 * 32 // 2, 130))
                pygame.draw.circle(w, c, (int(x), int(y)), 2)
            else:
                w.set_at((int(x), int(y)), c) if layer == 0 else pygame.draw.circle(w, c, (int(x), int(y)), 1)

        for p in self.particles:
            if not p.front:
                p.draw(w)
        for a in self.asteroids:
            a.draw(w)

        if self.ship_visible and self.ship_y > -400:
            distress = isinstance(self.state, DistressState)
            ang = math.sin(self.t * 1.3) * 0.035
            if distress:
                ang += math.sin(self.t * 9) * 0.02
            thrust = 2.6 if self.flyaway else 1.0 + self.warp * 0.8
            accent = ORANGE if distress else (GOLD if isinstance(self.state, WinState) else CYAN)
            draw_ship(w, self.ship_x, self.ship_y, 1.15, ang, self.t, accent, thrust, distress)

        for d in self.debris:
            d.draw(w)
        for p in self.particles:
            if p.front:
                p.draw(w)
        for r, dur, color, delay in self.rings:
            if delay > 0:
                continue
            k = r / dur
            rad = int(40 + k * 520)
            c = tuple(int(ch * (1 - k)) for ch in color)
            for o in range(4):
                pygame.gfxdraw.aacircle(w, int(self.ship_x), int(self.ship_y), rad + o, c)

        if self.flash > 0:
            v = int(180 * self.flash)
            w.fill((v, v, int(v * 0.85)), special_flags=pygame.BLEND_ADD)
        if isinstance(self.state, DistressState):
            self.red_vignette.set_alpha(int(110 + 90 * (0.5 + 0.5 * math.sin(self.t * 5))))
            w.blit(self.red_vignette, (0, 0))
        w.blit(self.vignette, (0, 0))

        canvas.fill((0, 0, 0))
        ox = random.uniform(-self.shake, self.shake)
        oy = random.uniform(-self.shake, self.shake)
        canvas.blit(w, (int(ox), int(oy)))
        self.draw_hud(canvas)

    def draw_hud(self, c):
        st = self.state
        pulse = 0.5 + 0.5 * math.sin(self.t * 4)

        if isinstance(st, NewGameState):
            draw_glow_text(c, "STARSHIP MATH", self.f_title, CYAN, (BASE_W / 2, 190), 3)
            draw_text(c, "A State Pattern spacecraft game", self.f_med, DIM, (BASE_W / 2, 285), "center")
            glass_panel(c, (BASE_W / 2 - 430, 340, 860, 300))
            lines = [("Solve 3 equations to complete the mission", WHITE),
                     ("Wrong answer  =  asteroid hit  (-10 hull)", ORANGE),
                     ("Hull below 30  =  DISTRESS state", ORANGE),
                     ("Hull reaches 0  =  GAME OVER", RED)]
            for i, (txt, col) in enumerate(lines):
                draw_text(c, txt, self.f_med, col, (BASE_W / 2, 395 + i * 62), "center")
            col = lerp_color((60, 120, 160), WHITE, pulse)
            draw_text(c, "Press  ENTER  to launch", self.f_big, col, (BASE_W / 2, 685), "center")
            self.draw_log(c)
            return

        # --- גוף החללית
        glass_panel(c, (40, 36, 520, 128))
        draw_text(c, "HULL INTEGRITY", self.f_small, DIM, (66, 52))
        draw_text(c, f"{self.life} / {START_LIFE}", self.f_med, WHITE, (534, 46), "topright")
        bar_col = GREEN if self.life >= DISTRESS_LIMIT else (ORANGE if self.life >= 20 else RED)
        seg_w = 88
        for i in range(START_LIFE // DAMAGE):
            r = pygame.Rect(66 + i * (seg_w + 6), 100, seg_w, 40)
            if self.life >= (i + 1) * DAMAGE:
                pygame.draw.rect(c, bar_col, r, border_radius=8)
                blit_glow(c, r.center, 46, tuple(ch // 5 for ch in bar_col))
            else:
                pygame.draw.rect(c, (40, 46, 66), r, border_radius=8)
                pygame.draw.rect(c, (70, 80, 110), r, 2, border_radius=8)

        # --- שלבים
        glass_panel(c, (BASE_W / 2 - 220, 36, 440, 128))
        draw_text(c, f"LEVEL  {min(self.level, MAX_LEVEL)} / {MAX_LEVEL}", self.f_med, WHITE, (BASE_W / 2, 56), "midtop")
        xs = [BASE_W / 2 - 120, BASE_W / 2, BASE_W / 2 + 120]
        pygame.draw.line(c, (70, 80, 110), (xs[0], 128), (xs[2], 128), 4)
        for i, x in enumerate(xs, start=1):
            if self.level > i:
                pygame.draw.line(c, CYAN, (xs[0], 128), (x, 128), 4)
        for i, x in enumerate(xs, start=1):
            if self.level > i:
                blit_glow(c, (x, 128), 40, (20, 70, 90))
                pygame.gfxdraw.filled_circle(c, int(x), 128, 15, CYAN)
                pygame.gfxdraw.aacircle(c, int(x), 128, 15, CYAN)
            else:
                pygame.gfxdraw.filled_circle(c, int(x), 128, 15, (30, 36, 56))
                pygame.gfxdraw.aacircle(c, int(x), 128, 15, (90, 100, 140))
                if self.level == i and not st.is_over():
                    rr = int(18 + 6 * pulse)
                    pygame.gfxdraw.aacircle(c, int(x), 128, rr, CYAN)

        # --- תג מצב (State)
        glass_panel(c, (BASE_W - 560, 36, 520, 128), border=st.color)
        draw_text(c, "CURRENT STATE", self.f_small, DIM, (BASE_W - 534, 52))
        blit_glow(c, (BASE_W - 510, 122), int(30 + 10 * pulse), tuple(ch // 3 for ch in st.color))
        pygame.gfxdraw.filled_circle(c, BASE_W - 510, 122, 11, st.color)
        pygame.gfxdraw.aacircle(c, BASE_W - 510, 122, 11, st.color)
        name_font = self.f_big if self.f_big.size(st.name.upper())[0] < 400 else self.f_med
        draw_text(c, st.name.upper(), name_font, st.color, (BASE_W - 484, 122), "midleft")

        self.draw_log(c)

        if isinstance(st, DistressState) and (self.t % 0.8) < 0.55:
            draw_glow_text(c, "HULL CRITICAL  -  SPACECRAFT IN DISTRESS", self.f_big, (255, 90, 80), (BASE_W / 2, 235), 1)

        if self.level_banner_t > 0 and not st.is_over():
            k = min(1.0, self.level_banner_t / 0.6)
            draw_glow_text(c, f"LEVEL {self.level}", self.f_banner, lerp_color((0, 0, 0), CYAN, k),
                           (BASE_W / 2, 300 - (1 - k) * 30), 3)

        # --- שאלה
        if st.accepts_answers:
            if self.feedback_t > 0:
                k = min(1.0, self.feedback_t / 0.5)
                draw_text(c, self.feedback, self.f_big, lerp_color((0, 0, 0), self.feedback_color, k),
                          (BASE_W / 2, 805), "center")
            glass_panel(c, (BASE_W / 2 - 400, 845, 800, 195), border=st.color)
            draw_text(c, "SOLVE TO ENGAGE WARP DRIVE", self.f_small, DIM, (BASE_W / 2, 862), "midtop")
            draw_text(c, self.question, self.f_huge, WHITE, (BASE_W / 2 + 40, 965), "midright")
            box = pygame.Rect(BASE_W / 2 + 70, 915, 270, 100)
            pygame.draw.rect(c, (12, 20, 42), box, border_radius=14)
            pygame.draw.rect(c, st.color if self.input_lock <= 0 else (90, 90, 110), box, 3, border_radius=14)
            r = draw_text(c, self.answer, self.f_huge, WHITE, (box.x + 24, box.centery), "midleft")
            if self.input_lock <= 0 and (self.t % 1.0) < 0.55:
                x = (r.right if self.answer else box.x + 24) + 6
                pygame.draw.rect(c, st.color, (x, box.y + 22, 5, 56))
            draw_text(c, "ENTER  submit   ·   BACKSPACE  delete", self.f_tiny, DIM, (BASE_W - 40, BASE_H - 70), "bottomright")
            draw_text(c, "M  sound   ·   F11  fullscreen   ·   ESC  quit", self.f_tiny, DIM, (BASE_W - 40, BASE_H - 40), "bottomright")

        # --- מסכי סיום
        if isinstance(st, WinState) and self.over_t > 0.9:
            k = min(1.0, (self.over_t - 0.9) / 0.6)
            draw_glow_text(c, "MISSION COMPLETE", self.f_banner, lerp_color((0, 0, 0), GOLD, k), (BASE_W / 2, 470), 3)
            draw_text(c, f"All {MAX_LEVEL} levels cleared with {self.life} hull points left",
                      self.f_med, lerp_color((0, 0, 0), WHITE, k), (BASE_W / 2, 570), "center")
            draw_text(c, "Press  R  to play again   ·   ESC to quit", self.f_med,
                      lerp_color((0, 0, 0), lerp_color(DIM, WHITE, pulse), k), (BASE_W / 2, 650), "center")
        if isinstance(st, GameOverState) and self.over_t > 1.4:
            k = min(1.0, (self.over_t - 1.4) / 0.6)
            draw_glow_text(c, "SPACECRAFT DESTROYED", self.f_banner, lerp_color((0, 0, 0), RED, k), (BASE_W / 2, 470), 3)
            draw_text(c, f"You reached level {min(self.level, MAX_LEVEL)} of {MAX_LEVEL}",
                      self.f_med, lerp_color((0, 0, 0), WHITE, k), (BASE_W / 2, 570), "center")
            draw_text(c, "Press  R  to try again   ·   ESC to quit", self.f_med,
                      lerp_color((0, 0, 0), lerp_color(DIM, WHITE, pulse), k), (BASE_W / 2, 650), "center")

    def draw_log(self, c):
        glass_panel(c, (40, 845, 470, 195))
        draw_text(c, "STATE TRANSITIONS", self.f_small, DIM, (64, 860))
        entries = self.log[-5:]
        for i, line in enumerate(entries):
            col = WHITE if i == len(entries) - 1 else (120, 135, 165)
            draw_text(c, line, self.f_tiny, col, (64, 898 + i * 27))


# ================================================================ main
def present(screen, canvas):
    sw, sh = screen.get_size()
    scale = min(sw / BASE_W, sh / BASE_H)
    size = (int(BASE_W * scale), int(BASE_H * scale))
    screen.fill((0, 0, 0))
    pos = ((sw - size[0]) // 2, (sh - size[1]) // 2)
    if size == (BASE_W, BASE_H):
        screen.blit(canvas, pos)
    else:
        screen.blit(pygame.transform.smoothscale(canvas, size), pos)


def main():
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    pygame.display.set_caption("Starship Math  -  State Pattern")
    info = pygame.display.Info()
    win_size = (min(1600, info.current_w - 100), min(900, info.current_h - 120))
    screen = pygame.display.set_mode(win_size, pygame.RESIZABLE)
    canvas = pygame.Surface((BASE_W, BASE_H))
    game = Game()
    clock = pygame.time.Clock()
    fullscreen = False

    while True:
        dt = min(clock.tick(FPS) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    screen = (pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if fullscreen
                              else pygame.display.set_mode(win_size, pygame.RESIZABLE))
                    continue
            game.handle_event(event)

        game.update(dt)
        game.draw(canvas)
        present(screen, canvas)
        pygame.display.flip()


if __name__ == "__main__":
    main()
