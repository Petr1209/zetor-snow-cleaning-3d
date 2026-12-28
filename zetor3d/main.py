"""
Zetor 7245 — Odklízení sněhu 3D
Plnohodnotná 3D hra s deformovatelným sněhem, zadní radlicí na tříbodovém závěsu
a procedurálním zvukem motoru. Vytvořeno pomocí Pygame + PyOpenGL + NumPy.
"""

from __future__ import annotations

import math
import random
import sys
import numpy as np
import pygame
from pygame.locals import (
    DOUBLEBUF,
    OPENGL,
    RESIZABLE,
    QUIT,
    KEYDOWN,
    KEYUP,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    MOUSEWHEEL,
    VIDEORESIZE,
    K_w, K_s, K_a, K_d,
    K_UP, K_DOWN, K_LEFT, K_RIGHT,
    K_q, K_e, K_SPACE, K_c, K_r, K_b, K_l, K_m,
    K_RETURN, K_ESCAPE, K_1, K_2, K_3,
)
from OpenGL.GL import *
from OpenGL.GLU import *
from procedural import ProceduralAssets
from engine_fx import EpicFX


# =============================================================================
# Konstanty světa a mřížky sněhu
# =============================================================================
WORLD_W = 48.0   # metry (osa X: -24 .. +24)
WORLD_D = 32.0   # metry (osa Z: -16 .. +16)
HALF_W = WORLD_W * 0.5
HALF_D = WORLD_D * 0.5

GRID_X = 96      # rozlišení sítě sněhu (X)
GRID_Z = 64      # rozlišení sítě sněhu (Z)
CELL_X = WORLD_W / (GRID_X - 1)
CELL_Z = WORLD_D / (GRID_Z - 1)

CLEAN_THRESHOLD = 0.065  # výška sněhu (m) považovaná za vyčištěnou
MAX_SNOW = 0.92          # maximální výška nahrnutého mantinelu (m)


# =============================================================================
# Definice úrovní (3 české zimní mapy)
# =============================================================================
LEVELS = [
    {
        "name": "1. Dvůr u statku",
        "goal": 85,
        "par_time": 100,
        "dusk": 0.15,
        "snow_rate": 0.0004,
        "start": (-14.0, 0.0, 0.0),  # (x, z, yaw_rad; 0 = směr +X)
        "sky": (0.58, 0.72, 0.88),
        "zones": [
            (-21.0, -4.5, 42.0, 9.0, "asphalt"),
            (-8.5, -11.0, 17.0, 7.0, "cobble"),
            (-5.0, 4.0, 10.0, 8.0, "cobble"),
        ],
        "obstacles": [
            {"kind": "building", "x": -19.5, "z": -14.2, "w": 10.5, "d": 5.8, "h": 4.4, "roof": (0.58, 0.16, 0.13), "wall": (0.78, 0.75, 0.68)},
            {"kind": "building", "x": 9.5, "z": -14.0, "w": 11.0, "d": 5.5, "h": 4.6, "roof": (0.42, 0.25, 0.15), "wall": (0.86, 0.82, 0.74)},
            {"kind": "building", "x": 7.5, "z": 6.8, "w": 9.0, "d": 5.4, "h": 3.4, "roof": (0.28, 0.34, 0.42), "wall": (0.68, 0.70, 0.72)},
            {"kind": "woodpile", "x": -17.5, "z": 7.4, "w": 6.2, "d": 2.4, "h": 1.4},
            {"kind": "tree", "x": -6.8, "z": -13.2, "s": 1.15},
            {"kind": "tree", "x": 6.8, "z": -13.0, "s": 1.05},
            {"kind": "tree", "x": -8.2, "z": 9.8, "s": 1.2},
            {"kind": "tree", "x": 19.8, "z": 9.2, "s": 1.25},
            {"kind": "tree", "x": 21.2, "z": -9.2, "s": 1.0},
            {"kind": "lamp", "x": -9.5, "z": -5.0},
            {"kind": "lamp", "x": 9.5, "z": -5.0},
            {"kind": "lamp", "x": -5.5, "z": 5.2},
        ],
        "drifts": [
            (0.0, 0.0, 6.2, 3.2, 0.42),
            (11.5, 0.3, 5.2, 3.4, 0.38),
            (0.0, -7.8, 5.6, 2.6, 0.35),
        ],
    },
    {
        "name": "2. Obecní cesta",
        "goal": 86,
        "par_time": 120,
        "dusk": 0.36,
        "snow_rate": 0.0007,
        "start": (-16.0, 5.8, -0.05),
        "sky": (0.32, 0.44, 0.62),
        "zones": [
            (-22.0, 2.2, 44.0, 7.2, "asphalt"),
            (-4.2, -10.5, 7.6, 13.5, "asphalt"),
            (-17.5, -12.0, 35.0, 6.2, "asphalt"),
            (5.8, -2.5, 8.8, 5.4, "cobble"),
        ],
        "obstacles": [
            {"kind": "building", "x": -20.0, "z": -4.6, "w": 9.0, "d": 5.2, "h": 4.2, "roof": (0.50, 0.18, 0.12), "wall": (0.85, 0.78, 0.66)},
            {"kind": "building", "x": 11.8, "z": -5.0, "w": 9.4, "d": 5.4, "h": 4.3, "roof": (0.36, 0.24, 0.18), "wall": (0.80, 0.79, 0.74)},
            {"kind": "building", "x": -9.8, "z": -3.2, "w": 3.4, "d": 2.6, "h": 2.5, "roof": (0.22, 0.28, 0.36), "wall": (0.45, 0.50, 0.58)},
            {"kind": "car", "x": 9.8, "z": 0.2, "angle": 0.0, "color": (0.20, 0.65, 0.90)},
            {"kind": "tree", "x": -21.0, "z": -12.5, "s": 1.15},
            {"kind": "tree", "x": 20.5, "z": -12.0, "s": 1.2},
            {"kind": "tree", "x": -12.0, "z": 12.2, "s": 1.1},
            {"kind": "tree", "x": 0.5, "z": 12.5, "s": 1.25},
            {"kind": "tree", "x": 14.0, "z": 12.0, "s": 1.1},
            {"kind": "lamp", "x": -5.0, "z": 1.8},
            {"kind": "lamp", "x": 5.0, "z": -5.6},
            {"kind": "lamp", "x": 15.0, "z": 1.8},
        ],
        "drifts": [
            (-0.4, -3.5, 4.4, 4.2, 0.44),
            (11.0, 5.8, 6.2, 3.0, 0.40),
            (-9.0, -8.8, 5.5, 2.8, 0.36),
            (9.5, -8.8, 5.5, 2.8, 0.38),
        ],
    },
    {
        "name": "3. Parkoviště u hospody",
        "goal": 88,
        "par_time": 135,
        "dusk": 0.54,
        "snow_rate": 0.0009,
        "start": (-15.0, 0.0, 0.0),
        "sky": (0.16, 0.23, 0.38),
        "zones": [
            (-20.0, -9.0, 40.0, 21.0, "asphalt"),
        ],
        "obstacles": [
            {"kind": "building", "x": -7.5, "z": -15.2, "w": 15.0, "d": 5.2, "h": 4.8, "roof": (0.55, 0.14, 0.14), "wall": (0.86, 0.80, 0.68)},
            {"kind": "island", "x": -11.8, "z": -3.6, "w": 6.2, "d": 2.1},
            {"kind": "island", "x": 5.6, "z": -3.6, "w": 6.2, "d": 2.1},
            {"kind": "island", "x": -3.1, "z": 5.2, "w": 6.2, "d": 2.1},
            {"kind": "car", "x": -8.8, "z": -6.6, "angle": 0.0, "color": (0.90, 0.72, 0.12)},
            {"kind": "car", "x": 8.8, "z": -6.6, "angle": 0.0, "color": (0.78, 0.82, 0.86)},
            {"kind": "car", "x": 15.6, "z": 7.6, "angle": math.pi * 0.5, "color": (0.82, 0.18, 0.18)},
            {"kind": "tree", "x": -17.5, "z": -12.6, "s": 1.2},
            {"kind": "tree", "x": -11.0, "z": -12.4, "s": 1.05},
            {"kind": "tree", "x": 11.0, "z": -12.4, "s": 1.1},
            {"kind": "tree", "x": 17.5, "z": -12.6, "s": 1.25},
            {"kind": "tree", "x": -14.0, "z": 13.8, "s": 1.1},
            {"kind": "tree", "x": 14.0, "z": 13.8, "s": 1.15},
            {"kind": "lamp", "x": -8.7, "z": -2.5},
            {"kind": "lamp", "x": 8.7, "z": -2.5},
            {"kind": "lamp", "x": 0.0, "z": 6.2},
        ],
        "drifts": [
            (0.0, 0.0, 6.2, 3.4, 0.45),
            (-12.2, 6.2, 5.2, 3.5, 0.42),
            (12.2, 0.5, 4.8, 3.8, 0.42),
            (0.0, -6.5, 6.4, 2.4, 0.36),
        ],
    },
]


