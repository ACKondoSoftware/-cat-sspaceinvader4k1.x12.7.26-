"""cat's space invaders

A one-file Space Invaders clone. Move, shoot, and keep the cats off your turf.

    python3 space4k.py

arrows / a d   move
space          fire
p              pause
enter          start
esc            quit
"""

from __future__ import annotations

import array
import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

WIDTH, HEIGHT = 800, 720
TOP_BAR = 68
GROUND_Y = HEIGHT - 32
PLAYER_W, PLAYER_H = 48, 28
INV_W, INV_H = 40, 32
COLS, ROWS = 11, 5
STRIDE_X, STRIDE_Y = 56, 46
STEP_X, STEP_DOWN = 12, 18
FORM_W = (COLS - 1) * STRIDE_X + INV_W
FORM_X = (WIDTH - FORM_W) // 2
FORM_Y = 118

BG = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
MAGENTA = (255, 0, 255)
CYAN = (0, 255, 255)
BUNKER = GREEN
HUD = WHITE
# Cabinet color bands: red saucer, magenta squid, cyan crabs, green octopuses.
ROW_COLORS = (MAGENTA, CYAN, CYAN, GREEN, GREEN)
POINTS = (30, 20, 20, 10, 10)
PX = 3
HI_PATH = Path(__file__).with_name("cat-invaders-highscore.txt")


@dataclass
class Invader:
    x: float
    y: float
    row: int
    col: int


@dataclass
class Bullet:
    x: float
    y: float
    vy: float
    friendly: bool


@dataclass
class Saucer:
    x: float
    y: float
    vx: float


@dataclass
class Floater:
    x: float
    y: float
    text: str
    color: tuple
    life: float = 1.0


@dataclass
class Boom:
    x: float
    y: float
    color: tuple
    age: float = 0.0
    big: bool = False


def tone(freq, ms, vol=0.2, sample_rate=22050, sweep=0.0, noise=False):
    n = max(1, int(sample_rate * ms / 1000))
    amp = int(32767 * vol)
    buf = array.array("h", [0] * n)
    phase = 0.0
    for i in range(n):
        env = 1.0 - i / n
        if noise:
            sample = random.uniform(-1, 1)
        else:
            f = freq + sweep * (i / n)
            phase += 2 * math.pi * f / sample_rate
            sample = 1.0 if math.sin(phase) >= 0 else -1.0
        buf[i] = int(amp * sample * env)
    return pygame.mixer.Sound(buffer=buf.tobytes())


