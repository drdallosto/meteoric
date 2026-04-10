import pygame
import numpy as np
import math

# -------------------
# CONFIG
# -------------------
WIDTH, HEIGHT = 800, 600

SOUND_SPEED = 0.34
PIXELS_PER_KM = WIDTH / 500.0
ZOOM = 1.0

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 18)

# -------------------
# STATE
# -------------------
time = 0.0
paused = False

meteor_speed = SOUND_SPEED * 2.0

meteors = []
pending_source = None

# -------------------
# COORDS
# -------------------
def to_world(p):
    center = np.array([WIDTH / 2, HEIGHT / 2])
    return (np.array(p) - center) / (PIXELS_PER_KM * ZOOM)

def to_screen(pos):
    center = np.array([WIDTH / 2, HEIGHT / 2])
    return center + pos * PIXELS_PER_KM * ZOOM

# -------------------
# CREATE METEOR
# -------------------
def create_meteor(pos, direction):
    return {
        "origin": pos.copy(),
        "pos": pos.copy(),
        "dir": direction.copy(),
        "launch_time": time,
        "history": []
    }

# -------------------
# 🔴 RED SHOCK (FIXED)
# -------------------
def draw_blast(m):
    dt = time - m["launch_time"]
    if dt < 0:
        return

    R_km = SOUND_SPEED * dt
    R_px = int(R_km * PIXELS_PER_KM * ZOOM)

    pygame.draw.circle(
        screen,
        (255, 80, 80),
        to_screen(m["origin"]).astype(int),
        R_px,
        2
    )

# -------------------
# ⚪ WHITE MACH ENVELOPE
# -------------------
def draw_envelope(m):
    history = m["history"]
    if len(history) < 5:
        return

    base_angle = math.atan2(m["dir"][1], m["dir"][0])
    angles = np.linspace(base_angle - 1.6, base_angle + 1.6, 80)

    pts = []

    for ang in angles:
        best = None
        best_proj = -1e9

        ax, ay = math.cos(ang), math.sin(ang)

        for t_emit, pos in history:
            dt = time - t_emit
            if dt <= 0:
                continue

            r = SOUND_SPEED * dt

            wx = pos[0] + r * math.cos(ang)
            wy = pos[1] + r * math.sin(ang)

            proj = wx * ax + wy * ay

            if proj > best_proj:
                best_proj = proj
                best = (wx, wy)

        if best is not None:
            pts.append(best)

    if len(pts) > 2:
        pygame.draw.lines(
            screen,
            (255, 255, 255),
            False,
            [to_screen(np.array(p)).astype(int) for p in pts],
            2
        )

# -------------------
# UPDATE
# -------------------
def update(dt):
    global time

    if not paused:
        time += dt

        for m in meteors:
            m["pos"] += m["dir"] * meteor_speed * dt
            m["history"].append((time, m["pos"].copy()))

            if len(m["history"]) > 1200:
                m["history"].pop(0)

# -------------------
# RESET (FIXED PROPERLY)
# -------------------
def reset_simulation():
    global time
    time = 0.0

    for m in meteors:
        m["pos"] = m["origin"].copy()
        m["history"] = []

        # CRITICAL FIX:
        # reset launch_time so red waves restart correctly
        m["launch_time"] = 0.0

# -------------------
# CLEAR ALL
# -------------------
def clear_all():
    global meteors, pending_source
    meteors = []
    pending_source = None

# -------------------
# DRAW
# -------------------
def draw():
    screen.fill((0, 0, 0))

    # red waves FIRST
    for m in meteors:
        draw_blast(m)

    # white Mach envelope
    for m in meteors:
        draw_envelope(m)

    # meteors
    for m in meteors:
        pygame.draw.circle(
            screen,
            (255, 255, 255),
            to_screen(m["pos"]).astype(int),
            4
        )

    mach = meteor_speed / SOUND_SPEED

    lines = [
        "LEFT CLICK = source",
        "RIGHT CLICK = direction",
        "SPACE = pause/resume",
        "ENTER = reset physics",
        "BACKSPACE = clear all",
        "UP/DOWN = speed",
        f"Mach = {mach:.2f}"
    ]

    y = 10
    for l in lines:
        screen.blit(font.render(l, True, (255, 255, 255)), (10, y))
        y += 20

# -------------------
# MAIN LOOP
# -------------------
while True:
    dt = clock.tick(60) / 60.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                pending_source = to_world(event.pos)

            if event.button == 3 and pending_source is not None:
                world = to_world(event.pos)

                direction = world - pending_source
                norm = np.linalg.norm(direction)

                if norm > 1e-6:
                    direction = direction / norm
                    meteors.append(create_meteor(pending_source, direction))

                pending_source = None

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_SPACE:
                paused = not paused

            elif event.key == pygame.K_RETURN:
                reset_simulation()

            elif event.key == pygame.K_BACKSPACE:
                clear_all()

            elif event.key == pygame.K_UP:
                meteor_speed *= 1.1

            elif event.key == pygame.K_DOWN:
                meteor_speed /= 1.1

    update(dt)
    draw()
    pygame.display.flip()