"""
Car Facade & Proxy - גרסת pygame

משתמש בקבצים הקיימים: CarFacade (גישה מלאה לנהג) ו-CarProxy (צפייה בלבד להורים).
צריך להיות באותה תיקייה עם car_facade.py, car_proxy.py וכל המערכות.

התקנה:  pip install pygame
הרצה:   python pygame_car.py

שליטה (נהג):
    S        - התחל נסיעה          F        - סיים נסיעה
    חץ למעלה - הגבר מהירות         חץ למטה  - האט
    חץ ימינה - פנה ימינה           חץ שמאלה - פנה שמאלה
    F11 - מסך מלא    ESC - יציאה
אפשר גם ללחוץ על הכפתורים עם העכבר.
"""
import contextlib
import io
import math
import random
import sys

import pygame
import pygame.gfxdraw

from car_facade import CarFacade
from car_proxy import CarProxy

try:  # Windows: רינדור ברזולוציה האמיתית של המסך
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

BASE_W, BASE_H = 1920, 1080
FPS = 60
UNIT = 70                        # פיקסלים לכל יחידת GPS

WHITE = (240, 245, 255)
DIM = (140, 155, 185)
CYAN = (80, 210, 255)
GREEN = (90, 235, 140)
ORANGE = (255, 165, 60)
RED = (255, 75, 75)
PANEL_BORDER = (80, 140, 230)

ANGLE = {"North": 0, "East": -90, "South": 180, "West": 90}
COMPASS = {"North": 0, "East": 90, "South": 180, "West": 270}


# ---------------------------------------------------------------- עזרי ציור
def lerp(a, b, t):
    return a + (b - a) * t


def lerp_angle(a, b, t):
    d = (b - a + 180) % 360 - 180
    return a + d * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(x, y, t)) for x, y in zip(c1, c2))


_glow_cache = {}


def blit_glow(surf, pos, radius, color):
    radius = max(2, int(radius) // 2 * 2)
    key = (radius, color)
    sprite = _glow_cache.get(key)
    if sprite is None:
        if len(_glow_cache) > 800:
            _glow_cache.clear()
        sprite = pygame.Surface((radius * 2, radius * 2))
        for i in range(radius, 0, -1):
            k = (1 - i / radius) ** 2
            pygame.draw.circle(sprite, tuple(int(c * k) for c in color), (radius, radius), i)
        _glow_cache[key] = sprite
    surf.blit(sprite, (int(pos[0]) - radius, int(pos[1]) - radius), special_flags=pygame.BLEND_ADD)


def font(size, bold=False):
    return pygame.font.SysFont("segoeui,bahnschrift,arial,dejavusans", size, bold=bold)


def text(surf, s, f, color, pos, anchor="topleft"):
    img = f.render(s, True, color)
    r = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    surf.blit(img, r)
    return r


def panel(surf, rect, border=PANEL_BORDER, alpha=215):
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (12, 18, 34, alpha), s.get_rect(), border_radius=20)
    pygame.draw.rect(s, (*border, 200), s.get_rect(), 2, border_radius=20)
    surf.blit(s, rect.topleft)


def aa_circle(surf, pos, r, color, filled=True):
    x, y = int(pos[0]), int(pos[1])
    if filled:
        pygame.gfxdraw.filled_circle(surf, x, y, int(r), color)
    pygame.gfxdraw.aacircle(surf, x, y, int(r), color)


def thick_arc(surf, center, r, a0, a1, width, color, steps=60):
    """קשת עבה עם קצוות מעוגלים (זוויות במעלות, 0 = ימינה, נגד כיוון השעון)."""
    pts_out, pts_in = [], []
    for i in range(steps + 1):
        a = math.radians(lerp(a0, a1, i / steps))
        pts_out.append((center[0] + math.cos(a) * (r + width / 2), center[1] - math.sin(a) * (r + width / 2)))
        pts_in.append((center[0] + math.cos(a) * (r - width / 2), center[1] - math.sin(a) * (r - width / 2)))
    pts = pts_out + pts_in[::-1]
    pygame.gfxdraw.filled_polygon(surf, pts, color)
    pygame.gfxdraw.aapolygon(surf, pts, color)
    for a in (a0, a1):
        ar = math.radians(a)
        aa_circle(surf, (center[0] + math.cos(ar) * r, center[1] - math.sin(ar) * r), width / 2, color)