# 16x8 cannon, 16x8 saucer, 12x8 aliens. Two frames, same as the 1978 sprites.
CANNON = (
    "      ##      ",
    "      ##      ",
    "    ######    ",
    "    ######    ",
    "  ##########  ",
    "  ##########  ",
    "##############",
    "##############",
)
SAUCER_SPRITE = (
    "     ######     ",
    "   ##########   ",
    "  ############  ",
    " ## ## ## ## ## ",
    "################",
    "  ##  ##  ##  ##",
    "   ##  ##  ##   ",
    "    #  ##  #    ",
)
SQUID = (
    (
        "    ####    ",
        "  ########  ",
        " ##  ##  ## ",
        "############",
        "  ## ## ##  ",
        " ##  ##  ## ",
        "##        ##",
        "  #      #  ",
    ),
    (
        "    ####    ",
        "  ########  ",
        " ##  ##  ## ",
        "############",
        "##  #  #  ##",
        "  ## ## ##  ",
        " #        # ",
        "#          #",
    ),
)
CRAB = (
    (
        "#          #",
        " #        # ",
        "############",
        "##  ####  ##",
        "############",
        " ########## ",
        "  #      #  ",
        " #        # ",
    ),
    (
        "#          #",
        " #        # ",
        "############",
        "##  ####  ##",
        "############",
        "   ##  ##   ",
        "  #  ##  #  ",
        " #        # ",
    ),
)
OCTOPUS = (
    (
        "  ##    ##  ",
        "############",
        "#### ## ####",
        "############",
        " ########## ",
        "  # #  # #  ",
        " #        # ",
        "  #      #  ",
    ),
    (
        "  ##    ##  ",
        "############",
        "#### ## ####",
        "############",
        " ########## ",
        "   # # # #  ",
        "  #      #  ",
        " #        # ",
    ),
)
ALIENS = (SQUID, CRAB, CRAB, OCTOPUS, OCTOPUS)
EXPLODE = (
    "#  #    #  #",
    "  #  # #  # ",
    " #   # #   #",
    "#  #####   #",
    " # #####  # ",
    "  #  # # #  ",
    " #  #   #  #",
    "#    # #   #",
)
PLUNGER = (
    ("#  ", " # ", "  #", "#  ", " # ", "  #", "#  "),
    ("  #", " # ", "#  ", "  #", " # ", "#  ", "  #"),
    (" # ", "# #", " # ", " # ", "# #", " # ", " # "),
)
# 5x7 glyphs, top row first, high bit is the left pixel.
GLYPHS = {
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b10101, 0b01010),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00010, 0b00100, 0b01000, 0b11111),
    "3": (0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    "<": (0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010),
    ">": (0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000),
    "-": (0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000),
    "'": (0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000),
    "*": (0b00100, 0b10101, 0b01110, 0b00100, 0b01110, 0b10101, 0b00100),
    "?": (0b01110, 0b10001, 0b00001, 0b00010, 0b00100, 0b00000, 0b00100),
    "=": (0b00000, 0b11111, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


def draw_sprite(surf, rows, x, y, color, scale=PX):
    x, y = int(x), int(y)
    for r, row in enumerate(rows):
        py = y + r * scale
        for c, ch in enumerate(row):
            if ch != " " and ch != ".":
                surf.fill(color, (x + c * scale, py, scale, scale))


def draw_alien(surf, x, y, row, frame):
    draw_sprite(surf, ALIENS[row][frame & 1], x + 2, y + 4, ROW_COLORS[row])


def draw_player(surf, x, y):
    draw_sprite(surf, CANNON, x + 3, y + 2, GREEN)


def draw_saucer(surf, x, y):
    draw_sprite(surf, SAUCER_SPRITE, x + 4, y + 2, RED)


def text_width(text, scale=PX):
    return len(text) * 6 * scale


def draw_text(surf, text, x, y, color=WHITE, scale=PX):
    x, y = int(x), int(y)
    for i, ch in enumerate(text.upper()):
        glyph = GLYPHS.get(ch)
        if glyph is None:
            continue
        ox = x + i * 6 * scale
        for r, bits in enumerate(glyph):
            for c in range(5):
                if bits & (1 << (4 - c)):
                    surf.fill(color, (ox + c * scale, y + r * scale, scale, scale))


def bunker_cells(origin_x, origin_y, size=4):
    cells = []
    cols, rows = 22, 16
    for r in range(rows):
        inset = (4, 2, 1)[r] if r < 3 else 0
        for c in range(cols):
            if c < inset or c >= cols - inset:
                continue
            dx = c - (cols / 2 - 0.5)
            dy = r - 11
            if r >= 11 and (dx * dx) / 20 + (dy * dy) / 30 <= 1 and abs(dx) < 5.4:
                continue
            cells.append(pygame.Rect(origin_x + c * size, origin_y + r * size, size, size))
    return cells


def make_bunkers():
    bw = 22 * 4
    gap = (WIDTH - 4 * bw) // 5
    y = HEIGHT - 230
    return [bunker_cells(gap + i * (bw + gap), y) for i in range(4)]


def inv_rect(inv):
    return pygame.Rect(int(inv.x) + 4, int(inv.y) + 2, INV_W - 8, INV_H - 4)


def bullet_rect(b):
    h = 14 if b.friendly else 12
    return pygame.Rect(int(b.x), int(b.y), 4, h)


def saucer_rect(s):
    return pygame.Rect(int(s.x), int(s.y) + 2, 56, 26)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("cat's space invaders")
        icon = pygame.Surface((32, 32))
        icon.fill(BG)
        draw_sprite(icon, SQUID[0], 1, 4, MAGENTA, 2)
        pygame.display.set_icon(icon)
        self.sfx = {}
        self.load_sounds()
        self.high = self.load_high()
        self.ticks = 0.0
        self.state = "title"
        self.player_x = WIDTH / 2 - PLAYER_W / 2
        self.player_y = GROUND_Y - PLAYER_H - 36
        self.reset_round(keep_high=True)

    def load_sounds(self):
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(22050, -16, 1, 512)
            self.sfx = {
                "shoot": tone(920, 70, 0.16, sweep=400),
                "pop": tone(420, 90, 0.2, sweep=-220),
                "chip": tone(180, 40, 0.12, noise=True),
                "die": tone(360, 280, 0.24, sweep=-300),
                "step0": tone(110, 40, 0.08),
                "step1": tone(82, 40, 0.08),
                "saucer": tone(520, 90, 0.12, sweep=180),
                "win": tone(523, 180, 0.18, sweep=220),
                "start": tone(330, 200, 0.18, sweep=440),
                "life": tone(660, 150, 0.18, sweep=200),
                "tick": tone(240, 40, 0.1),
            }
        except (pygame.error, OSError):
            self.sfx = {}

    def play(self, name):
        sound = self.sfx.get(name)
        if sound is not None:
            sound.play()

    def load_high(self):
        try:
            return max(0, int(HI_PATH.read_text().strip()))
        except (OSError, ValueError):
            return 0

    def save_high(self):
        try:
            HI_PATH.write_text(str(self.high))
        except OSError:
            pass

    def reset_round(self, keep_high=False):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.extra_at = 2000
        self.direction = 1
        self.anim = 0
        self.move_acc = 0.0
        self.fire_acc = 0.0
        self.move_every = 0.64
        self.respawn = 0.0
        self.paused = False
        self.pending_death = False
        self.invaded = False
        self.new_best = False
        self.banner = 0.0
        self.banner_text = ""
        self.clear_timer = 0.0
        self.saucer = None
        self.saucer_timer = 8.0
        self.invaders = []
        self.bullets = []
        self.floaters = []
        self.booms = []
        self.bunkers = make_bunkers()
        self.player_x = WIDTH / 2 - PLAYER_W / 2
        if not keep_high:
            self.high = self.load_high()

    def start_new_game(self):
        self.reset_round()
        self.spawn_wave()
        self.state = "play"
        self.play("start")

    def spawn_wave(self):
        drop = min(60, (self.level - 1) * 12)
        self.invaders = [
            Invader(FORM_X + c * STRIDE_X, FORM_Y + drop + r * STRIDE_Y, r, c)
            for r in range(ROWS)
            for c in range(COLS)
        ]
        self.direction = 1
        self.anim = 0
        self.move_acc = 0.0
        self.fire_acc = 0.8
        self.bullets.clear()
        self.saucer = None
        self.set_tempo()
        self.banner = 1.25
        self.banner_text = f"WAVE {self.level}"

    def set_tempo(self):
        gone = ROWS * COLS - len(self.invaders)
        self.move_every = max(0.04, 0.64 - (self.level - 1) * 0.045 - gone * 0.0105)

    def add_score(self, pts, x, y, color=WHITE):
        self.score += pts
        self.floaters.append(Floater(x, y, str(pts), color))
        if self.score > self.high:
            self.high = self.score
        while self.score >= self.extra_at and self.lives < 6:
            self.extra_at += 2000
            self.lives += 1
            self.floaters.append(Floater(self.player_x, self.player_y - 24, "1UP", GREEN))
            self.play("life")
        if self.score >= self.extra_at:
            self.extra_at += 2000

    def finish(self, won_best_check=True):
        self.state = "gameover"
        self.paused = False
        self.saucer = None
        self.bullets.clear()
        if won_best_check and self.score > 0 and self.score >= self.high:
            self.new_best = self.score == self.high
        if self.score > self.high:
            self.high = self.score
        self.save_high()

    def tick(self, dt, keys, keydowns):
        self.ticks += dt
        for boom in self.booms:
            boom.age += dt
        self.booms = [b for b in self.booms if b.age < (0.48 if b.big else 0.28)]
        for floater in self.floaters:
            floater.life -= dt
            floater.y -= 28 * dt
        self.floaters = [f for f in self.floaters if f.life > 0]

        if pygame.K_p in keydowns and self.state == "play":
            self.paused = not self.paused

        if self.state == "title":
            if pygame.K_RETURN in keydowns or pygame.K_SPACE in keydowns:
                self.start_new_game()
            return

        if self.state == "gameover":
            if pygame.K_RETURN in keydowns or pygame.K_SPACE in keydowns:
                self.start_new_game()
            return

        if self.state == "clear":
            self.clear_timer -= dt
            if self.clear_timer <= 0:
                self.level += 1
                self.spawn_wave()
                self.state = "play"
            return

        if self.paused:
            return

        self.banner = max(0.0, self.banner - dt)
        self.update_player(dt, keys, keydowns)
        self.update_saucer(dt)
        self.move_acc += dt
        if self.move_acc >= self.move_every:
            self.move_acc = 0.0
            self.step_invaders()
        if self.invaded:
            self.invaded = False
            self.lives = 0
            self.booms.append(Boom(self.player_x + 24, self.player_y + 14, WHITE, big=True))
            self.play("die")
            self.finish()
            return
        self.fire_acc += dt
        fire_every = max(0.32, 1.2 - self.level * 0.08)
        if self.fire_acc >= fire_every:
            self.fire_acc = 0.0
            self.enemy_shoot()
        self.update_bullets(dt)
        if self.pending_death:
            self.pending_death = False
            self.resolve_death()
        if self.state == "play" and not self.invaders:
            self.state = "clear"
            self.clear_timer = 1.45
            self.bullets.clear()
            self.play("win")

    def update_player(self, dt, keys, keydowns):
        if self.respawn > 0:
            self.respawn -= dt
        speed = 340
        if held(keys, pygame.K_LEFT) or held(keys, pygame.K_a):
            self.player_x -= speed * dt
        if held(keys, pygame.K_RIGHT) or held(keys, pygame.K_d):
            self.player_x += speed * dt
        self.player_x = max(16, min(WIDTH - PLAYER_W - 16, self.player_x))
        if pygame.K_SPACE in keydowns and self.respawn <= 0:
            if not any(b.friendly for b in self.bullets):
                self.bullets.append(
                    Bullet(self.player_x + PLAYER_W / 2 - 2, self.player_y - 12, -680, True)
                )
                self.play("shoot")

    def step_invaders(self):
        if not self.invaders:
            return
        dx = self.direction * STEP_X
        min_x = min(inv.x for inv in self.invaders)
        max_x = max(inv.x for inv in self.invaders) + INV_W
        if (dx > 0 and max_x + dx > WIDTH - 18) or (dx < 0 and min_x + dx < 18):
            self.direction *= -1
            for inv in self.invaders:
                inv.y += STEP_DOWN
            self.chew()
            if any(inv.y + INV_H >= self.player_y + 6 for inv in self.invaders):
                self.invaded = True
        else:
            for inv in self.invaders:
                inv.x += dx
        self.anim ^= 1
        self.play("step0" if self.anim else "step1")

    def chew(self):
        rects = [inv_rect(inv) for inv in self.invaders]
        for bunker in self.bunkers:
            bunker[:] = [cell for cell in bunker if not any(r.colliderect(cell) for r in rects)]

    def enemy_shoot(self):
        if not self.invaders:
            return
        hostile = sum(1 for b in self.bullets if not b.friendly)
        if hostile >= min(6, 3 + self.level // 2):
            return
        bottoms = {}
        for inv in self.invaders:
            current = bottoms.get(inv.col)
            if current is None or inv.y > current.y:
                bottoms[inv.col] = inv
        inv = random.choice(list(bottoms.values()))
        self.bullets.append(
            Bullet(inv.x + INV_W / 2 - 2, inv.y + INV_H - 6, 210 + self.level * 16, False)
        )

    def update_saucer(self, dt):
        if self.saucer is None:
            self.saucer_timer -= dt
            if self.saucer_timer <= 0:
                direction = random.choice((-1, 1))
                x = -60 if direction > 0 else WIDTH + 4
                self.saucer = Saucer(x, 78, direction * (150 + self.level * 8))
                self.play("saucer")
            return
        self.saucer.x += self.saucer.vx * dt
        if self.saucer.x > WIDTH + 70 or self.saucer.x < -80:
            self.saucer = None
            self.saucer_timer = random.uniform(9, 18)

    def update_bullets(self, dt):
        for b in self.bullets:
            b.y += b.vy * dt
        removed = set()
        for i, a in enumerate(self.bullets):
            if i in removed or not a.friendly:
                continue
            ra = bullet_rect(a)
            for j, b in enumerate(self.bullets):
                if b.friendly or j in removed:
                    continue
                if ra.colliderect(bullet_rect(b)):
                    removed.update((i, j))
                    self.booms.append(Boom((a.x + b.x) / 2, (a.y + b.y) / 2, WHITE))
                    self.play("tick")
                    break
        kept = []
        for i, b in enumerate(self.bullets):
            if i in removed or self.state != "play":
                continue
            rect = bullet_rect(b)
            if rect.bottom < TOP_BAR or rect.top > HEIGHT:
                continue
            if b.friendly:
                if self.hit_friendly(b, rect):
                    continue
            elif self.hit_hostile(b, rect):
                continue
            kept.append(b)
        self.bullets = kept

    def hit_friendly(self, b, rect):
        if self.saucer is not None and rect.colliderect(saucer_rect(self.saucer)):
            pts = random.choice((50, 50, 100, 100, 150, 300))
            x, y = self.saucer.x, self.saucer.y
            self.saucer = None
            self.saucer_timer = random.uniform(10, 20)
            self.add_score(pts, x, y, RED)
            self.booms.append(Boom(x + 20, y + 8, RED, big=True))
            self.play("win")
            return True
        for inv in self.invaders:
            if rect.colliderect(inv_rect(inv)):
                self.invaders.remove(inv)
                self.add_score(POINTS[inv.row], inv.x + 4, inv.y, ROW_COLORS[inv.row])
                self.booms.append(Boom(inv.x + 2, inv.y + 4, WHITE))
                self.play("pop")
                self.set_tempo()
                return True
        if self.blast(rect.centerx, rect.centery, 10):
            self.play("chip")
            return True
        return False

    def hit_hostile(self, b, rect):
        if self.respawn <= 0 and rect.colliderect(self.player_rect()):
            self.pending_death = True
            self.booms.append(Boom(self.player_x + 6, self.player_y + 2, WHITE, big=True))
            return True
        if self.blast(rect.centerx, rect.centery, 7):
            return True
        return False

    def blast(self, x, y, radius):
        hit = False
        reach = radius * radius
        for bunker in self.bunkers:
            kept = []
            for cell in bunker:
                dx = cell.centerx - x
                dy = cell.centery - y
                if dx * dx + dy * dy <= reach:
                    hit = True
                else:
                    kept.append(cell)
            bunker[:] = kept
        return hit

    def resolve_death(self):
        if self.state != "play":
            return
        self.lives -= 1
        self.play("die")
        self.bullets = [b for b in self.bullets if b.friendly]
        if self.lives <= 0:
            self.finish()
            return
        self.respawn = 1.7
        self.player_x = WIDTH / 2 - PLAYER_W / 2

    def player_rect(self):
        return pygame.Rect(int(self.player_x) + 8, int(self.player_y) + 6, PLAYER_W - 16, PLAYER_H - 8)

    def draw(self):
        surf = self.screen
        surf.fill(BG)
        if self.state != "title":
            for bunker in self.bunkers:
                for cell in bunker:
                    surf.fill(BUNKER, cell)
            if self.saucer is not None:
                draw_saucer(surf, self.saucer.x, self.saucer.y)
            for inv in self.invaders:
                draw_alien(surf, inv.x, inv.y, inv.row, self.anim)
            blink = self.respawn > 0 and int(self.ticks * 10) % 2 == 0
            if self.state == "play" and self.lives > 0 and not blink:
                draw_player(surf, self.player_x, self.player_y)
            plunger = PLUNGER[int(self.ticks * 12) % 3]
            for b in self.bullets:
                if b.friendly:
                    surf.fill(WHITE, (int(b.x) + 1, int(b.y), 2, 12))
                else:
                    draw_sprite(surf, plunger, b.x - 3, b.y, WHITE, 2)
            for boom in self.booms:
                draw_sprite(surf, EXPLODE, boom.x, boom.y, boom.color)
            for floater in self.floaters:
                draw_text(surf, floater.text, floater.x, floater.y, floater.color, 2)
            surf.fill(GREEN, (16, GROUND_Y, WIDTH - 32, 3))
        self.draw_hud()
        if self.state == "title":
            self.draw_title()
        elif self.state == "gameover":
            self.draw_center_card("GAME OVER", "PRESS ENTER")
        elif self.state == "clear":
            self.draw_center_card("WAVE CLEARED", "")
        elif self.paused:
            self.draw_center_card("PAUSED", "PRESS P")
        elif self.banner > 0 and self.state == "play":
            self.blit_center(self.banner_text, 400, WHITE, 4)
        pygame.display.flip()

    def draw_hud(self):
        draw_text(self.screen, "SCORE<1>", 36, 12, WHITE, 2)
        draw_text(self.screen, f"{self.score:04d}", 54, 32, WHITE, 2)
        hi = "HI-SCORE"
        draw_text(self.screen, hi, (WIDTH - text_width(hi, 2)) // 2, 12, WHITE, 2)
        draw_text(self.screen, f"{self.high:04d}", (WIDTH - text_width("0000", 2)) // 2, 32, WHITE, 2)
        if self.state == "title":
            return
        wave = f"WAVE {self.level}"
        draw_text(self.screen, wave, WIDTH - text_width(wave, 2) - 24, HEIGHT - 22, WHITE, 2)
        reserve = max(0, self.lives - 1)
        for i in range(reserve):
            draw_sprite(self.screen, CANNON, 24 + i * 36, HEIGHT - 24, GREEN, 2)

    def draw_title(self):
        frame = int(self.ticks * 2) % 2
        self.blit_center("CAT'S SPACE INVADERS", 70, WHITE, 3)
        self.blit_center("PLAY", 120, GREEN, 3)
        self.blit_center("*SCORE ADVANCE TABLE*", 180, WHITE, 2)
        rows = (
            (SAUCER_SPRITE, RED, "= ? MYSTERY"),
            (SQUID[frame], MAGENTA, "= 30 POINTS"),
            (CRAB[frame], CYAN, "= 20 POINTS"),
            (OCTOPUS[frame], GREEN, "= 10 POINTS"),
        )
        y = 220
        for sprite, color, label in rows:
            draw_sprite(self.screen, sprite, 210, y, color, 3)
            draw_text(self.screen, label, 390, y + 6, WHITE, 2)
            y += 48
        self.blit_center("ARROWS MOVE    SPACE FIRE", 460, WHITE, 2)
        self.blit_center("P PAUSE    ESC QUIT", 488, WHITE, 2)
        if int(self.ticks * 2) % 2 == 0:
            self.blit_center("PRESS ENTER", 540, WHITE, 3)

    def draw_center_card(self, headline, sub):
        self.blit_center(headline, 280, WHITE, 4)
        if sub:
            self.blit_center(sub, 340, GREEN, 2)
        if self.state == "gameover":
            extra = "NEW BEST" if self.new_best else f"SCORE {self.score:04d}"
            self.blit_center(extra, 380, WHITE, 2)

    def blit_center(self, text, y, color, scale=3):
        draw_text(self.screen, text, (WIDTH - text_width(text, scale)) // 2, y, color, scale)


def held(keys, key):
    if isinstance(keys, (set, list, tuple)):
        return key in keys
    return bool(keys[key])


def main():
    pygame.init()
    game = Game()
    clock = pygame.time.Clock()
    try:
        while True:
            dt = min(0.033, clock.tick(60) / 1000)
            events = pygame.event.get()
            if any(event.type == pygame.QUIT for event in events):
                break
            keydowns = [event.key for event in events if event.type == pygame.KEYDOWN]
            if pygame.K_ESCAPE in keydowns:
                break
            game.tick(dt, pygame.key.get_pressed(), keydowns)
            game.draw()
    finally:
        game.save_high()
        pygame.quit()


if __name__ == "__main__":
    main()