# =============================================================================
# Procedurální zvuk (Zetor diesel + škrábání sněhu + klakson/cvaknutí radlice)
# =============================================================================
class SoundEngine:
    def __init__(self) -> None:
        self.enabled = True
        self.ready = False
        self.engine_ch = None
        self.scrape_ch = None
        self.engine_snd = None
        self.scrape_snd = None
        self.clank_up = None
        self.clank_down = None
        self.win_snd = None
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            sr = 22050
            # Zetor 4-válec diesel idle smyčka
            dur = 1.0
            t = np.linspace(0, dur, int(sr * dur), endpoint=False)
            chug = 0.55 + 0.45 * np.sin(2 * np.pi * 8.0 * t)
            wave = (
                0.55 * np.sin(2 * np.pi * 46 * t)
                + 0.30 * np.sin(2 * np.pi * 92 * t)
                + 0.15 * np.sin(2 * np.pi * 138 * t)
            ) * chug
            wave = np.clip(wave * 0.42, -1, 1)
            self.engine_snd = pygame.mixer.Sound(buffer=(wave * 32767).astype(np.int16).tobytes())

            # Škrábání sněhu
            rng = np.random.default_rng(42)
            noise = rng.uniform(-1, 1, int(sr * 1.0))
            # Jednoduchý low-pass filtr pro měkký zvuk sněhu
            kernel = np.ones(9) / 9.0
            smooth = np.convolve(noise, kernel, mode="same")
            smooth = np.clip(smooth * 0.55, -1, 1)
            self.scrape_snd = pygame.mixer.Sound(buffer=(smooth * 32767).astype(np.int16).tobytes())

            # Hydraulické cvaknutí radlice
            self.clank_down = self._make_beep(220, 0.09, 0.25)
            self.clank_up = self._make_beep(340, 0.09, 0.22)
            self.win_snd = self._make_fanfare()

            self.engine_ch = pygame.mixer.Channel(0)
            self.scrape_ch = pygame.mixer.Channel(1)
            self.engine_ch.play(self.engine_snd, loops=-1)
            self.scrape_ch.play(self.scrape_snd, loops=-1)
            self.engine_ch.set_volume(0.0)
            self.scrape_ch.set_volume(0.0)
            self.ready = True
        except Exception:
            self.ready = False

    def _make_beep(self, freq: float, dur: float, vol: float):
        sr = 22050
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        env = np.exp(-t * 28.0)
        w = np.sin(2 * np.pi * freq * t) * env * vol
        return pygame.mixer.Sound(buffer=(np.clip(w, -1, 1) * 32767).astype(np.int16).tobytes())

    def _make_fanfare(self):
        sr = 22050
        parts = []
        for f in (523.25, 659.25, 783.99, 1046.5):
            dur = 0.14
            t = np.linspace(0, dur, int(sr * dur), endpoint=False)
            env = np.exp(-t * 8.0)
            parts.append(np.sin(2 * np.pi * f * t) * env * 0.25)
        w = np.concatenate(parts)
        return pygame.mixer.Sound(buffer=(np.clip(w, -1, 1) * 32767).astype(np.int16).tobytes())

    def update(self, active: bool, rpm: float, push_intensity: float) -> None:
        if not self.ready:
            return
        if not self.enabled or not active:
            self.engine_ch.set_volume(0.0)
            self.scrape_ch.set_volume(0.0)
            return
        self.engine_ch.set_volume(0.14 + rpm * 0.22)
        self.scrape_ch.set_volume(min(0.45, push_intensity * 0.42))

    def play_plow(self, down: bool) -> None:
        if self.ready and self.enabled:
            (self.clank_down if down else self.clank_up).play()

    def play_win(self) -> None:
        if self.ready and self.enabled:
            self.win_snd.play()


# =============================================================================
# 3D pomocné kreslicí funkce
# =============================================================================
def draw_box(sx: float, sy: float, sz: float) -> None:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    glBegin(GL_QUADS)
    # přední (+Z)
    glNormal3f(0, 0, 1)
    glVertex3f(-hx, -hy, hz); glVertex3f(hx, -hy, hz); glVertex3f(hx, hy, hz); glVertex3f(-hx, hy, hz)
    # zadní (-Z)
    glNormal3f(0, 0, -1)
    glVertex3f(hx, -hy, -hz); glVertex3f(-hx, -hy, -hz); glVertex3f(-hx, hy, -hz); glVertex3f(hx, hy, -hz)
    # horní (+Y)
    glNormal3f(0, 1, 0)
    glVertex3f(-hx, hy, hz); glVertex3f(hx, hy, hz); glVertex3f(hx, hy, -hz); glVertex3f(-hx, hy, -hz)
    # dolní (-Y)
    glNormal3f(0, -1, 0)
    glVertex3f(-hx, -hy, -hz); glVertex3f(hx, -hy, -hz); glVertex3f(hx, -hy, hz); glVertex3f(-hx, -hy, hz)
    # pravá (+X)
    glNormal3f(1, 0, 0)
    glVertex3f(hx, -hy, hz); glVertex3f(hx, -hy, -hz); glVertex3f(hx, hy, -hz); glVertex3f(hx, hy, hz)
    # levá (-X)
    glNormal3f(-1, 0, 0)
    glVertex3f(-hx, -hy, -hz); glVertex3f(-hx, -hy, hz); glVertex3f(-hx, hy, hz); glVertex3f(-hx, hy, -hz)
    glEnd()


def draw_cylinder(radius: float, length: float, segs: int = 16) -> None:
    """Válec vycentrovaný kolem osy Z."""
    hl = length * 0.5
    # Plášť
    glBegin(GL_QUAD_STRIP)
    for i in range(segs + 1):
        a = (2.0 * math.pi * i) / segs
        nx, ny = math.cos(a), math.sin(a)
        glNormal3f(nx, ny, 0)
        glVertex3f(nx * radius, ny * radius, -hl)
        glVertex3f(nx * radius, ny * radius, hl)
    glEnd()
    # Víčka
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, 0, 1)
    glVertex3f(0, 0, hl)
    for i in range(segs + 1):
        a = (2.0 * math.pi * i) / segs
        glVertex3f(math.cos(a) * radius, math.sin(a) * radius, hl)
    glEnd()
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, 0, -1)
    glVertex3f(0, 0, -hl)
    for i in range(segs, -1, -1):
        a = (2.0 * math.pi * i) / segs
        glVertex3f(math.cos(a) * radius, math.sin(a) * radius, -hl)
    glEnd()


def draw_cone(radius: float, height: float, segs: int = 12) -> None:
    """Kužel stojící na Y=0, špička v Y=height."""
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, 1, 0)
    glVertex3f(0, height, 0)
    for i in range(segs + 1):
        a = (2.0 * math.pi * i) / segs
        nx, nz = math.cos(a), math.sin(a)
        glNormal3f(nx * 0.85, 0.52, nz * 0.85)
        glVertex3f(nx * radius, 0, nz * radius)
    glEnd()
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, -1, 0)
    glVertex3f(0, 0, 0)
    for i in range(segs, -1, -1):
        a = (2.0 * math.pi * i) / segs
        glVertex3f(math.cos(a) * radius, 0, math.sin(a) * radius)
    glEnd()