# ---------------------------------------------------------------- ציור המכונית
def make_car_sprite():
    """מכונית במבט מלמעלה, פונה למעלה. מצוירת בגודל כפול ומוקטנת - קצוות חלקים."""
    S = 2
    w, h = 64 * S, 120 * S
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    # גלגלים
    for wx in (2 * S, w - 12 * S):
        for wy in (20 * S, h - 42 * S):
            pygame.draw.rect(s, (20, 20, 24), (wx, wy, 10 * S, 24 * S), border_radius=4 * S)
    # גוף
    body = pygame.Rect(7 * S, 4 * S, w - 14 * S, h - 8 * S)
    pygame.draw.rect(s, (205, 40, 55), body, border_radius=20 * S)
    pygame.draw.rect(s, (235, 70, 80), body.inflate(-10 * S, -14 * S), border_radius=16 * S)
    # שמשה קדמית, גג, שמשה אחורית
    pygame.draw.polygon(s, (30, 45, 70), [(15 * S, 36 * S), (w - 15 * S, 36 * S), (w - 19 * S, 52 * S), (19 * S, 52 * S)])
    pygame.draw.rect(s, (175, 30, 45), (17 * S, 52 * S, w - 34 * S, 34 * S), border_radius=6 * S)
    pygame.draw.polygon(s, (30, 45, 70), [(19 * S, 86 * S), (w - 19 * S, 86 * S), (w - 16 * S, 98 * S), (16 * S, 98 * S)])
    pygame.draw.line(s, (120, 170, 220), (20 * S, 40 * S), (30 * S, 40 * S), 2 * S)   # השתקפות
    # פסי מרוץ
    for dx in (-6, 2):
        pygame.draw.rect(s, (250, 250, 250), (w // 2 + dx * S, 8 * S, 4 * S, 26 * S))
    # פנסים
    for x in (13 * S, w - 23 * S):
        pygame.draw.rect(s, (255, 245, 210), (x, 6 * S, 10 * S, 5 * S), border_radius=2 * S)
        pygame.draw.rect(s, (150, 20, 20), (x, h - 11 * S, 10 * S, 5 * S), border_radius=2 * S)
    # מראות
    pygame.draw.rect(s, (175, 30, 45), (2 * S, 40 * S, 7 * S, 6 * S), border_radius=2 * S)
    pygame.draw.rect(s, (175, 30, 45), (w - 9 * S, 40 * S, 7 * S, 6 * S), border_radius=2 * S)
    return pygame.transform.smoothscale(s, (w // S, h // S))


# ---------------------------------------------------------------- כפתור
class Button:
    def __init__(self, rect, label, key_hint, action, color=CYAN):
        self.rect = pygame.Rect(rect)
        self.label, self.key_hint, self.action, self.color = label, key_hint, action, color
        self.flash = 0.0

    def draw(self, surf, f_label, f_hint, hover):
        base = (24, 34, 58) if not hover else (34, 50, 84)
        if self.flash > 0:
            base = lerp_color(base, self.color, self.flash * 0.6)
        pygame.draw.rect(surf, base, self.rect, border_radius=14)
        pygame.draw.rect(surf, self.color, self.rect, 2, border_radius=14)
        if self.key_hint:
            text(surf, self.label, f_label, WHITE, (self.rect.centerx, self.rect.centery - 9), "center")
            text(surf, self.key_hint, f_hint, DIM, (self.rect.centerx, self.rect.centery + 20), "center")
        else:
            text(surf, self.label, f_label, WHITE, self.rect.center, "center")


# ================================================================ האפליקציה
class App:
    def __init__(self):
        self.f_title = font(30, True)
        self.f_big = font(44, True)
        self.f_med = font(26, True)
        self.f_small = font(21)
        self.f_tiny = font(17)

        # --- הדפוסים עצמם: מכונית אמיתית, ו-Proxy שמחזיק את אותה מכונית
        self.car = CarFacade()
        self.viewer = CarProxy(self.car)

        self.car_sprite = make_car_sprite()
        self.map_rect = pygame.Rect(30, 30, 1180, 1020)
        self.map_surf = pygame.Surface(self.map_rect.size, pygame.SRCALPHA)
        self.map_mask = pygame.Surface(self.map_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(self.map_mask, (255, 255, 255, 255), self.map_mask.get_rect(), border_radius=20)

        d = self.car.get_dashboard()
        self.disp_x, self.disp_y = d["x"], d["y"]
        self.cam_x, self.cam_y = d["x"], d["y"]
        self.disp_angle = ANGLE[d["direction"]]
        self.compass_angle = COMPASS[d["direction"]]
        self.needle = 0.0
        self.fuel_disp = d["fuel"]
        self.trail = [(0, 0)]
        self.particles = []
        self.brake_t = 0.0
        self.t = 0.0
        self.log = [("Welcome! Press S to start the drive", CYAN)]

        # Proxy - נתונים שההורים רואים
        self.proxy_fuel, self.proxy_loc = None, None
        self.proxy_poll = 0.0
        self.proxy_msg, self.proxy_msg_color, self.proxy_msg_t = "", WHITE, 0.0

        bx, by, bw, bh, gap = 1268, 432, 194, 72, 13
        self.driver_buttons = [
            Button((bx, by, bw, bh), "Start drive", "S", self.car.start_drive, GREEN),
            Button((bx + bw + gap, by, bw, bh), "Accelerate", "Up", self.car.increase_speed, CYAN),
            Button((bx + 2 * (bw + gap), by, bw, bh), "Finish drive", "F", self.car.finish_drive, RED),
            Button((bx, by + bh + gap, bw, bh), "Turn left", "Left", self.car.turn_left, CYAN),
            Button((bx + bw + gap, by + bh + gap, bw, bh), "Slow down", "Down", self.car.slow_down, ORANGE),
            Button((bx + 2 * (bw + gap), by + bh + gap, bw, bh), "Turn right", "Right", self.car.turn_right, CYAN),
        ]
        self.keymap = {
            pygame.K_s: 0, pygame.K_UP: 1, pygame.K_f: 2,
            pygame.K_LEFT: 3, pygame.K_DOWN: 4, pygame.K_RIGHT: 5,
        }
        self.proxy_buttons = [
            Button((1600, 880, 260, 62), "Try: accelerate", "", self.viewer.increase_speed, RED),
            Button((1600, 955, 260, 62), "Try: turn left", "", self.viewer.turn_left, RED),
        ]
        self.hover = None

    # ----- קריאה ל-Facade, ותפיסת ההדפסות שלו כדי להציג אותן ביומן
    def call_driver(self, index):
        btn = self.driver_buttons[index]
        btn.flash = 1.0
        before = self.car.get_dashboard()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            btn.action()
        for line in buf.getvalue().strip().splitlines():
            bad = line.startswith(("Can't", "Start the", "Out of"))
            self.log.append((line, ORANGE if bad else WHITE))
        self.log = self.log[-5:]
        after = self.car.get_dashboard()
        if (after["x"], after["y"]) != (before["x"], before["y"]):
            self.trail.append((after["x"], after["y"]))
        if btn.action == self.car.slow_down:
            self.brake_t = 0.7
        if btn.action == self.car.increase_speed and after["speed"] > before["speed"]:
            self.exhaust(16)

    def call_proxy_blocked(self, btn):
        btn.flash = 1.0
        try:
            btn.action()
            self.proxy_msg, self.proxy_msg_color = "Allowed?!", ORANGE
        except PermissionError as e:
            self.proxy_msg, self.proxy_msg_color = "PermissionError: access denied", RED
        self.proxy_msg_t = 3.0

    def poll_proxy(self):
        """ההורים מקבלים נתונים רק דרך ה-Proxy (fuel_status ו-location)."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.proxy_fuel = self.viewer.fuel_status()
            self.proxy_loc = self.viewer.location()

    def exhaust(self, n):
        a = math.radians(self.disp_angle)
        bx = math.sin(a) * 60          # מאחורי המכונית
        by = math.cos(a) * 60
        for _ in range(n):
            self.particles.append([bx + random.uniform(-8, 8), by + random.uniform(-8, 8),
                                   math.sin(a) * random.uniform(40, 110) + random.uniform(-25, 25),
                                   math.cos(a) * random.uniform(40, 110) + random.uniform(-25, 25),
                                   random.uniform(0.6, 1.2), 0])

    # ----- קלט
    def to_canvas(self, pos, screen):
        sw, sh = screen.get_size()
        scale = min(sw / BASE_W, sh / BASE_H)
        ox, oy = (sw - BASE_W * scale) / 2, (sh - BASE_H * scale) / 2
        return (pos[0] - ox) / scale, (pos[1] - oy) / scale

    def handle(self, event, screen):
        if event.type == pygame.KEYDOWN and event.key in self.keymap:
            self.call_driver(self.keymap[event.key])
        elif event.type == pygame.MOUSEMOTION:
            p = self.to_canvas(event.pos, screen)
            self.hover = next((b for b in self.driver_buttons + self.proxy_buttons if b.rect.collidepoint(p)), None)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            p = self.to_canvas(event.pos, screen)
            for i, b in enumerate(self.driver_buttons):
                if b.rect.collidepoint(p):
                    self.call_driver(i)
            for b in self.proxy_buttons:
                if b.rect.collidepoint(p):
                    self.call_proxy_blocked(b)

    # ----- עדכון
    def update(self, dt):
        self.t += dt
        d = self.car.get_dashboard()
        k = min(1.0, dt * 5)
        self.disp_x = lerp(self.disp_x, d["x"], k)
        self.disp_y = lerp(self.disp_y, d["y"], k)
        self.cam_x = lerp(self.cam_x, self.disp_x, min(1.0, dt * 3))
        self.cam_y = lerp(self.cam_y, self.disp_y, min(1.0, dt * 3))
        self.disp_angle = lerp_angle(self.disp_angle, ANGLE[d["direction"]], min(1.0, dt * 8))
        self.compass_angle = lerp_angle(self.compass_angle, COMPASS[d["direction"]], min(1.0, dt * 6))
        self.needle = lerp(self.needle, d["speed"], min(1.0, dt * 6))
        self.fuel_disp = lerp(self.fuel_disp, d["fuel"], min(1.0, dt * 4))
        self.brake_t = max(0.0, self.brake_t - dt)
        self.proxy_msg_t = max(0.0, self.proxy_msg_t - dt)
        for b in self.driver_buttons + self.proxy_buttons:
            b.flash = max(0.0, b.flash - dt * 3)
        if d["running"] and random.random() < dt * (3 + d["speed"] / 8):
            self.exhaust(1)
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.96
            p[3] *= 0.96
            p[5] += dt
        self.particles = [p for p in self.particles if p[5] < p[4]]
        self.proxy_poll -= dt
        if self.proxy_poll <= 0:
            self.poll_proxy()
            self.proxy_poll = 0.5

    # ----- ציור
    def world_to_map(self, wx, wy):
        cx, cy = self.map_rect.w / 2, self.map_rect.h / 2
        return cx + (wx - self.cam_x) * UNIT, cy - (wy - self.cam_y) * UNIT

    def draw_map(self):
        m = self.map_surf
        m.fill((26, 40, 34, 255))
        w, h = self.map_rect.size
        # רשת קואורדינטות
        x0 = int(self.cam_x - w / 2 / UNIT) - 1
        x1 = int(self.cam_x + w / 2 / UNIT) + 2
        y0 = int(self.cam_y - h / 2 / UNIT) - 1
        y1 = int(self.cam_y + h / 2 / UNIT) + 2
        for gx in range(x0, x1):
            sx, _ = self.world_to_map(gx, 0)
            major = gx % 5 == 0
            pygame.draw.line(m, (52, 74, 62) if major else (36, 54, 46), (sx, 0), (sx, h), 2 if major else 1)
            if major:
                text(m, str(gx), self.f_tiny, (90, 120, 100), (sx + 4, h - 24))
        for gy in range(y0, y1):
            _, sy = self.world_to_map(0, gy)
            major = gy % 5 == 0
            pygame.draw.line(m, (52, 74, 62) if major else (36, 54, 46), (0, sy), (w, sy), 2 if major else 1)
            if major:
                text(m, str(gy), self.f_tiny, (90, 120, 100), (6, sy + 2))

        # הדרך שנסעת
        pts = [self.world_to_map(x, y) for x, y in self.trail]
        cur = self.world_to_map(self.disp_x, self.disp_y)
        pts.append(cur)
        for width, color in ((56, (70, 74, 82)), (48, (52, 55, 62))):
            if len(pts) > 1:
                pygame.draw.lines(m, color, False, pts, width)
            for p in pts:
                pygame.draw.circle(m, color, (int(p[0]), int(p[1])), width // 2)
        for a, b in zip(pts, pts[1:]):           # קו מקווקו באמצע
            dist = math.hypot(b[0] - a[0], b[1] - a[1])
            for i in range(0, int(dist), 30):
                t0, t1 = i / max(dist, 1), min(1.0, (i + 14) / max(dist, 1))
                pygame.draw.line(m, (230, 200, 90), (lerp(a[0], b[0], t0), lerp(a[1], b[1], t0)),
                                 (lerp(a[0], b[0], t1), lerp(a[1], b[1], t1)), 3)

        # בית בנקודת ההתחלה
        hx, hy = self.world_to_map(0, 0)
        pygame.draw.polygon(m, (90, 170, 255), [(hx, hy - 30), (hx + 22, hy - 10), (hx - 22, hy - 10)])
        pygame.draw.rect(m, (90, 170, 255), (hx - 16, hy - 10, 32, 24))
        text(m, "START (0, 0)", self.f_tiny, (140, 190, 255), (hx, hy + 22), "midtop")

        # עשן מהאגזוז
        for px, py, _, _, life, age in self.particles:
            k = 1 - age / life
            r = int(6 + 14 * (1 - k))
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (170, 175, 185, int(110 * k)), (r, r), r)
            m.blit(s, (cur[0] + px - r, cur[1] + py - r))

        d = self.car.get_dashboard()
        a = math.radians(self.disp_angle)
        fx, fy = -math.sin(a), -math.cos(a)        # כיוון "קדימה" של המכונית על המסך
        # פנסים קדמיים
        if d["running"]:
            for dist, rad in ((80, 46), (130, 60), (185, 70)):
                blit_glow(m, (cur[0] + fx * dist, cur[1] + fy * dist), rad, (60, 58, 40))
        # צל + מכונית
        rot = pygame.transform.rotozoom(self.car_sprite, self.disp_angle, 1.0)
        shadow = rot.copy()
        shadow.fill((0, 0, 0, 90), special_flags=pygame.BLEND_RGBA_MIN)
        m.blit(shadow, shadow.get_rect(center=(cur[0] + 6, cur[1] + 8)))
        m.blit(rot, rot.get_rect(center=cur))
        # אורות בלימה
        if self.brake_t > 0:
            for side in (-1, 1):
                px = cur[0] - fx * 56 + fy * side * 18 * -1
                py = cur[1] - fy * 56 + fx * side * 18
                blit_glow(m, (px, py), 26, (int(200 * min(1, self.brake_t * 2)), 20, 20))

        # תווית מיקום
        text(m, f"({d['x']}, {d['y']})", self.f_small, WHITE, (cur[0], cur[1] - 80), "center")
        # מצפן קטן בפינה
        text(m, "N", self.f_med, WHITE, (w - 44, 26), "center")
        pygame.draw.polygon(m, RED, [(w - 44, 44), (w - 54, 74), (w - 34, 74)])
        text(m, "GPS MAP", self.f_med, (150, 200, 170), (22, 18))

    def draw_gauges(self, c, d):
        # --- מד מהירות
        cx, cy, r = 1420, 255, 128
        thick_arc(c, (cx, cy), r, 225, -45, 14, (40, 50, 76))
        frac = self.needle / 120
        if frac > 0.004:
            col = GREEN if self.needle < 70 else (ORANGE if self.needle < 100 else RED)
            thick_arc(c, (cx, cy), r, 225, 225 - 270 * frac, 14, col)
        for v in range(0, 121, 10):
            a = math.radians(225 - 270 * v / 120)
            inner = r - 26 if v % 20 == 0 else r - 18
            pygame.draw.line(c, WHITE if v % 20 == 0 else DIM,
                             (cx + math.cos(a) * inner, cy - math.sin(a) * inner),
                             (cx + math.cos(a) * (r - 10), cy - math.sin(a) * (r - 10)), 3 if v % 20 == 0 else 2)
            if v % 20 == 0:
                text(c, str(v), self.f_tiny, DIM, (cx + math.cos(a) * (r - 46), cy - math.sin(a) * (r - 46)), "center")
        a = math.radians(225 - 270 * frac)
        tip = (cx + math.cos(a) * (r - 22), cy - math.sin(a) * (r - 22))
        perp = (math.sin(a) * 6, math.cos(a) * 6)
        pygame.gfxdraw.filled_polygon(c, [(cx + perp[0], cy + perp[1]), tip, (cx - perp[0], cy - perp[1])], RED)
        pygame.gfxdraw.aapolygon(c, [(cx + perp[0], cy + perp[1]), tip, (cx - perp[0], cy - perp[1])], RED)
        aa_circle(c, (cx, cy), 14, (60, 70, 96))
        text(c, f"{d['speed']}", self.f_big, WHITE, (cx, cy + 62), "center")
        text(c, "km/h", self.f_tiny, DIM, (cx, cy + 96), "center")

        # --- מד דלק
        fx, fy, fr = 1720, 210, 84
        thick_arc(c, (fx, fy), fr, 180, 0, 12, (40, 50, 76))
        ff = self.fuel_disp / 40
        if ff > 0.004:
            col = GREEN if ff > 0.4 else (ORANGE if ff > 0.15 else RED)
            thick_arc(c, (fx, fy), fr, 180, 180 - 180 * ff, 12, col)
        text(c, "E", self.f_small, RED, (fx - fr, fy + 24), "center")
        text(c, "F", self.f_small, GREEN, (fx + fr, fy + 24), "center")
        text(c, f"{d['fuel']} L", self.f_med, WHITE, (fx, fy - 6), "center")
        text(c, "FUEL", self.f_tiny, DIM, (fx, fy + 24), "center")

        # --- מצפן
        mx, my, mr = 1720, 345, 52
        aa_circle(c, (mx, my), mr, (30, 40, 64))
        aa_circle(c, (mx, my), mr, (90, 110, 150), filled=False)
        for lbl, ang in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
            ra = math.radians(ang)
            text(c, lbl, self.f_tiny, RED if lbl == "N" else DIM,
                 (mx + math.sin(ra) * (mr - 14), my - math.cos(ra) * (mr - 14)), "center")
        ra = math.radians(self.compass_angle)
        tip = (mx + math.sin(ra) * (mr - 26), my - math.cos(ra) * (mr - 26))
        pygame.draw.line(c, CYAN, (mx, my), tip, 4)
        aa_circle(c, tip, 5, CYAN)
        text(c, d["direction"], self.f_small, WHITE, (mx + 72, my), "midleft")

        # --- נורת מנוע
        on = d["running"]
        col = GREEN if on else (90, 96, 110)
        if on:
            blit_glow(c, (1290, 383), 30, (20, 80, 40))
        aa_circle(c, (1290, 383), 10, col)
        text(c, "ENGINE ON" if on else "ENGINE OFF", self.f_small, col, (1310, 383), "midleft")

    def draw(self, canvas):
        canvas.fill((8, 12, 22))
        d = self.car.get_dashboard()

        # מפה
        self.draw_map()
        self.map_surf.blit(self.map_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)   # פינות מעוגלות
        canvas.blit(self.map_surf, self.map_rect.topleft)
        pygame.draw.rect(canvas, PANEL_BORDER, self.map_rect, 2, border_radius=20)

        # לוח הנהג (Facade)
        panel(canvas, (1240, 30, 650, 625), border=GREEN)
        text(canvas, "DRIVER", self.f_title, GREEN, (1268, 46))
        text(canvas, "full access through CarFacade", self.f_small, DIM, (1410, 54))
        self.draw_gauges(canvas, d)
        for b in self.driver_buttons:
            b.draw(canvas, self.f_med, self.f_tiny, b is self.hover)

        # יומן הודעות מה-Facade
        panel(canvas, (1240, 670, 650, 160))
        text(canvas, "CAR MESSAGES", self.f_tiny, DIM, (1268, 682))
        for i, (line, col) in enumerate(self.log[-4:]):
            text(canvas, line, self.f_small, col if i == len(self.log[-4:]) - 1 else lerp_color(col, (40, 50, 70), 0.45),
                 (1268, 708 + i * 29))

        # אפליקציית ההורים (Proxy)
        panel(canvas, (1240, 845, 650, 205), border=ORANGE)
        text(canvas, "PARENTS APP", self.f_title, ORANGE, (1268, 858))
        text(canvas, "view-only through CarProxy", self.f_tiny, DIM, (1268, 896))
        if self.proxy_fuel is not None:
            text(canvas, f"Fuel:  {self.proxy_fuel} L", self.f_med, WHITE, (1268, 930))
            text(canvas, f"Location:  {self.proxy_loc}", self.f_med, WHITE, (1268, 968))
        if self.proxy_msg_t > 0:
            k = min(1.0, self.proxy_msg_t)
            text(canvas, self.proxy_msg, self.f_tiny, lerp_color((12, 18, 34), self.proxy_msg_color, k), (1268, 1014))
        else:
            text(canvas, "fuel_status() + location() allowed", self.f_tiny, (110, 170, 120), (1268, 1014))
        for b in self.proxy_buttons:
            b.draw(canvas, self.f_small, self.f_tiny, b is self.hover)

        text(canvas, "F11 fullscreen  ·  ESC quit", self.f_tiny, (90, 105, 135), (BASE_W - 30, BASE_H - 12), "bottomright")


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
    pygame.init()
    pygame.display.set_caption("Car Facade & Proxy")
    info = pygame.display.Info()
    win_size = (min(1600, info.current_w - 100), min(900, info.current_h - 120))
    screen = pygame.display.set_mode(win_size, pygame.RESIZABLE)
    canvas = pygame.Surface((BASE_W, BASE_H))
    app = App()
    clock = pygame.time.Clock()
    fullscreen = False

    while True:
        dt = min(clock.tick(FPS) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                fullscreen = not fullscreen
                screen = (pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if fullscreen
                          else pygame.display.set_mode(win_size, pygame.RESIZABLE))
                continue
            app.handle(event, screen)
        app.update(dt)
        app.draw(canvas)
        present(screen, canvas)
        pygame.display.flip()


if __name__ == "__main__":
    main()
