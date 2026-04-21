import pygame
import math
import time
import sys

pygame.init()

# --- Display / initial window size ---
WIDTH, HEIGHT = 850, 650
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Planet Simulation")

# --- Colors & font ---
WHITE = (255, 255, 255)
YELLOW = (255, 255, 0)
BLUE = (100, 149, 237)
RED = (188, 39, 50)
DARK_GREY = (80, 78, 81)
GREEN = (0, 255, 0)
BLACK = (0, 0, 0)

# fonts - guard in case font creation fails
try:
    FONT = pygame.font.SysFont("calibri", 16)
    BIG_FONT = pygame.font.SysFont("calibri", 28)
except Exception:
    FONT = pygame.font.Font(None, 16)
    BIG_FONT = pygame.font.Font(None, 28)

# --- Global simulation parameters (zoom & speed adjustable) ---
GLOBAL_SCALE = 180  # pixels-per-AU used in draw (scaled by Planet.AU)
MIN_SCALE = 10
MAX_SCALE = 2000

# Base TIMESTEP is one day (seconds)
BASE_TIMESTEP = 3600 * 24

# Speed multiplier
speed_multiplier = 1.0
MIN_SPEED_MULT = 0.125
MAX_SPEED_MULT = 64.0

POPUP_SHOW_SECONDS = 1.0

class Planet:
    AU = 149.6e6 * 1000  # meters
    G = 6.67428e-11

    def __init__(self, x, y, radius, color, mass, name=""):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.mass = mass
        self.name = name

        self.orbit = []
        self.sun = False
        self.distance_to_sun = 0

        self.x_vel = 0
        self.y_vel = 0

    def draw(self, win, width, height, scale):
        # convert meters to pixels using scale pixels/AU
        x = self.x * scale / Planet.AU + width / 2
        y = self.y * scale / Planet.AU + height / 2

        if len(self.orbit) > 2:
            pts = []
            for px, py in self.orbit:
                px_s = px * scale / Planet.AU + width / 2
                py_s = py * scale / Planet.AU + height / 2
                pts.append((px_s, py_s))
            try:
                pygame.draw.lines(win, self.color, False, pts, 1)
            except Exception as e:
                # catch any odd pygame drawing errors and continue
                print("Warning drawing orbit:", e)

        pygame.draw.circle(win, self.color, (int(x), int(y)), max(1, int(self.radius)))

        if self.name:
            name_text = FONT.render(self.name, True, WHITE)
            win.blit(name_text, (x - name_text.get_width() / 2, y - self.radius - name_text.get_height()))

        if not self.sun:
            distance_text = FONT.render(f"{round(self.distance_to_sun / 1000, 1)} km", True, WHITE)
            win.blit(distance_text, (x - distance_text.get_width() / 2, y + self.radius))

    def attraction(self, other):
        distance_x = other.x - self.x
        distance_y = other.y - self.y
        distance = math.sqrt(distance_x ** 2 + distance_y ** 2)

        if distance == 0:
            return 0.0, 0.0

        if other.sun:
            self.distance_to_sun = distance

        force = self.G * self.mass * other.mass / (distance ** 2)
        theta = math.atan2(distance_y, distance_x)
        force_x = math.cos(theta) * force
        force_y = math.sin(theta) * force
        return force_x, force_y

    def update_position(self, planets, timestep):
        total_fx = total_fy = 0.0
        for planet in planets:
            if planet is self:
                continue
            fx, fy = self.attraction(planet)
            total_fx += fx
            total_fy += fy

        # acceleration
        self.x_vel += total_fx / self.mass * timestep
        self.y_vel += total_fy / self.mass * timestep

        self.x += self.x_vel * timestep
        self.y += self.y_vel * timestep

        self.orbit.append((self.x, self.y))
        if len(self.orbit) > 1000:
            self.orbit.pop(0)


def create_planets():
    sun = Planet(0, 0, 30, YELLOW, 1.98892e30, "Sun")
    sun.sun = True

    mercury = Planet(0.387 * Planet.AU, 0, 6, DARK_GREY, 3.30e23, "Mercury")
    mercury.y_vel = -47.4e3

    venus = Planet(0.723 * Planet.AU, 0, 10, (200, 200, 200), 4.8685e24, "Venus")
    venus.y_vel = -35.02e3

    earth = Planet(-1 * Planet.AU, 0, 11, BLUE, 5.9742e24, "Earth")
    earth.y_vel = 29.783e3

    mars = Planet(-1.524 * Planet.AU, 0, 9, RED, 6.39e23, "Mars")
    mars.y_vel = 24.077e3

    jupiter = Planet(-5.203 * Planet.AU, 0, 22, (210, 180, 140), 1.898e27, "Jupiter")
    jupiter.y_vel = 13.07e3

    saturn = Planet(-9.537 * Planet.AU, 0, 18, (210, 200, 160), 5.683e26, "Saturn")
    saturn.y_vel = 9.68e3

    uranus = Planet(-19.191 * Planet.AU, 0, 16, (175, 238, 238), 8.681e25, "Uranus")
    uranus.y_vel = 6.8e3

    neptune = Planet(-30.07 * Planet.AU, 0, 16, (100, 149, 237), 1.024e26, "Neptune")
    neptune.y_vel = 5.43e3

    return [sun, mercury, venus, earth, mars, jupiter, saturn, uranus, neptune]