# =============================================================================
# Hlavní třída hry
# =============================================================================
class ZetorSnowGame3D:
    CAMERA_NAMES = [
        "Za traktorem",
        "Pohled na radlici",
        "Taktická shora",
        "Z kabiny",
    ]

    def __init__(self) -> None:
        pygame.init()
        self.win_w, self.win_h = 1280, 720
        pygame.display.set_caption("Zetor 7245 — Odklízení sněhu 3D")
        pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 2)
        try:
            self.screen = pygame.display.set_mode((self.win_w, self.win_h), DOUBLEBUF | OPENGL | RESIZABLE)
        except Exception:
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 0)
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 0)
            self.screen = pygame.display.set_mode((self.win_w, self.win_h), DOUBLEBUF | OPENGL | RESIZABLE)

        self.clock = pygame.time.Clock()
        self.sound = SoundEngine()

        # Písma pro 2D HUD texturu
        self.font_xs = pygame.font.SysFont("Segoe UI", 14, bold=True)
        self.font_sm = pygame.font.SysFont("Segoe UI", 17, bold=True)
        self.font_md = pygame.font.SysFont("Segoe UI", 24, bold=True)
        self.font_lg = pygame.font.SysFont("Segoe UI", 42, bold=True)
        self.hud_tex = glGenTextures(1)
        self.hud_surf = pygame.Surface((self.win_w, self.win_h), pygame.SRCALPHA)

        # OpenGL nastavení
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_NORMALIZE)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_LIGHT1)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glShadeModel(GL_SMOOTH)
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogf(GL_FOG_START, 32.0)
        glFogf(GL_FOG_END, 92.0)

        # Procedurální 3D modely (kompilované do OpenGL display listů)
        self.assets = ProceduralAssets()
        # Epic GLSL shadery, horský horizont, kontaktní stíny a objemová světla
        self.fx = EpicFX()

        # Předpočítané souřadnice a indexy pro 3D síť sněhu
        xs = np.linspace(-HALF_W, HALF_W, GRID_X, dtype=np.float32)
        zs = np.linspace(-HALF_D, HALF_D, GRID_Z, dtype=np.float32)
        self.gx, self.gz = np.meshgrid(xs, zs)  # (GRID_Z, GRID_X)
        self.verts = np.zeros((GRID_Z, GRID_X, 3), dtype=np.float32)
        self.verts[:, :, 0] = self.gx
        self.verts[:, :, 2] = self.gz
        self.norms = np.zeros((GRID_Z, GRID_X, 3), dtype=np.float32)
        self.norms[:, :, 1] = 1.0
        self.colors = np.ones((GRID_Z, GRID_X, 3), dtype=np.float32)

        idx_list = []
        for r in range(GRID_Z - 1):
            for c in range(GRID_X - 1):
                i0 = r * GRID_X + c
                i1 = i0 + 1
                i2 = i0 + GRID_X
                i3 = i2 + 1
                idx_list.extend([i0, i2, i1, i1, i2, i3])
        self.indices = np.array(idx_list, dtype=np.uint32)

        # Datové mřížky
        self.snow = np.zeros((GRID_Z, GRID_X), dtype=np.float32)
        self.tracks = np.zeros((GRID_Z, GRID_X), dtype=np.float32)
        self.target_mask = np.zeros((GRID_Z, GRID_X), dtype=bool)
        self.blocked_mask = np.zeros((GRID_Z, GRID_X), dtype=bool)
        self.base_color = np.zeros((GRID_Z, GRID_X, 3), dtype=np.float32)
        self.mesh_dirty = True

        # Herní stav
        self.state = "title"  # "title" | "playing" | "won"
        self.level_idx = 0
        self.level = LEVELS[0]
        self.elapsed = 0.0
        self.cleared_pct = 0
        self.target_count = 1
        self.beacon_on = True
        self.lights_on = True
        self.beacon_phase = 0.0
        self.title_orbit = 0.0
        self.toast_msg = ""
        self.toast_timer = 0.0

        # Kamera
        self.cam_mode = 0
        self.orbit_yaw = 0.0
        self.orbit_pitch = 0.42
        self.orbit_dist = 12.5
        self.dragging = False
        self.last_mouse = (0, 0)
        self.cam_pos = np.array([-22.0, 7.0, 10.0], dtype=np.float32)
        self.cam_look = np.array([-14.0, 1.0, 0.0], dtype=np.float32)

        # Traktor Zetor 7245 + odpružení
        self.tx = 0.0
        self.tz = 0.0
        self.yaw = 0.0
        self.speed = 0.0
        self.steer = 0.0
        self.wheel_spin = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.ride_y = 0.0
        self.cam_shake = 0.0
        self.turbo_on = False
        self.plow_down = True
        self.plow_lift = 0.0   # 0 dole, 1 nahoře
        self.plow_angle = 0.0  # rad
        self.push_intensity = 0.0
        self.rpm = 0.0
        self.smoke_timer = 0.0
        self.chimney_timer = 0.0
        self.track_timer = 0.0
        self.progress_timer = 0.0
        self.sim_time = 0.0
        self.sparks: list[list[float]] = []

        # Částice
        self.snowflakes = np.zeros((420, 3), dtype=np.float32)
        self.snowflakes[:, 0] = np.random.uniform(-HALF_W, HALF_W, 420)
        self.snowflakes[:, 1] = np.random.uniform(0.0, 18.0, 420)
        self.snowflakes[:, 2] = np.random.uniform(-HALF_D, HALF_D, 420)
        self.spray: list[list[float]] = []   # [x,y,z,vx,vy,vz,life,maxlife,size]
        self.smoke: list[list[float]] = []

        # Klikací oblasti pro menu/tlačítka
        self.ui_buttons: list[tuple[pygame.Rect, str]] = []

        self.load_level(0)

    # -------------------------------------------------------------------------
    # Načtení úrovně a generování terénu + sněhu
    # -------------------------------------------------------------------------
    def load_level(self, idx: int) -> None:
        self.level_idx = idx % len(LEVELS)
        self.level = LEVELS[self.level_idx]
        self.elapsed = 0.0
        self.cleared_pct = 0
        self.spray.clear()
        self.smoke.clear()
        self.sparks.clear()

        sx, sz, syaw = self.level["start"]
        self.tx, self.tz, self.yaw = sx, sz, syaw
        self.speed = 0.0
        self.steer = 0.0
        self.plow_down = True
        self.plow_lift = 0.0
        self.plow_angle = 0.0
        self.push_intensity = 0.0
        self.rpm = 0.0

        self.tracks.fill(0.0)
        self.target_mask.fill(False)
        self.blocked_mask.fill(False)

        # Podkladové barvy mimo silnici (zimní země / tráva pod sněhem)
        checker = ((np.floor(self.gx * 1.4) + np.floor(self.gz * 1.4)) % 2) * 0.03
        self.base_color[:, :, 0] = 0.22 + checker
        self.base_color[:, :, 1] = 0.27 + checker
        self.base_color[:, :, 2] = 0.30 + checker

        # Zóny (asfalt / dlažba)
        for zx, zz, zw, zd, ztype in self.level["zones"]:
            m = (self.gx >= zx) & (self.gx <= zx + zw) & (self.gz >= zz) & (self.gz <= zz + zd)
            self.target_mask |= m
            if ztype == "asphalt":
                noise = ((np.sin(self.gx * 3.7 + self.gz * 2.1) * 0.5 + 0.5) * 0.04)
                self.base_color[m, 0] = 0.14 + noise[m]
                self.base_color[m, 1] = 0.16 + noise[m]
                self.base_color[m, 2] = 0.19 + noise[m]
            else:
                cobble = ((np.floor(self.gx * 2.6) + np.floor(self.gz * 2.6)) % 2) * 0.06
                self.base_color[m, 0] = 0.24 + cobble[m]
                self.base_color[m, 1] = 0.26 + cobble[m]
                self.base_color[m, 2] = 0.30 + cobble[m]

        # Překážky maska
        for o in self.level["obstacles"]:
            k = o["kind"]
            if k in ("building", "woodpile", "island"):
                m = (
                    (self.gx >= o["x"] - 0.3) & (self.gx <= o["x"] + o["w"] + 0.3)
                    & (self.gz >= o["z"] - 0.3) & (self.gz <= o["z"] + o["d"] + 0.3)
                )
                self.blocked_mask |= m
            elif k == "tree":
                r = 0.9 * o["s"]
                m = ((self.gx - o["x"]) ** 2 + (self.gz - o["z"]) ** 2) <= r * r
                self.blocked_mask |= m
            elif k == "car":
                r = 1.15
                m = ((self.gx - o["x"]) ** 2 + (self.gz - o["z"]) ** 2) <= r * r
                self.blocked_mask |= m

        self.target_mask &= ~self.blocked_mask
        self.target_count = max(1, int(np.sum(self.target_mask)))

        # Výchozí sněhová pokrývka + závěje
        base_snow = 0.22 + 0.04 * np.sin(self.gx * 0.35 + self.gz * 0.25) + 0.03 * np.cos(self.gx * 0.18 - self.gz * 0.42)
        self.snow = np.where(self.target_mask, base_snow, base_snow + 0.14).astype(np.float32)

        for dx, dz, rx, rz, depth in self.level["drifts"]:
            dist2 = ((self.gx - dx) / rx) ** 2 + ((self.gz - dz) / rz) ** 2
            bell = np.clip(1.0 - dist2, 0.0, 1.0) ** 2
            self.snow += bell * depth

        self.snow = np.clip(self.snow, 0.0, MAX_SNOW)

        # Lehce ujetý sníh pod koly na startu
        d2 = (self.gx - self.tx) ** 2 + (self.gz - self.tz) ** 2
        self.snow = np.where(d2 < 2.2, self.snow * 0.35, self.snow)

        self.mesh_dirty = True
        self.rebuild_snow_mesh()
        self.update_progress()

        if self.state == "playing":
            self.show_toast("Tip: Couvej (S/↓) pro plné hrnutí zadní radlicí • C mění kameru!", 3.5)

    def show_toast(self, msg: str, duration: float = 2.2) -> None:
        self.toast_msg = msg
        self.toast_timer = duration

    # -------------------------------------------------------------------------
    # Přepočet 3D vrcholů, normál a barev deformovatelného sněhu
    # -------------------------------------------------------------------------
    def rebuild_snow_mesh(self) -> None:
        h = self.snow
        self.verts[:, :, 1] = h

        # Vektorizované normály ze sousedních výšek
        dh_dx = np.zeros_like(h)
        dh_dz = np.zeros_like(h)
        dh_dx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / (2.0 * CELL_X)
        dh_dz[1:-1, :] = (h[2:, :] - h[:-2, :]) / (2.0 * CELL_Z)
        nx = -dh_dx
        ny = np.ones_like(h)
        nz = -dh_dz
        inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
        self.norms[:, :, 0] = nx * inv_len
        self.norms[:, :, 1] = ny * inv_len
        self.norms[:, :, 2] = nz * inv_len

        # Barva podle tloušťky sněhu (čistý asfalt -> poprašek -> hluboký sníh -> modravé mantinely)
        snow_alpha = np.clip(h / 0.14, 0.0, 1.0)
        bank = np.clip((h - 0.32) / 0.55, 0.0, 1.0)
        sr = 0.87 + bank * 0.06
        sg = 0.91 + bank * 0.05
        sb = 0.96 + bank * 0.04

        # Jemné modravé stíny stop pneumatik
        tr = np.clip(self.tracks, 0.0, 1.0) * 0.24
        sr -= tr
        sg -= tr * 0.85
        sb -= tr * 0.55

        a = snow_alpha[:, :, None]
        snow_rgb = np.stack([sr, sg, sb], axis=-1)
        self.colors = self.base_color * (1.0 - a) + snow_rgb * a
        self.mesh_dirty = False

    def update_progress(self) -> None:
        clean = int(np.sum((self.snow < CLEAN_THRESHOLD) & self.target_mask))
        self.cleared_pct = int(round((clean / self.target_count) * 100))
        if self.state == "playing" and self.cleared_pct >= self.level["goal"]:
            self.state = "won"
            self.sound.play_win()

    # -------------------------------------------------------------------------
    # Kolize s překážkami
    # -------------------------------------------------------------------------
    def obstacle_hit(self, px: float, pz: float, pad: float = 0.0) -> bool:
        for o in self.level["obstacles"]:
            k = o["kind"]
            if k in ("building", "woodpile", "island"):
                if (
                    o["x"] - pad <= px <= o["x"] + o["w"] + pad
                    and o["z"] - pad <= pz <= o["z"] + o["d"] + pad
                ):
                    return True
            elif k == "tree":
                rr = 0.65 * o["s"] + pad
                if (px - o["x"]) ** 2 + (pz - o["z"]) ** 2 <= rr * rr:
                    return True
            elif k == "car":
                rr = 1.05 + pad
                if (px - o["x"]) ** 2 + (pz - o["z"]) ** 2 <= rr * rr:
                    return True
        return False

    # -------------------------------------------------------------------------
    # Fyzika zadní radlice (tlačení sněhu při couvání i tah dopředu)
    # -------------------------------------------------------------------------
    def get_plow_world(self):
        fx, fz = math.cos(self.yaw), math.sin(self.yaw)
        offset_back = 2.65
        cx = self.tx - fx * offset_back
        cz = self.tz - fz * offset_back
        blade_angle = self.yaw + math.pi * 0.5 + self.plow_angle
        bx, bz = math.cos(blade_angle), math.sin(blade_angle)
        half_w = 1.85
        return cx, cz, bx, bz, blade_angle, half_w

    def apply_plow(self, dt: float) -> None:
        self.push_intensity = max(0.0, self.push_intensity - dt * 4.5)
        if not self.plow_down or abs(self.speed) < 0.25:
            return

        cx, cz, bx, bz, _, half_w = self.get_plow_world()
        fx, fz = math.cos(self.yaw), math.sin(self.yaw)
        move_sign = 1.0 if self.speed >= 0 else -1.0
        mx, mz = fx * move_sign, fz * move_sign
        is_rev = self.speed < 0

        scrape_eff = 0.92 if is_rev else 0.78
        push_dist = 0.85 if is_rev else 0.70

        side_factor = math.sin(self.plow_angle) * (-1.0 if is_rev else 1.0)
        sx_off = bx * side_factor * 0.85
        sz_off = bz * side_factor * 0.85

        moved = 0.0
        samples = 18
        for s in range(samples + 1):
            t = (s / samples) * 2.0 - 1.0
            px = cx + bx * (t * half_w)
            pz = cz + bz * (t * half_w)

            for band in (-0.22, 0.22):
                wx = px + mx * band
                wz = pz + mz * band
                gc = int(round((wx + HALF_W) / CELL_X))
                gr = int(round((wz + HALF_D) / CELL_Z))
                if gc < 1 or gc >= GRID_X - 1 or gr < 1 or gr >= GRID_Z - 1:
                    continue
                if self.blocked_mask[gr, gc]:
                    continue
                h = float(self.snow[gr, gc])
                if h <= 0.02:
                    continue
                take = max(0.0, h - 0.015) * scrape_eff
                self.snow[gr, gc] = h - take
                self.tracks[gr, gc] = max(0.0, self.tracks[gr, gc] - 0.45)
                moved += take
                self.mesh_dirty = True

                # Kam sníh nahrnout -> skutečné 3D mantinely!
                tx = wx + mx * push_dist + sx_off
                tz = wz + mz * push_dist + sz_off
                tc = max(1, min(GRID_X - 2, int(round((tx + HALF_W) / CELL_X))))
                tr = max(1, min(GRID_Z - 2, int(round((tz + HALF_D) / CELL_Z))))
                if not self.blocked_mask[tr, tc]:
                    dep = take * 0.90
                    if self.snow[tr, tc] < MAX_SNOW - 0.12:
                        self.snow[tr, tc] = min(MAX_SNOW, self.snow[tr, tc] + dep * 0.72)
                    # Rozlití do stran
                    bias = 1 if (t + side_factor * 0.9) >= 0 else -1
                    nc = max(1, min(GRID_X - 2, tc + int(round(bx * bias))))
                    nr = max(1, min(GRID_Z - 2, tr + int(round(bz * bias))))
                    if not self.blocked_mask[nr, nc]:
                        self.snow[nr, nc] = min(MAX_SNOW, self.snow[nr, nc] + dep * 0.32)

            # 3D odlétávající sníh z radlice
            if moved > 0.08 and random.random() < (0.35 if is_rev else 0.18):
                vx = mx * random.uniform(1.8, 3.6) + sx_off * 2.2 + random.uniform(-0.8, 0.8)
                vy = random.uniform(1.1, 2.5)
                vz = mz * random.uniform(1.8, 3.6) + sz_off * 2.2 + random.uniform(-0.8, 0.8)
                self.spray.append([px, 0.25, pz, vx, vy, vz, 0.45, 0.45, random.uniform(0.08, 0.15)])

        if moved > 0.02:
            self.push_intensity = min(1.3, moved * 0.42)
            # Přirozený odpor těžkého sněhu (Shift / 4x4 turbo jej překoná lépe)
            res = 0.008 if self.turbo_on else 0.015
            self.speed *= max(0.84, 1.0 - moved * res * dt * 6.0)
            self.cam_shake = min(0.18, self.cam_shake + moved * 0.008)
        elif abs(self.speed) > 2.4 and random.random() < 0.35:
            # Jiskry od ocelového břitu na holém asfaltu
            st = random.uniform(-half_w, half_w)
            spx = cx + bx * st
            spz = cz + bz * st
            self.sparks.append([spx, 0.08, spz, -mx * random.uniform(1.2, 2.8) + random.uniform(-0.8, 0.8), random.uniform(0.6, 1.8), -mz * random.uniform(1.2, 2.8) + random.uniform(-0.8, 0.8), 0.22, 0.22, 0.06])

    def leave_tracks(self) -> None:
        fx, fz = math.cos(self.yaw), math.sin(self.yaw)
        px, pz = -fz, fx
        for ox, oz in [(-0.85, -0.82), (-0.85, 0.82), (0.95, -0.62), (0.95, 0.62)]:
            wx = self.tx + fx * ox + px * oz
            wz = self.tz + fz * ox + pz * oz
            gc = int(round((wx + HALF_W) / CELL_X))
            gr = int(round((wz + HALF_D) / CELL_Z))
            if 0 <= gc < GRID_X and 0 <= gr < GRID_Z:
                if self.snow[gr, gc] > 0.04:
                    self.tracks[gr, gc] = min(1.0, self.tracks[gr, gc] + 0.55)
                    self.snow[gr, gc] = max(0.03, self.snow[gr, gc] * 0.94)
                    self.mesh_dirty = True

    # -------------------------------------------------------------------------
    # Update herní smyčky
    # -------------------------------------------------------------------------
    def sample_snow_height(self, wx: float, wz: float) -> float:
        gc = max(0, min(GRID_X - 1, int(round((wx + HALF_W) / CELL_X))))
        gr = max(0, min(GRID_Z - 1, int(round((wz + HALF_D) / CELL_Z))))
        return float(self.snow[gr, gc])

    def update(self, dt: float) -> None:
        self.sim_time += dt
        self.beacon_phase += dt * 7.5
        self.title_orbit += dt * 0.22
        self.cam_shake = max(0.0, self.cam_shake - dt * 1.1)

        # Kouř z komínů chalup i na úvodní obrazovce
        self.chimney_timer -= dt
        if self.chimney_timer <= 0:
            self.chimney_timer = 0.28
            for o in self.level["obstacles"]:
                if o["kind"] == "building" and random.random() < 0.65:
                    cx = o["x"] + o["w"] * 0.76
                    cz = o["z"] + o["d"] * 0.40
                    cy = o["h"] + 2.85
                    self.smoke.append([cx, cy, cz, random.uniform(-0.35, -0.08), random.uniform(0.9, 1.4), random.uniform(-0.15, 0.2), 2.4, 2.4, 0.28])

        # Padající 3D sníh
        self.snowflakes[:, 1] -= dt * 2.6
        self.snowflakes[:, 0] -= dt * 0.7
        wrap = self.snowflakes[:, 1] < 0.0
        if np.any(wrap):
            n = int(np.sum(wrap))
            self.snowflakes[wrap, 1] = 17.5
            self.snowflakes[wrap, 0] = np.random.uniform(-HALF_W, HALF_W, n)
            self.snowflakes[wrap, 2] = np.random.uniform(-HALF_D, HALF_D, n)
        self.snowflakes[:, 0] = np.where(self.snowflakes[:, 0] < -HALF_W, HALF_W, self.snowflakes[:, 0])

        if self.toast_timer > 0:
            self.toast_timer -= dt

        if self.state != "playing":
            self.sound.update(False, 0.0, 0.0)
            return

        self.elapsed += dt
        keys = pygame.key.get_pressed()
        up = keys[K_w] or keys[K_UP]
        down = keys[K_s] or keys[K_DOWN]
        left = keys[K_a] or keys[K_LEFT]
        right = keys[K_d] or keys[K_RIGHT]

        # Natočení zadní radlice
        if keys[K_q]:
            self.plow_angle = max(-0.55, self.plow_angle - dt * 1.4)
        if keys[K_e]:
            self.plow_angle = min(0.55, self.plow_angle + dt * 1.4)

        # Animace zvedání / spouštění radlice
        target_lift = 0.0 if self.plow_down else 1.0
        self.plow_lift += (target_lift - self.plow_lift) * min(1.0, dt * 9.0)

        # Řízení předních kol
        steer_in = (-1.0 if left else 0.0) + (1.0 if right else 0.0)
        self.steer += (steer_in * 0.58 - self.steer) * min(1.0, dt * 8.5)

        # Plyn / brzda (+ Shift = 4x4 Turbo / Uzávěrka)
        mods = pygame.key.get_mods()
        self.turbo_on = bool(mods & pygame.KMOD_SHIFT)
        accel = 13.5 if self.turbo_on else 9.5
        max_fwd = 9.2 if self.turbo_on else 7.4
        max_rev = -7.0 if self.turbo_on else -5.6
        if up:
            self.speed += accel * dt
        elif down:
            self.speed -= accel * dt
        else:
            self.speed *= math.pow(0.08, dt)
            if abs(self.speed) < 0.08:
                self.speed = 0.0

        self.speed = max(max_rev, min(max_fwd, self.speed))
        self.rpm = min(1.0, abs(self.speed) / 7.4 * 0.75 + (0.28 if (up or down) else 0.05) + (0.18 if self.turbo_on and (up or down) else 0.0))
        self.wheel_spin += self.speed * dt * 1.8

        # Dynamické odpružení podvozku podle skutečné výšky sněhu pod všemi 4 koly
        fx, fz = math.cos(self.yaw), math.sin(self.yaw)
        px, pz = -fz, fx
        h_fl = self.sample_snow_height(self.tx + fx * 1.0 - px * 0.65, self.tz + fz * 1.0 - pz * 0.65)
        h_fr = self.sample_snow_height(self.tx + fx * 1.0 + px * 0.65, self.tz + fz * 1.0 + pz * 0.65)
        h_rl = self.sample_snow_height(self.tx - fx * 0.85 - px * 0.82, self.tz - fz * 0.85 - pz * 0.82)
        h_rr = self.sample_snow_height(self.tx - fx * 0.85 + px * 0.82, self.tz - fz * 0.85 + pz * 0.82)
        avg_h = (h_fl + h_fr + h_rl + h_rr) * 0.25
        accel_kick = (-0.045 if up else (0.04 if down else 0.0)) * (1.2 if self.turbo_on else 1.0)
        target_pitch = (h_fl + h_fr - h_rl - h_rr) * 0.14 + accel_kick
        target_roll = (h_fl + h_rl - h_fr - h_rr) * 0.16 + self.steer * self.speed * 0.012
        self.ride_y += (avg_h * 0.55 - self.ride_y) * min(1.0, dt * 8.0)
        self.pitch += (target_pitch - self.pitch) * min(1.0, dt * 8.0)
        self.roll += (target_roll - self.roll) * min(1.0, dt * 8.0)

        # Kinematička traktoru (zadní náhon, přední zatáčející kola)
        old_x, old_z, old_yaw = self.tx, self.tz, self.yaw
        if abs(self.speed) > 0.03:
            ang_vel = (self.speed / 2.2) * math.tan(self.steer)
            self.yaw += ang_vel * dt
            self.tx += math.cos(self.yaw) * self.speed * dt
            self.tz += math.sin(self.yaw) * self.speed * dt

        # Hranice mapy
        self.tx = max(-HALF_W + 2.2, min(HALF_W - 2.2, self.tx))
        self.tz = max(-HALF_D + 2.2, min(HALF_D - 2.2, self.tz))

        # Kolize přední i zadní části
        fx, fz = math.cos(self.yaw), math.sin(self.yaw)
        if (
            self.obstacle_hit(self.tx + fx * 1.35, self.tz + fz * 1.35, 0.8)
            or self.obstacle_hit(self.tx - fx * 1.35, self.tz - fz * 1.35, 0.8)
        ):
            self.tx, self.tz, self.yaw = old_x, old_z, old_yaw
            self.speed *= -0.18

        # Stopy kol + hrnutí zadní radlicí
        self.track_timer += dt
        if abs(self.speed) > 0.4 and self.track_timer > 0.05:
            self.track_timer = 0.0
            self.leave_tracks()

        self.apply_plow(dt)

        # Jemné postupné sněžení
        if self.level["snow_rate"] > 0:
            rr = np.random.randint(1, GRID_Z - 1, 14)
            cc = np.random.randint(1, GRID_X - 1, 14)
            mask = ~self.blocked_mask[rr, cc] & (self.snow[rr, cc] < 0.42)
            self.snow[rr[mask], cc[mask]] += self.level["snow_rate"]
            if np.any(mask):
                self.mesh_dirty = True

        # Kouř z výfuku
        self.smoke_timer -= dt
        if self.smoke_timer <= 0:
            self.smoke_timer = 0.22 - self.rpm * 0.12
            ex = self.tx + fx * 0.72 - fz * 0.52
            ez = self.tz + fz * 0.72 + fx * 0.52
            self.smoke.append([ex, 2.15, ez, random.uniform(-0.3, 0.3), 1.3, random.uniform(-0.3, 0.3), 1.1, 1.1, 0.14])

        # Aktualizace částic
        for p in self.spray[:]:
            p[6] -= dt
            if p[6] <= 0:
                self.spray.remove(p)
            else:
                p[4] -= 6.5 * dt
                p[0] += p[3] * dt
                p[1] = max(0.05, p[1] + p[4] * dt)
                p[2] += p[5] * dt

        for s in self.smoke[:]:
            s[6] -= dt
            if s[6] <= 0:
                self.smoke.remove(s)
            else:
                s[0] += s[3] * dt
                s[1] += s[4] * dt
                s[2] += s[5] * dt
                s[8] += dt * 0.34

        for sp in self.sparks[:]:
            sp[6] -= dt
            if sp[6] <= 0:
                self.sparks.remove(sp)
            else:
                sp[4] -= 9.0 * dt
                sp[0] += sp[3] * dt
                sp[1] = max(0.03, sp[1] + sp[4] * dt)
                sp[2] += sp[5] * dt

        if self.mesh_dirty:
            self.rebuild_snow_mesh()

        self.progress_timer += dt
        if self.progress_timer > 0.25:
            self.progress_timer = 0.0
            self.update_progress()

        self.sound.update(True, self.rpm, self.push_intensity)

    # -------------------------------------------------------------------------
    # Kamera
    # -------------------------------------------------------------------------
    def setup_camera(self) -> None:
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(52.0, max(1.0, self.win_w) / max(1.0, self.win_h), 0.2, 160.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        if self.state == "title":
            # Filmový nájezd kolem Zetoru a dvora
            ang = self.title_orbit
            px = math.cos(ang) * 20.0
            pz = math.sin(ang) * 16.0
            gluLookAt(px, 9.5, pz, 0.0, 0.8, 0.0, 0.0, 1.0, 0.0)
            return

        fx, fz = math.cos(self.yaw), math.sin(self.yaw)
        if self.cam_mode == 0:
            # Za traktorem (možnost natočit myší)
            a = self.yaw + math.pi + self.orbit_yaw
            d = self.orbit_dist
            h = max(2.2, math.sin(self.orbit_pitch) * d)
            r = math.cos(self.orbit_pitch) * d
            target_pos = np.array([self.tx + math.cos(a) * r, h, self.tz + math.sin(a) * r], dtype=np.float32)
            target_look = np.array([self.tx, 1.0, self.tz], dtype=np.float32)
        elif self.cam_mode == 1:
            # Pohled přímo na zadní radlici při couvání!
            target_pos = np.array([self.tx + fx * 3.8, 4.1, self.tz + fz * 3.8], dtype=np.float32)
            target_look = np.array([self.tx - fx * 3.2, 0.35, self.tz - fz * 3.2], dtype=np.float32)
        elif self.cam_mode == 2:
            # Vysoká taktická kamera
            target_pos = np.array([self.tx - 4.0, 22.0, self.tz + 14.0], dtype=np.float32)
            target_look = np.array([self.tx, 0.0, self.tz], dtype=np.float32)
        else:
            # Z kabiny (nad střechou)
            target_pos = np.array([self.tx - fx * 0.4, 2.75, self.tz - fz * 0.4], dtype=np.float32)
            dir_s = -1.0 if self.speed < -0.5 else 1.0
            target_look = np.array([self.tx + fx * 8.0 * dir_s, 1.2, self.tz + fz * 8.0 * dir_s], dtype=np.float32)

        self.cam_pos += (target_pos - self.cam_pos) * 0.14
        self.cam_look += (target_look - self.cam_look) * 0.18
        sh = self.cam_shake * 0.35
        ox = random.uniform(-sh, sh) if sh > 0.005 else 0.0
        oy = random.uniform(-sh, sh) if sh > 0.005 else 0.0
        gluLookAt(
            float(self.cam_pos[0]) + ox, float(self.cam_pos[1]) + oy, float(self.cam_pos[2]),
            float(self.cam_look[0]), float(self.cam_look[1]), float(self.cam_look[2]),
            0.0, 1.0, 0.0,
        )

    # -------------------------------------------------------------------------
    # Vykreslení celé 3D scény
    # -------------------------------------------------------------------------
    def render_scene(self) -> None:
        sr, sg, sb = self.level["sky"]
        glClearColor(sr, sg, sb, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glFogfv(GL_FOG_COLOR, (sr, sg, sb, 1.0))

        self.setup_camera()

        # Hlavní zimní slunce / obloha
        dusk = self.level["dusk"]
        sun_int = 0.95 - dusk * 0.55
        glLightfv(GL_LIGHT0, GL_POSITION, (18.0, 32.0, 14.0, 0.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (sun_int, sun_int * 0.98, sun_int * 1.02, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.36 - dusk * 0.12, 0.40 - dusk * 0.11, 0.48 - dusk * 0.08, 1.0))

        # Oranžový maják jako bodové světlo nad Zetorem
        if self.beacon_on:
            pulse = 0.45 + 0.55 * max(0.0, math.sin(self.beacon_phase))
            glEnable(GL_LIGHT1)
            glLightfv(GL_LIGHT1, GL_POSITION, (self.tx, 2.8, self.tz, 1.0))
            glLightfv(GL_LIGHT1, GL_DIFFUSE, (1.0 * pulse, 0.48 * pulse, 0.05 * pulse, 1.0))
            glLightf(GL_LIGHT1, GL_LINEAR_ATTENUATION, 0.22)
        else:
            glDisable(GL_LIGHT1)

        # 1. Zasněžený horský horizont + okolní zimní rovina
        self.fx.draw_horizon(self.level["sky"])
        glColor3f(0.84, 0.89, 0.95)
        glBegin(GL_QUADS)
        glNormal3f(0, 1, 0)
        glVertex3f(-120, -0.02, -120)
        glVertex3f(120, -0.02, -120)
        glVertex3f(120, -0.02, 120)
        glVertex3f(-120, -0.02, 120)
        glEnd()

        # 2. Deformovatelná 3D sněhová síť s per-pixel GLSL shaderem
        fx_v, fz_v = math.cos(self.yaw), math.sin(self.yaw)
        b_pulse = 0.45 + 0.55 * max(0.0, math.sin(self.beacon_phase)) if self.beacon_on else 0.0
        b_pos = (self.tx - fx_v * 0.76 - fz_v * 0.38, 2.75 + self.ride_y, self.tz - fz_v * 0.76 + fx_v * 0.38)
        used_shader = self.fx.bind_snow_shader(
            self.cam_pos, b_pos, b_pulse * 1.45, self.level["sky"],
            dusk, self.sim_time, self.lights_on, (self.tx, self.tz), (fx_v, fz_v),
        )
        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_COLOR_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.verts)
        glNormalPointer(GL_FLOAT, 0, self.norms)
        glColorPointer(3, GL_FLOAT, 0, self.colors)
        glDrawElements(GL_TRIANGLES, len(self.indices), GL_UNSIGNED_INT, self.indices)
        glDisableClientState(GL_COLOR_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        if used_shader:
            self.fx.unbind_shader()

        # Kontaktní stín pod Zetorem a zadní radlicí
        self.fx.draw_contact_shadow(self.tx, self.ride_y + 0.05, self.tz, 2.55, 1.55, self.yaw, 0.42)
        pcx, pcz, _, _, bang, _ = self.get_plow_world()
        self.fx.draw_contact_shadow(pcx, 0.06, pcz, 0.55, 2.15, bang - math.pi * 0.5, 0.28)

        # 3. Překážky (chalupy, stodola, smrky, auta, lampy)
        self.render_obstacles()

        # 4. Zetor 7245 + zadní radlice
        self.render_zetor_and_plow()

        # 5. Objemové kužely světlometů, pracovního světla a záře majáku
        self.fx.draw_volumetric_lights(self.tx, self.tz, self.yaw, self.beacon_on, self.beacon_phase, self.lights_on)

        # 6. Částice: odlétávající sníh, jiskry, kouř, padající sníh
        self.render_particles()

    def render_obstacles(self) -> None:
        for o in self.level["obstacles"]:
            k = o["kind"]
            if k == "building":
                x, z, w, d, h = o["x"], o["z"], o["w"], o["d"], o["h"]
                cx, cz = x + w * 0.5, z + d * 0.5
                glPushMatrix()
                glTranslatef(cx, 0.0, cz)
                # Zdi
                glColor3f(*o["wall"])
                glPushMatrix()
                glTranslatef(0.0, h * 0.5, 0.0)
                draw_box(w, h, d)
                glPopMatrix()
                # Sedlová zasněžená střecha
                rw = w * 0.5 + 0.35
                rd = d * 0.5 + 0.35
                ridge = h + 1.85
                glColor3f(*o["roof"])
                glBegin(GL_TRIANGLES)
                # Štíty
                glNormal3f(-1, 0, 0)
                glVertex3f(-rw, h, -rd); glVertex3f(-rw, h, rd); glVertex3f(-rw, ridge, 0)
                glNormal3f(1, 0, 0)
                glVertex3f(rw, h, rd); glVertex3f(rw, h, -rd); glVertex3f(rw, ridge, 0)
                glEnd()
                glBegin(GL_QUADS)
                # Zasněžený svah +Z
                glColor3f(0.92, 0.95, 0.99)
                glNormal3f(0, 0.72, 0.69)
                glVertex3f(-rw, h, rd); glVertex3f(rw, h, rd); glVertex3f(rw, ridge, 0); glVertex3f(-rw, ridge, 0)
                # Svah -Z
                glColor3f(*o["roof"])
                glNormal3f(0, 0.72, -0.69)
                glVertex3f(rw, h, -rd); glVertex3f(-rw, h, -rd); glVertex3f(-rw, ridge, 0); glVertex3f(rw, ridge, 0)
                glEnd()
                # Teplá svítící okna s dřevěným rámem a parapetem
                for wx in np.linspace(-w * 0.34, w * 0.34, 3):
                    glColor3f(0.28, 0.20, 0.14)
                    glPushMatrix()
                    glTranslatef(float(wx), h * 0.48, d * 0.5 + 0.03)
                    draw_box(1.28, 1.18, 0.08)
                    glPopMatrix()
                    glDisable(GL_LIGHTING)
                    glColor3f(1.0, 0.86, 0.52)
                    glPushMatrix()
                    glTranslatef(float(wx), h * 0.48, d * 0.5 + 0.06)
                    draw_box(1.06, 0.96, 0.06)
                    glPopMatrix()
                    glEnable(GL_LIGHTING)
                # Komín na střeše
                glColor3f(0.56, 0.26, 0.22)
                glPushMatrix()
                glTranslatef(w * 0.26, ridge + 0.25, -d * 0.10)
                draw_box(0.85, 1.45, 0.85)
                glColor3f(0.92, 0.95, 0.99)
                glTranslatef(0.0, 0.78, 0.0)
                draw_box(0.98, 0.14, 0.98)
                glPopMatrix()
                glPopMatrix()

            elif k == "tree":
                s = o["s"]
                glPushMatrix()
                glTranslatef(o["x"], 0.0, o["z"])
                glScalef(s, s, s)
                glCallList(self.assets.spruce_tree)
                glPopMatrix()

            elif k == "car":
                glPushMatrix()
                glTranslatef(o["x"], 0.0, o["z"])
                glRotatef(-math.degrees(o["angle"]), 0, 1, 0)
                glColor3f(*o["color"])
                glCallList(self.assets.parked_car)
                glPopMatrix()

            elif k == "island":
                glPushMatrix()
                glTranslatef(o["x"] + o["w"] * 0.5, 0.22, o["z"] + o["d"] * 0.5)
                glColor3f(0.42, 0.46, 0.52)
                draw_box(o["w"], 0.44, o["d"])
                glColor3f(0.92, 0.95, 0.99)
                glTranslatef(0, 0.24, 0)
                draw_box(o["w"] - 0.22, 0.10, o["d"] - 0.22)
                glPopMatrix()

            elif k == "woodpile":
                glPushMatrix()
                glTranslatef(o["x"] + o["w"] * 0.5, o["h"] * 0.5, o["z"] + o["d"] * 0.5)
                glColor3f(0.46, 0.26, 0.12)
                draw_box(o["w"], o["h"], o["d"])
                glColor3f(0.92, 0.95, 0.99)
                glTranslatef(0, o["h"] * 0.5 + 0.06, 0)
                draw_box(o["w"] - 0.1, 0.12, o["d"] - 0.1)
                glPopMatrix()

            elif k == "lamp":
                glPushMatrix()
                glTranslatef(o["x"], 0.0, o["z"])
                glColor3f(0.22, 0.25, 0.30)
                glPushMatrix()
                glTranslatef(0, 2.2, 0)
                draw_box(0.16, 4.4, 0.16)
                glPopMatrix()
                glDisable(GL_LIGHTING)
                glColor3f(1.0, 0.90, 0.55)
                glPushMatrix()
                glTranslatef(0, 4.45, 0)
                draw_box(0.42, 0.28, 0.42)
                glPopMatrix()
                glEnable(GL_LIGHTING)
                glPopMatrix()

    def render_zetor_and_plow(self) -> None:
        glPushMatrix()
        glTranslatef(self.tx, self.ride_y, self.tz)
        glRotatef(-math.degrees(self.yaw), 0, 1, 0)
        glRotatef(math.degrees(self.pitch), 0, 0, 1)
        glRotatef(math.degrees(self.roll), 1, 0, 0)

        # ----- Procedurální karoserie Zetoru 7245 (kapota, kabina, sedačka, zrcátka) -----
        glCallList(self.assets.zetor_chassis)

        # ----- Oblé červené zadní blatníky -----
        for sz in (-0.82, 0.82):
            glPushMatrix()
            glTranslatef(-0.82, 0.76, sz)
            glCallList(self.assets.fender)
            glPopMatrix()

        # ----- Dynamická světla a maják -----
        glDisable(GL_LIGHTING)
        # Přední světlomety
        glColor3f(1.0, 0.96, 0.70) if self.lights_on else glColor3f(0.45, 0.48, 0.52)
        for sz in (-0.30, 0.30):
            glPushMatrix()
            glTranslatef(1.55, 1.24, sz)
            draw_box(0.06, 0.16, 0.18)
            glPopMatrix()
        # Oranžový maják na střeše
        if self.beacon_on:
            p = 0.55 + 0.45 * math.sin(self.beacon_phase)
            glColor3f(1.0, 0.58 * p + 0.2, 0.05)
        else:
            glColor3f(0.55, 0.28, 0.08)
        glPushMatrix()
        glTranslatef(-0.76, 2.62, 0.38)
        draw_box(0.19, 0.20, 0.19)
        glPopMatrix()
        # Zadní světla (bílá couvačka při couvání!)
        glColor3f(1.0, 0.98, 0.75) if self.speed < -0.2 else glColor3f(0.85, 0.12, 0.12)
        for sz in (-0.78, 0.78):
            glPushMatrix()
            glTranslatef(-1.46, 1.38, sz)
            draw_box(0.06, 0.14, 0.20)
            glPopMatrix()
        glEnable(GL_LIGHTING)

        # ----- Procedurální zadní kola se šípovým vzorkem -----
        for sz in (-0.84, 0.84):
            glPushMatrix()
            glTranslatef(-0.82, 0.76, sz)
            glRotatef(math.degrees(-self.wheel_spin * 0.7), 0, 0, 1)
            glCallList(self.assets.rear_wheel)
            glPopMatrix()

        # ----- Procedurální přední řiditelná kola se šípovým vzorkem -----
        for sz in (-0.66, 0.66):
            glPushMatrix()
            glTranslatef(1.02, 0.46, sz)
            glRotatef(-math.degrees(self.steer), 0, 1, 0)
            glRotatef(math.degrees(-self.wheel_spin * 1.15), 0, 0, 1)
            glCallList(self.assets.front_wheel)
            glPopMatrix()

        # =====================================================================
        # Zadní prohnutá radlice na tříbodovém závěsu
        # =====================================================================
        lift_y = self.plow_lift * 0.62

        # Dvě spodní ramena + horní třetí bod
        glColor3f(0.18, 0.20, 0.24)
        for sz in (-0.42, 0.42):
            glPushMatrix()
            glTranslatef(-1.98, 0.46 + lift_y * 0.5, sz)
            glRotatef(lift_y * 28.0, 0, 0, 1)
            draw_box(1.38, 0.10, 0.09)
            glPopMatrix()
        # Středový třetí bod
        glColor3f(0.42, 0.46, 0.52)
        glPushMatrix()
        glTranslatef(-1.96, 0.88 + lift_y * 0.5, 0.0)
        glRotatef(lift_y * 22.0, 0, 0, 1)
        draw_box(1.32, 0.08, 0.08)
        glPopMatrix()

        # Procedurální prohnutá zadní radlice
        glPushMatrix()
        glTranslatef(-2.65, 0.46 + lift_y, 0.0)
        glRotatef(-math.degrees(self.plow_angle), 0, 1, 0)
        glCallList(self.assets.rear_plow)
        glPopMatrix()
        glPopMatrix()

    def render_particles(self) -> None:
        glDisable(GL_LIGHTING)
        # Odlétávající sníh z radlice
        glColor3f(0.96, 0.98, 1.0)
        for p in self.spray:
            glPushMatrix()
            glTranslatef(p[0], p[1], p[2])
            s = p[8] * max(0.2, p[6] / p[7])
            draw_box(s, s, s)
            glPopMatrix()

        # Jiskry od ocelového břitu na holém asfaltu
        glColor3f(1.0, 0.82, 0.22)
        for sp in self.sparks:
            glPushMatrix()
            glTranslatef(sp[0], sp[1], sp[2])
            s = sp[8] * max(0.2, sp[6] / sp[7])
            draw_box(s, s, s)
            glPopMatrix()

        # Kouř z výfuku
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        for s in self.smoke:
            a = max(0.0, s[6] / s[7]) * 0.34
            glColor4f(0.55, 0.58, 0.63, a)
            glPushMatrix()
            glTranslatef(s[0], s[1], s[2])
            sz = s[8]
            draw_box(sz, sz, sz)
            glPopMatrix()
        glDisable(GL_BLEND)

        # Padající vločky sněhu
        glPointSize(2.6)
        glColor3f(1.0, 1.0, 1.0)
        glEnableClientState(GL_VERTEX_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, self.snowflakes)
        glDrawArrays(GL_POINTS, 0, len(self.snowflakes))
        glDisableClientState(GL_VERTEX_ARRAY)
        glEnable(GL_LIGHTING)

    # -------------------------------------------------------------------------
    # 2D HUD překryv přes Pygame Surface -> OpenGL textura
    # -------------------------------------------------------------------------
    def draw_hud(self) -> None:
        surf = self.hud_surf
        surf.fill((0, 0, 0, 0))
        self.ui_buttons.clear()
        w, h = self.win_w, self.win_h

        if self.state == "title":
            # Tmavé překrytí uprostřed
            card_w, card_h = min(560, w - 40), 430
            cx, cy = (w - card_w) // 2, (h - card_h) // 2
            self._draw_panel(surf, pygame.Rect(cx, cy, card_w, card_h), (14, 23, 36, 226), (186, 218, 255, 95))

            badge = pygame.Rect(cx + (card_w - 220) // 2, cy + 24, 220, 26)
            pygame.draw.rect(surf, (217, 38, 38, 255), badge, border_radius=13)
            self._blit_center(surf, self.font_xs, "ZETOR 7245 • 3D EDICE", (255, 255, 255), badge.centerx, badge.centery)

            self._blit_center(surf, self.font_lg, "Odklízení sněhu 3D", (245, 249, 255), cx + card_w // 2, cy + 84)
            self._blit_center(surf, self.font_sm, "Skutečný 3D sníh, zadní radlice a zimní vesnice", (165, 188, 214), cx + card_w // 2, cy + 122)

            # Výběr úrovně
            bw = (card_w - 64 - 16) // 3
            for i, lv in enumerate(LEVELS):
                r = pygame.Rect(cx + 32 + i * (bw + 8), cy + 158, bw, 58)
                sel = i == self.level_idx
                bg = (217, 38, 38, 95) if sel else (255, 255, 255, 20)
                bd = (239, 68, 68, 230) if sel else (255, 255, 255, 55)
                self._draw_panel(surf, r, bg, bd, radius=12)
                num, title = lv["name"].split(". ", 1)
                self._blit_center(surf, self.font_xs, f"Úroveň {num}", (190, 205, 225), r.centerx, r.y + 18)
                self._blit_center(surf, self.font_xs, title, (255, 255, 255), r.centerx, r.y + 39)
                self.ui_buttons.append((r, f"level:{i}"))

            # Ovládání
            ctrl = [
                "WASD / Šipky — jízda (couvání = plné hrnutí)",
                "Mezerník — zadní radlice dolů / nahoru  •  Q / E — natočení",
                "C — změna kamery  •  Myš — otáčení / zoom",
                "B — maják  •  L — světla  •  M — zvuk  •  R — restart",
            ]
            for j, line in enumerate(ctrl):
                self._blit_center(surf, self.font_xs, line, (210, 226, 245), cx + card_w // 2, cy + 244 + j * 22)

            play_r = pygame.Rect(cx + (card_w - 250) // 2, cy + 346, 250, 52)
            pygame.draw.rect(surf, (217, 38, 38, 255), play_r, border_radius=14)
            self._blit_center(surf, self.font_md, "VYRAZIT DO SNĚHU", (255, 255, 255), play_r.centerx, play_r.centery)
            self.ui_buttons.append((play_r, "play"))

        elif self.state == "playing":
            # Levý horní panel — postup
            pr = pygame.Rect(16, 16, 290, 74)
            self._draw_panel(surf, pr, (14, 24, 38, 205), (186, 218, 255, 70))
            surf.blit(self.font_xs.render(self.level["name"], True, (226, 236, 248)), (30, 26))
            pct_t = self.font_md.render(f"{self.cleared_pct} %", True, (56, 189, 248))
            surf.blit(pct_t, (pr.right - pct_t.get_width() - 14, 21))

            bar_bg = pygame.Rect(30, 52, 262, 11)
            pygame.draw.rect(surf, (255, 255, 255, 36), bar_bg, border_radius=6)
            fill_w = int(bar_bg.w * min(1.0, self.cleared_pct / 100.0))
            if fill_w > 0:
                pygame.draw.rect(surf, (34, 197, 94, 255) if self.cleared_pct >= self.level["goal"] else (56, 189, 248, 255), (bar_bg.x, bar_bg.y, fill_w, bar_bg.h), border_radius=6)
            gx = bar_bg.x + int(bar_bg.w * self.level["goal"] / 100.0)
            pygame.draw.line(surf, (253, 224, 71, 255), (gx, bar_bg.y - 2), (gx, bar_bg.bottom + 2), 2)
            surf.blit(self.font_xs.render(f"Cíl: {self.level['goal']} %", True, (165, 185, 210)), (30, 67))

            # Prostřední panel — telemetrie (AAA)
            tr = pygame.Rect(w // 2 - 265, 16, 530, 62)
            self._draw_panel(surf, tr, (14, 24, 38, 210), (186, 218, 255, 75))
            gear = "D" if self.speed > 0.2 else ("R" if self.speed < -0.2 else "N")
            gear_col = (74, 222, 128) if gear == "D" else ((251, 146, 60) if gear == "R" else (203, 213, 225))
            plow_txt = "DOLE" if self.plow_down else "NAHOŘE"
            plow_col = (34, 197, 94) if self.plow_down else (245, 158, 11)
            deg = int(round(math.degrees(self.plow_angle)))
            kmh = int(round(abs(self.speed) * 3.6))
            items = [
                ("RYCHLOST", f"{kmh} km/h", (250, 204, 21) if self.turbo_on else (255, 255, 255)),
                ("ČAS", self._fmt_time(self.elapsed), (255, 255, 255)),
                ("KVALT", gear, gear_col),
                ("RADLICE", plow_txt, plow_col),
                ("ÚHEL", f"{deg}°", (226, 236, 248)),
                ("FPS", f"{int(self.clock.get_fps())}", (125, 211, 252)),
            ]
            step = tr.w // len(items)
            for i, (lbl, val, col) in enumerate(items):
                ix = tr.x + i * step + step // 2
                self._blit_center(surf, self.font_xs, lbl, (150, 172, 198), ix, tr.y + 18)
                self._blit_center(surf, self.font_sm, val, col, ix, tr.y + 42)

            # Mini-mapa vpravo dole
            mm_w, mm_h = 168, 112
            mm = pygame.Rect(w - mm_w - 16, h - mm_h - 16, mm_w, mm_h)
            self._draw_panel(surf, mm, (10, 18, 28, 220), (186, 218, 255, 90), radius=12)
            for r in range(0, GRID_Z, 2):
                py = mm.y + 6 + int((r / GRID_Z) * (mm_h - 12))
                for c in range(0, GRID_X, 2):
                    px = mm.x + 6 + int((c / GRID_X) * (mm_w - 12))
                    if self.blocked_mask[r, c]:
                        col = (130, 58, 48, 255)
                    elif self.target_mask[r, c]:
                        col = (34, 197, 94, 255) if self.snow[r, c] < CLEAN_THRESHOLD else (200, 220, 245, 210)
                    else:
                        col = (70, 92, 118, 140)
                    surf.fill(col, (px, py, 4, 4))
            zx = mm.x + 6 + int(((self.tx + HALF_W) / WORLD_W) * (mm_w - 12))
            zz = mm.y + 6 + int(((self.tz + HALF_D) / WORLD_D) * (mm_h - 12))
            pygame.draw.circle(surf, (239, 68, 68, 255), (zx, zz), 5)
            pygame.draw.circle(surf, (255, 255, 255, 255), (zx, zz), 5, 1)

            # Tlačítko Menu vpravo nahoře
            mr = pygame.Rect(w - 112, 16, 96, 40)
            self._draw_panel(surf, mr, (14, 24, 38, 210), (186, 218, 255, 80), radius=12)
            self._blit_center(surf, self.font_xs, "MENU", (240, 246, 252), mr.centerx, mr.centery)
            self.ui_buttons.append((mr, "menu"))

            # Spodní lišta ovládání
            hint = f"WASD: Jízda  |  Shift: 4x4 Turbo  |  Mezerník: Radlice  |  Q/E: Úhel  |  C: Kamera ({self.CAMERA_NAMES[self.cam_mode]})  |  R: Restart"
            ht = self.font_xs.render(hint, True, (226, 238, 252))
            hr = pygame.Rect((w - ht.get_width() - 32) // 2, h - 40, ht.get_width() + 32, 28)
            self._draw_panel(surf, hr, (12, 20, 32, 185), (186, 218, 255, 55), radius=14)
            surf.blit(ht, (hr.x + 16, hr.y + 5))

            if self.toast_timer > 0 and self.toast_msg:
                tt = self.font_xs.render(self.toast_msg, True, (254, 243, 199))
                tr2 = pygame.Rect((w - tt.get_width() - 32) // 2, 96, tt.get_width() + 32, 32)
                self._draw_panel(surf, tr2, (16, 26, 40, 225), (245, 158, 11, 180), radius=16)
                surf.blit(tt, (tr2.x + 16, tr2.y + 7))

        elif self.state == "won":
            card_w, card_h = 460, 320
            cx, cy = (w - card_w) // 2, (h - card_h) // 2
            self._draw_panel(surf, pygame.Rect(cx, cy, card_w, card_h), (14, 23, 36, 232), (186, 218, 255, 100))
            badge = pygame.Rect(cx + (card_w - 180) // 2, cy + 22, 180, 26)
            pygame.draw.rect(surf, (34, 197, 94, 255), badge, border_radius=13)
            self._blit_center(surf, self.font_xs, "ÚKOL SPLNĚN", (15, 23, 34), badge.centerx, badge.centery)
            self._blit_center(surf, self.font_lg, "Cesta je čistá!", (255, 255, 255), cx + card_w // 2, cy + 82)
            par = self.level["par_time"]
            stars = 3 if self.elapsed <= par else (2 if self.elapsed <= par * 1.35 else 1)
            self._blit_center(surf, self.font_md, "★" * stars + "☆" * (3 - stars), (250, 204, 21), cx + card_w // 2, cy + 128)
            self._blit_center(surf, self.font_sm, f"Vyčištěno: {self.cleared_pct} %   •   Čas: {self._fmt_time(self.elapsed)}", (210, 226, 245), cx + card_w // 2, cy + 174)

            b1 = pygame.Rect(cx + 42, cy + 228, 174, 48)
            b2 = pygame.Rect(cx + 244, cy + 228, 174, 48)
            self._draw_panel(surf, b1, (255, 255, 255, 32), (255, 255, 255, 90), radius=12)
            self._blit_center(surf, self.font_sm, "Hrát znovu", (255, 255, 255), b1.centerx, b1.centery)
            pygame.draw.rect(surf, (217, 38, 38, 255), b2, border_radius=12)
            self._blit_center(surf, self.font_sm, "Další úroveň", (255, 255, 255), b2.centerx, b2.centery)
            self.ui_buttons.append((b1, "replay"))
            self.ui_buttons.append((b2, "next"))

        # Přenos HUD Surface -> OpenGL textura a vykreslení přes celou obrazovku
        raw = pygame.image.tostring(surf, "RGBA", True)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, w, 0, h, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, raw)
        glColor4f(1, 1, 1, 1)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0); glVertex2f(0, 0)
        glTexCoord2f(1, 0); glVertex2f(w, 0)
        glTexCoord2f(1, 1); glVertex2f(w, h)
        glTexCoord2f(0, 1); glVertex2f(0, h)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_FOG)
        glEnable(GL_LIGHTING)
        glEnable(GL_DEPTH_TEST)

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

    @staticmethod
    def _draw_panel(surf, rect: pygame.Rect, fill, border, radius: int = 16) -> None:
        pygame.draw.rect(surf, fill, rect, border_radius=radius)
        pygame.draw.rect(surf, border, rect, width=2, border_radius=radius)

    @staticmethod
    def _blit_center(surf, font, text: str, color, cx: int, cy: int) -> None:
        img = font.render(text, True, color)
        surf.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))

    @staticmethod
    def _fmt_time(sec: float) -> str:
        s = max(0, int(sec))
        return f"{s // 60:02d}:{s % 60:02d}"

    # -------------------------------------------------------------------------
    # Hlavní smyčka a události
    # -------------------------------------------------------------------------
    def handle_click(self, pos: tuple[int, int]) -> None:
        for rect, action in self.ui_buttons:
            if rect.collidepoint(pos):
                if action.startswith("level:"):
                    idx = int(action.split(":")[1])
                    self.load_level(idx)
                elif action == "play":
                    self.state = "playing"
                    self.load_level(self.level_idx)
                elif action == "replay":
                    self.state = "playing"
                    self.load_level(self.level_idx)
                elif action == "next":
                    self.state = "playing"
                    self.load_level((self.level_idx + 1) % len(LEVELS))
                elif action == "menu":
                    self.state = "title"
                return

    def run(self) -> None:
        running = True
        while running:
            dt = min(0.05, self.clock.tick(60) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == QUIT:
                    running = False
                elif ev.type == VIDEORESIZE:
                    self.win_w, self.win_h = max(640, ev.w), max(400, ev.h)
                    self.screen = pygame.display.set_mode((self.win_w, self.win_h), DOUBLEBUF | OPENGL | RESIZABLE)
                    glViewport(0, 0, self.win_w, self.win_h)
                    self.hud_surf = pygame.Surface((self.win_w, self.win_h), pygame.SRCALPHA)
                elif ev.type == MOUSEBUTTONDOWN:
                    if ev.button == 1:
                        self.handle_click(ev.pos)
                        self.dragging = True
                        self.last_mouse = ev.pos
                    elif ev.button == 3:
                        self.dragging = True
                        self.last_mouse = ev.pos
                elif ev.type == MOUSEBUTTONUP:
                    if ev.button in (1, 3):
                        self.dragging = False
                elif ev.type == MOUSEMOTION and self.dragging and self.state == "playing":
                    dx = ev.pos[0] - self.last_mouse[0]
                    dy = ev.pos[1] - self.last_mouse[1]
                    self.last_mouse = ev.pos
                    self.orbit_yaw += dx * 0.008
                    self.orbit_pitch = max(0.18, min(1.25, self.orbit_pitch + dy * 0.007))
                elif ev.type == MOUSEWHEEL:
                    self.orbit_dist = max(6.0, min(26.0, self.orbit_dist - ev.y * 1.1))
                elif ev.type == KEYDOWN:
                    if ev.key == K_ESCAPE:
                        if self.state == "playing":
                            self.state = "title"
                        else:
                            running = False
                    elif self.state == "title":
                        if ev.key in (K_RETURN, K_SPACE):
                            self.state = "playing"
                            self.load_level(self.level_idx)
                        elif ev.key == K_1:
                            self.load_level(0)
                        elif ev.key == K_2:
                            self.load_level(1)
                        elif ev.key == K_3:
                            self.load_level(2)
                    elif self.state == "playing":
                        if ev.key == K_SPACE:
                            self.plow_down = not self.plow_down
                            self.sound.play_plow(self.plow_down)
                            self.show_toast("Zadní radlice spuštěna DOLŮ" if self.plow_down else "Zadní radlice zvednuta NAHORU", 1.4)
                        elif ev.key == K_c:
                            self.cam_mode = (self.cam_mode + 1) % len(self.CAMERA_NAMES)
                            self.show_toast(f"Kamera: {self.CAMERA_NAMES[self.cam_mode]}", 1.5)
                        elif ev.key == K_r:
                            self.load_level(self.level_idx)
                        elif ev.key == K_b:
                            self.beacon_on = not self.beacon_on
                        elif ev.key == K_l:
                            self.lights_on = not self.lights_on
                        elif ev.key == K_m:
                            self.sound.enabled = not self.sound.enabled

            self.update(dt)
            self.render_scene()
            self.draw_hud()
            pygame.display.flip()

        pygame.quit()


if __name__ == "__main__":
    ZetorSnowGame3D().run()
