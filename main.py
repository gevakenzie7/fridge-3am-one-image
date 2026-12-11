"""One Image: The Fridge at 3 A.M. -- make.fun bounty entry.

Draws ONE 1024x1024 PNG to /output/entry.png: the inside of a fridge
at 3 a.m., where the food is living its secret night life.

The joke, readable at thumbnail size: the leftovers are holding a
secret meeting around a tiny table on the middle shelf (one tub
standing up, chairing, pointing at the agenda), the milk carton stands
guard on the bottom shelf with a flashlight, and the cake hides on the
top shelf with a bite already taken out of it, glancing sideways like
it was never touched. The eggs are asleep in their carton. One frame,
one story, told by the food itself -- the only words in the picture are
a tiny "3 A.M." under the wall clock and two sleepy z's over the eggs.

Pure Python 3.13 standard library only (zlib, struct, os, math): the
PNG is encoded byte by byte with no image library, so the program is
deterministic -- the same bytes on every run -- and needs no network.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024
MAX_BYTES = 1048576

# -- palette: cold 3 a.m. fridge blues, warm bulb light, food colours --
INK = (10, 16, 34)
WALL_DARK = (16, 26, 52)
WALL = (30, 48, 86)
WALL_GLOW1 = (52, 74, 116)
WALL_GLOW2 = (72, 98, 142)
WALL_GLOW3 = (96, 124, 170)
FRAME = (8, 13, 28)
SHELF = (188, 196, 210)
SHELF_EDGE = (140, 150, 168)
BULB = (255, 226, 140)
BULB_HOT = (255, 244, 200)
CREAM = (242, 236, 220)
WHITE = (240, 244, 248)
MILK_BLUE = (70, 118, 196)
RED = (198, 74, 60)
RED_LIGHT = (226, 112, 96)
GREEN = (74, 158, 92)
GREEN_LIGHT = (110, 190, 126)
ORANGE = (228, 138, 48)
ORANGE_LIGHT = (242, 172, 92)
BLUE_TUB = (70, 118, 196)
BLUE_LIGHT = (112, 156, 222)
YELLOW = (232, 190, 60)
YELLOW_LIGHT = (244, 210, 110)
PINK = (244, 168, 198)
PINK_DARK = (214, 120, 160)
BROWN = (146, 98, 58)
BROWN_DARK = (110, 72, 40)
TABLE = (170, 118, 70)
PAPER = (246, 244, 232)
DARK = (24, 28, 40)
EYE_WHITE = (250, 250, 246)
PUPIL = (18, 20, 30)
MIST = (66, 96, 138)
JAR_GREEN = (96, 140, 84)
EGG = (250, 246, 232)
CARROT = (232, 120, 44)
LEAF = (80, 150, 80)
DRAWER = (44, 66, 108)

# -- tiny 5x7 bitmap font, only the glyphs this picture needs --
# "1" is ink. Kept minimal on purpose: the picture must not be a poster.
FONT = {
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def new_canvas():
    """A fresh 1024x1024 canvas filled with the darkest night blue."""
    pixels = bytearray(WIDTH * HEIGHT * 3)
    for i in range(0, len(pixels), 3):
        pixels[i] = INK[0]
        pixels[i + 1] = INK[1]
        pixels[i + 2] = INK[2]
    return pixels


def put(pixels, x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        i = (y * WIDTH + x) * 3
        pixels[i] = color[0]
        pixels[i + 1] = color[1]
        pixels[i + 2] = color[2]


def fill_rect(pixels, x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(HEIGHT, y1)):
        base = y * WIDTH * 3
        for x in range(max(0, x0), min(WIDTH, x1)):
            i = base + x * 3
            pixels[i] = color[0]
            pixels[i + 1] = color[1]
            pixels[i + 2] = color[2]


def rect_border(pixels, x0, y0, x1, y1, thick, color):
    fill_rect(pixels, x0, y0, x1, y0 + thick, color)
    fill_rect(pixels, x0, y1 - thick, x1, y1, color)
    fill_rect(pixels, x0, y0, x0 + thick, y1, color)
    fill_rect(pixels, x1 - thick, y0, x1, y1, color)


def hline(pixels, x0, x1, y, thick, color):
    fill_rect(pixels, x0, y, x1, y + thick, color)


def vline(pixels, x, y0, y1, thick, color):
    fill_rect(pixels, x, y0, x + thick, y1, color)


def circle(pixels, cx, cy, r, color, fill=True):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d = (x - cx) * (x - cx) + (y - cy) * (y - cy)
            if fill:
                if d <= r * r:
                    put(pixels, x, y, color)
            else:
                if (r - 3) * (r - 3) <= d <= r * r:
                    put(pixels, x, y, color)


def ellipse(pixels, cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) * (x - cx)) / float(rx * rx) + \
               ((y - cy) * (y - cy)) / float(ry * ry) <= 1.0:
                put(pixels, x, y, color)


def fill_polygon(pixels, points, color):
    """Scanline fill for a simple (convex or concave) polygon."""
    top = min(y for _, y in points)
    bottom = max(y for _, y in points)
    for y in range(top, bottom + 1):
        xs = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if y0 == y1:
                continue
            if min(y0, y1) <= y < max(y0, y1):
                xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
        if len(xs) >= 2:
            xs.sort()
            for x in range(int(xs[0]), int(xs[-1]) + 1):
                put(pixels, x, y, color)


def arc(pixels, cx, cy, r, start_deg, end_deg, color, thick=3):
    """Draws an arc (used for smiles and sleepy closed eyes)."""
    steps = max(4, int(abs(end_deg - start_deg) * r / 12))
    for s in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * s / steps)
        x = int(round(cx + r * math.cos(a)))
        y = int(round(cy + r * math.sin(a)))
        for dy in range(-thick // 2, thick // 2 + 1):
            for dx in range(-thick // 2, thick // 2 + 1):
                put(pixels, x + dx, y + dy, color)


def draw_glyph(pixels, x, y, ch, scale, color):
    glyph = FONT.get(ch.upper(), FONT[" "])
    for row in range(7):
        for col in range(5):
            if glyph[row][col] == "1":
                fill_rect(
                    pixels,
                    x + col * scale,
                    y + row * scale,
                    x + (col + 1) * scale,
                    y + (row + 1) * scale,
                    color,
                )


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def draw_text(pixels, x, y, text, scale, color, center_x=None):
    if center_x is not None:
        x = center_x - text_width(text, scale) // 2
    for ch in text:
        draw_glyph(pixels, x, y, ch, scale, color)
        x += 6 * scale
    return x


def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, pixels):
    """Encodes the canvas as a 1024x1024 RGB PNG, capped at 1 MiB."""
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)
        raw.extend(pixels[y * WIDTH * 3:(y + 1) * WIDTH * 3])
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += chunk(b"IEND", b"")
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
    if len(data) > MAX_BYTES:
        raise SystemExit("entry.png is larger than 1 MiB")
    return len(data)


# ----------------------------------------------------------------------
# The scene: one frame, one joke.
# ----------------------------------------------------------------------

def draw_face(pixels, cx, cy, look_x, look_y, mouth="smile", eye_r=10):
    """Two eyes and a mouth. look_x/look_y shift the pupils (the glance)."""
    for ex in (cx - 17, cx + 17):
        circle(pixels, ex, cy, eye_r, EYE_WHITE)
        circle(pixels, ex + look_x, cy + look_y, 4, PUPIL)
    if mouth == "smile":
        arc(pixels, cx, cy + 12, 13, 20, 160, PUPIL, thick=3)
    elif mouth == "flat":
        hline(pixels, cx - 10, cx + 10, cy + 22, 3, PUPIL)
    elif mouth == "ooh":
        circle(pixels, cx, cy + 22, 6, PUPIL)
    elif mouth == "sleep":
        arc(pixels, cx - 17, cy, 8, 200, 340, PUPIL, thick=3)
        arc(pixels, cx + 17, cy, 8, 200, 340, PUPIL, thick=3)
        circle(pixels, cx, cy + 22, 4, PUPIL)


def draw_background(pixels):
    """Fridge interior at night: dark walls, warm bulb glow, 3 shelves."""
    fill_rect(pixels, 56, 36, 968, 988, WALL)
    # Warm glow pooling down from the bulb, in soft concentric steps.
    circle(pixels, 512, 92, 330, WALL_GLOW1)
    circle(pixels, 512, 92, 250, WALL_GLOW2)
    circle(pixels, 512, 92, 165, WALL_GLOW3)
    # Bulb fixture and the bulb itself, the only light at 3 a.m.
    fill_rect(pixels, 472, 36, 552, 62, SHELF_EDGE)
    circle(pixels, 512, 88, 30, BULB)
    circle(pixels, 512, 88, 18, BULB_HOT)
    # Fridge door frame around the picture.
    rect_border(pixels, 56, 36, 968, 988, 12, FRAME)
    rect_border(pixels, 68, 48, 956, 976, 4, SHELF_EDGE)
    # Three glass shelves.
    for y in (330, 600, 820):
        fill_rect(pixels, 80, y, 944, y + 14, SHELF)
        fill_rect(pixels, 80, y + 14, 944, y + 18, SHELF_EDGE)
    # Condensation dots on the back wall, catching the light.
    for (x, y, r) in [(140, 120, 4), (220, 90, 3), (880, 150, 4),
                      (920, 260, 3), (120, 420, 3), (900, 470, 4),
                      (150, 700, 3), (910, 740, 3)]:
        circle(pixels, x, y, r, WALL_GLOW2)


def draw_clock(pixels):
    """The wall clock: both hands on 3, and a tiny '3 A.M.' beneath it."""
    circle(pixels, 838, 150, 56, CREAM)
    circle(pixels, 838, 150, 56, DARK, fill=False)
    circle(pixels, 838, 150, 6, DARK)
    # Minute hand straight up (12), hour hand right (3): it is 3 o'clock.
    fill_rect(pixels, 835, 104, 841, 150, DARK)
    fill_rect(pixels, 838, 147, 878, 153, DARK)
    draw_text(pixels, 0, 216, "3 A.M.", 3, CREAM, center_x=838)


def draw_cake(pixels):
    """Top shelf, left: the cake, hiding -- with a bite already taken.

    Pink frosting, one big bite scooped out of its right side, and two
    eyes glancing sideways: it is pretending it was never touched.
    """
    # Plate.
    ellipse(pixels, 210, 316, 118, 16, CREAM)
    # Cake body and frosting.
    fill_rect(pixels, 120, 220, 300, 310, (196, 118, 72))
    circle(pixels, 150, 222, 30, PINK)
    circle(pixels, 210, 216, 34, PINK)
    circle(pixels, 270, 222, 30, PINK)
    fill_rect(pixels, 120, 222, 300, 252, PINK)
    # Cherry on top.
    circle(pixels, 210, 196, 14, RED)
    # The bite: a dark chunk scooped out of the cake's right side.
    circle(pixels, 302, 270, 30, DARK)
    circle(pixels, 284, 246, 14, DARK)
    # Guilty sideways glance: pupils slid hard to the right.
    draw_face(pixels, 205, 272, 5, 0, mouth="flat", eye_r=11)
    # A pickle jar the cake is half hiding behind, on its left.
    fill_rect(pixels, 96, 236, 128, 320, JAR_GREEN)
    fill_rect(pixels, 92, 224, 132, 240, GREEN_LIGHT)


def draw_meeting(pixels):
    """Middle shelf: the leftovers' secret meeting around a tiny table.

    Four tubs sit around the table; a fifth stands on a little box at
    the back, chairing the meeting and pointing at the agenda paper.
    """
    # The chairperson: yellow tub standing behind the table, arm raised
    # and pointing at the agenda paper. Drawn before the table so the
    # table hides its lower half; the arm is drawn after, over the table.
    fill_rect(pixels, 470, 398, 554, 512, YELLOW)
    fill_rect(pixels, 466, 384, 558, 400, YELLOW_LIGHT)
    draw_face(pixels, 512, 440, 0, 4, mouth="ooh", eye_r=10)
    # Table: round top, one leg.
    fill_rect(pixels, 502, 540, 522, 600, BROWN_DARK)
    ellipse(pixels, 512, 528, 208, 40, TABLE)
    ellipse(pixels, 512, 522, 208, 36, (196, 140, 84))
    # The agenda: one white paper on the table, three lines on it.
    fill_polygon(pixels, [(468, 500), (556, 496), (560, 528), (472, 532)],
                 PAPER)
    for i, y in enumerate((504, 512, 520)):
        hline(pixels, 480 + i * 2, 548 - i * 2, y, 2, DARK)
    # The chairperson's raised arm, pointing at the paper.
    fill_polygon(pixels, [(548, 424), (600, 488), (592, 496), (542, 436)],
                 YELLOW)
    # Left tub: red, leaning in, listening hard.
    fill_rect(pixels, 252, 452, 348, 540, RED)
    fill_rect(pixels, 246, 436, 354, 454, RED_LIGHT)
    draw_face(pixels, 300, 498, 8, 0, mouth="smile")
    # Right tub: green, nodding along.
    fill_rect(pixels, 676, 452, 772, 540, GREEN)
    fill_rect(pixels, 670, 436, 778, 454, GREEN_LIGHT)
    draw_face(pixels, 724, 498, -8, 0, mouth="smile")
    # Front-left tub: orange, small, whispering to its neighbour.
    fill_rect(pixels, 372, 540, 452, 600, ORANGE)
    fill_rect(pixels, 366, 526, 458, 542, ORANGE_LIGHT)
    draw_face(pixels, 412, 570, 8, -2, mouth="ooh", eye_r=9)
    # Front-right tub: blue, taking notes (a tiny pencil in its lid).
    fill_rect(pixels, 572, 540, 652, 600, BLUE_TUB)
    fill_rect(pixels, 566, 526, 658, 542, BLUE_LIGHT)
    vline(pixels, 640, 500, 528, 4, YELLOW)
    draw_face(pixels, 612, 570, -6, -2, mouth="flat", eye_r=9)


def draw_milk_guard(pixels):
    """Bottom shelf, right: the milk carton standing guard.

    Tall, upright, stern eyebrows, flashlight in hand, beam sweeping
    left across the shelf while the meeting goes on behind it.
    """
    # Flashlight beam first, so the carton is drawn over its origin.
    fill_polygon(pixels, [(716, 700), (716, 736), (470, 780), (470, 660)],
                 (255, 240, 170))
    fill_polygon(pixels, [(716, 706), (716, 730), (520, 762), (520, 676)],
                 (255, 248, 205))
    # Carton body, gable top, cap.
    fill_rect(pixels, 716, 640, 836, 806, WHITE)
    fill_polygon(pixels, [(716, 640), (836, 640), (806, 596), (746, 596)],
                 (226, 232, 238))
    fill_rect(pixels, 762, 580, 790, 598, MILK_BLUE)
    # Red stripe and the word-free label band.
    fill_rect(pixels, 716, 740, 836, 762, RED)
    fill_rect(pixels, 716, 700, 836, 706, MILK_BLUE)
    # Stern guard face: eyes forward, angled brows, flat mouth.
    for ex in (752, 800):
        circle(pixels, ex, 676, 10, EYE_WHITE)
        circle(pixels, ex, 678, 4, PUPIL)
    fill_polygon(pixels, [(738, 660), (766, 654), (766, 660), (738, 666)],
                 DARK)
    fill_polygon(pixels, [(786, 654), (814, 660), (814, 666), (786, 660)],
                 DARK)
    hline(pixels, 762, 790, 716, 3, PUPIL)
    # The flashlight, held out to the left.
    fill_rect(pixels, 690, 694, 720, 742, DARK)
    circle(pixels, 690, 718, 12, YELLOW)


def draw_sleepers(pixels):
    """Bottom shelf, left: the eggs asleep in their carton, plus a jam jar."""
    # Egg carton.
    fill_rect(pixels, 120, 760, 360, 806, (150, 150, 158))
    fill_rect(pixels, 120, 748, 360, 762, (178, 178, 186))
    # Three eggs, eyes closed, dreaming.
    for cx in (170, 240, 310):
        ellipse(pixels, cx, 724, 30, 38, EGG)
        draw_face(pixels, cx, 724, 0, 0, mouth="sleep", eye_r=8)
    # Two sleepy z's drifting up from the carton.
    draw_text(pixels, 0, 668, "Z", 2, (178, 188, 205), center_x=190)
    draw_text(pixels, 0, 640, "Z", 3, (200, 210, 225), center_x=250)
    # Jam jar, awake and watching the meeting from the far left.
    fill_rect(pixels, 420, 700, 500, 806, (150, 60, 70))
    fill_rect(pixels, 414, 684, 506, 702, (210, 180, 90))
    circle(pixels, 448, 736, 9, EYE_WHITE)
    circle(pixels, 448, 738, 4, PUPIL)
    circle(pixels, 478, 736, 9, EYE_WHITE)
    circle(pixels, 478, 738, 4, PUPIL)


def draw_drawer(pixels):
    """The crisper drawer at the bottom: carrots tucked in for the night."""
    fill_rect(pixels, 80, 834, 944, 970, DRAWER)
    rect_border(pixels, 80, 834, 944, 970, 4, SHELF_EDGE)
    fill_rect(pixels, 430, 852, 594, 868, SHELF_EDGE)
    # Three carrots lying side by side, leafy tops poking up.
    for cx in (200, 320, 440):
        fill_polygon(pixels, [(cx - 26, 900), (cx + 26, 900), (cx, 952)],
                     CARROT)
        fill_polygon(pixels, [(cx - 10, 900), (cx - 22, 868), (cx - 4, 898)],
                     LEAF)
        fill_polygon(pixels, [(cx + 6, 898), (cx + 20, 866), (cx + 14, 900)],
                     LEAF)
    # Cold mist curling along the bottom of the drawer.
    ellipse(pixels, 700, 940, 150, 22, MIST)
    ellipse(pixels, 850, 952, 110, 18, MIST)


def draw_scene(pixels):
    draw_background(pixels)
    draw_clock(pixels)
    draw_cake(pixels)
    draw_meeting(pixels)
    draw_milk_guard(pixels)
    draw_sleepers(pixels)
    draw_drawer(pixels)


def main():
    output = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    pixels = new_canvas()
    draw_scene(pixels)
    size = write_png(output, pixels)
    print("wrote %s (%d bytes, %dx%d)" % (output, size, WIDTH, HEIGHT))


if __name__ == "__main__":
    main()