def draw_speed_slider(win, x, y, width, height, speed_mult):
    pygame.draw.rect(win, (60, 60, 60), (x, y, width, height), border_radius=6)
    # Guard log2 inputs
    safe_min = max(1e-9, MIN_SPEED_MULT)
    safe_max = max(safe_min + 1e-9, MAX_SPEED_MULT)
    current = max(safe_min, min(safe_max, speed_mult))
    try:
        min_log = math.log2(safe_min)
        max_log = math.log2(safe_max)
        cur_log = math.log2(current)
        t = (cur_log - min_log) / (max_log - min_log)
    except Exception:
        t = 0.5
    knob_x = x + int(t * width)
    knob_y = y + height // 2
    pygame.draw.circle(win, GREEN, (knob_x, knob_y), height // 2 + 2)
    label = FONT.render(f"Speed: {speed_mult:.3g}x", True, WHITE)
    win.blit(label, (x + width + 8, y))


def draw_popup(win, width, height, text):
    popup_w = 420
    popup_h = 110
    px = (width - popup_w) // 2
    py = (height - popup_h) // 2
    s = pygame.Surface((popup_w, popup_h), pygame.SRCALPHA)
    s.fill((40, 40, 40, 230))
    win.blit(s, (px, py))
    title = BIG_FONT.render("One year passed!", True, WHITE)
    msg = FONT.render(text, True, WHITE)
    win.blit(title, (px + (popup_w - title.get_width()) // 2, py + 16))
    win.blit(msg, (px + (popup_w - msg.get_width()) // 2, py + 58))


def main():
    global GLOBAL_SCALE, speed_multiplier, WIN, WIDTH, HEIGHT
    run = True
    clock = pygame.time.Clock()
    planets = create_planets()
    paused = False
    days_passed = 0
    is_fullscreen = False
    last_popup_time = -9999
    last_popup_day = -1
    windowed_size = (WIDTH, HEIGHT)

    while run:
        clock.tick(60)

        # update display info safely
        if is_fullscreen:
            info = pygame.display.Info()
            WIDTH, HEIGHT = info.current_w, info.current_h
        else:
            WIDTH, HEIGHT = windowed_size

        WIN.fill(BLACK)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                if event.key == pygame.K_r:
                    planets = create_planets()
                    days_passed = 0
                    last_popup_day = -1
                    last_popup_time = -9999
                if event.key == pygame.K_f:
                    is_fullscreen = not is_fullscreen
                    try:
                        if is_fullscreen:
                            WIN = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        else:
                            WIN = pygame.display.set_mode(windowed_size)
                        pygame.display.set_caption("Planet Simulation")
                    except Exception as e:
                        print("Fullscreen toggle error:", e)
                if event.key == pygame.K_z:
                    GLOBAL_SCALE = min(MAX_SCALE, GLOBAL_SCALE * 1.25)
                if event.key == pygame.K_x:
                    GLOBAL_SCALE = max(MIN_SCALE, GLOBAL_SCALE / 1.25)
                if event.key == pygame.K_UP:
                    speed_multiplier = min(MAX_SPEED_MULT, speed_multiplier * 2.0)
                if event.key == pygame.K_DOWN:
                    speed_multiplier = max(MIN_SPEED_MULT, speed_multiplier / 2.0)

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 4:
                    GLOBAL_SCALE = min(MAX_SCALE, GLOBAL_SCALE * 1.12)
                if event.button == 5:
                    GLOBAL_SCALE = max(MIN_SCALE, GLOBAL_SCALE / 1.12)

        if not paused:
            # use a clamped, safe speed multiplier
            safe_speed = max(MIN_SPEED_MULT, min(MAX_SPEED_MULT, speed_multiplier))
            timestep = BASE_TIMESTEP * safe_speed
            for p in planets:
                try:
                    p.update_position(planets, timestep)
                except Exception as e:
                    print("Error updating planet:", p.name, e)
            days_passed += safe_speed

            # show popup every 365-day milestone once
            current_complete_years = int(days_passed) // 365
            if current_complete_years > 0:
                year_day = current_complete_years * 365
                if int(days_passed) >= year_day and last_popup_day < year_day:
                    last_popup_day = year_day
                    last_popup_time = time.time()

        for p in planets:
            try:
                p.draw(WIN, WIDTH, HEIGHT, GLOBAL_SCALE)
            except Exception as e:
                print("Error drawing planet:", p.name, e)

        status = "PAUSED" if paused else "RUNNING"
        days_display = int(days_passed)
        text = FONT.render(f"Days: {days_display:,} | {status}", True, WHITE)
        WIN.blit(text, (10, 10))

        hints = [
            "Controls: SPACE pause/resume  |  R reset  |  F fullscreen toggle",
            "Z zoom in  |  X zoom out  |  Up/Down adjust speed",
        ]
        for i, h in enumerate(hints):
            hint_text = FONT.render(h, True, WHITE)
            WIN.blit(hint_text, (10, 32 + i * 18))

        # slider
        slider_x, slider_y, slider_w, slider_h = 12, HEIGHT - 40, 200, 16
        draw_speed_slider(WIN, slider_x, slider_y, slider_w, slider_h, speed_multiplier)
        scale_text = FONT.render(f"Scale: {GLOBAL_SCALE:.0f} px per AU", True, WHITE)
        WIN.blit(scale_text, (12, HEIGHT - 70))

        if time.time() - last_popup_time < POPUP_SHOW_SECONDS:
            draw_popup(WIN, WIDTH, HEIGHT, f"{int(days_passed):,} days have passed ({int(days_passed/365)} year(s)).")

        pygame.display.update()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()