"""
THE COZY SPUD STAND
A little first-person cooking game set in the sunny Wild West.

How to run it:   python3 spud_stand.py
(It only uses things that come with Python, so there is nothing to install.)

How to play:     follow the wooden sign at the top of the window!
    Mouse        do everything
    Z            undo the last topping
    Esc          put down what you are holding
"""

import math
import random
import tkinter

# ----------------------------------------------------------------------
# SETTINGS (change these to make the game your own!)
# ----------------------------------------------------------------------
SCREEN_WIDTH = 1100
SCREEN_HEIGHT = 720
FRAMES_PER_SECOND = 30

COUNTER_TOP = 335          # where the counter starts and the outside ends
HORIZON = 270              # where the sky meets the desert

SPUD_X = 620               # the middle of the cutting board
SPUD_Y = 608
SPUD_WIDTH = 150           # half of the potato's width
SPUD_HEIGHT = 68           # half of the potato's height

OVEN_SPUD_X = 137
OVEN_SPUD_Y = 350
CUSTOMER_SPOT = 850        # where customers stop to order
FOIL_LAYERS = 4            # how many clicks it takes to unwrap the foil
CUT_LENGTH = 220           # how far the knife has to travel
MAX_SERVINGS = 30          # how many scoops fit on one spud

DARK_WOOD = "#6b4226"
WOOD = "#a9713f"
LIGHT_WOOD = "#d9a566"
CREAM = "#fff6e0"
INK = "#4a2c17"
RED = "#c8553d"

CUSTOMER_NAMES = ["Dusty", "Clemmie", "Juniper", "Hank", "Maybelle",
                  "Rusty", "Sage", "Wren", "Boone", "Poppy"]
GREETINGS = ["Howdy! I'd love a spud with", "Smells so good! May I have",
             "Long ride today. I'm craving", "Hey there, neighbor! I'd like"]


# ----------------------------------------------------------------------
# SMALL HELPER FUNCTIONS
# ----------------------------------------------------------------------
def is_inside(x, y, left, top, right, bottom):
    """Return True if the point (x, y) is inside a rectangle."""
    return left <= x <= right and top <= y <= bottom


def is_on_spud(x, y):
    """Return True if the point is on (or very near) the potato."""
    across = (x - SPUD_X) / (SPUD_WIDTH + 12)
    down = (y - SPUD_Y) / (SPUD_HEIGHT + 12)
    return across * across + down * down <= 1


def move_toward(start, goal, step):
    """Move a number toward a goal without going past it."""
    if start < goal:
        return min(start + step, goal)
    else:
        return max(start - step, goal)


def make_font(size, style="bold"):
    """A minus size means pixels, so text looks the same on every computer."""
    return ("Georgia", -size, style)


def draw_rounded_box(canvas, left, top, right, bottom, color, outline, tag):
    """Draw a box with soft, cozy corners."""
    r = 12
    points = [left + r, top, left + r, top, right - r, top, right - r, top,
              right, top, right, top + r, right, top + r,
              right, bottom - r, right, bottom - r, right, bottom,
              right - r, bottom, right - r, bottom,
              left + r, bottom, left + r, bottom, left, bottom,
              left, bottom - r, left, bottom - r,
              left, top + r, left, top + r, left, top]
    canvas.create_polygon(points, smooth=True, fill=color, outline=outline,
                          width=3, tags=tag)


def draw_heart(canvas, x, y, size, color, tag):
    points = []
    for step in range(24):
        angle = step / 24 * 2 * math.pi
        heart_x = 16 * math.sin(angle) ** 3
        heart_y = (13 * math.cos(angle) - 5 * math.cos(2 * angle)
                   - 2 * math.cos(3 * angle) - math.cos(4 * angle))
        points.append(x + heart_x * size / 16)
        points.append(y - heart_y * size / 16)
    canvas.create_polygon(points, fill=color, outline="", tags=tag)


def get_lumpy_shape(x, y, width, height):
    """Return the points of a potato-ish shape (not a perfect oval)."""
    points = []
    for step in range(16):
        angle = step / 16 * 2 * math.pi
        lump = 1.02 + 0.035 * math.sin(2 * angle + 1)
        points.append(x + math.cos(angle) * width * lump)
        points.append(y + math.sin(angle) * height * lump)
    return points


# ----------------------------------------------------------------------
# CLASS 1: THE BAKED SPUD
# ----------------------------------------------------------------------
class BakedSpud:
    def __init__(self):
        self.in_oven = True
        self.has_foil = True
        self.is_cut = False
        self.toppings = []           # topping names, with no repeats
        self.servings = []           # every scoop, with its place on the spud
        self.foil_left = FOIL_LAYERS
        self.cut_progress = 0

        # Little freckles on the potato skin
        self.freckles = []
        for number in range(22):
            angle = random.uniform(0, 2 * math.pi)
            distance = random.uniform(0.1, 0.88)
            self.freckles.append((math.cos(angle) * distance * SPUD_WIDTH,
                                  math.sin(angle) * distance * SPUD_HEIGHT))

    def prep_spud(self, step):
        """Try one prep step. Returns the message for the sign."""
        if step == "oven" and self.in_oven:
            self.in_oven = False
            return "Toasty! Click the foil to unwrap it."
        elif step == "unwrap" and not self.in_oven and self.has_foil:
            self.foil_left = self.foil_left - 1
            if self.foil_left == 0:
                self.has_foil = False
                return "Steam rises! Now pick up the little knife."
            else:
                return "Crinkle, crinkle... keep unwrapping!"
        elif step == "cut" and not self.has_foil and not self.is_cut:
            self.is_cut = True
            return "Fluffy! Pick a topping, then click the spud."
        else:
            return "Try the next step in order!"

    def add_topping(self, item, x, y):
        """Put one serving of a topping where the player clicked."""
        # Keep the topping on the fluffy part of the potato
        across = (x - SPUD_X) / (SPUD_WIDTH * 0.66)
        down = (y - SPUD_Y) / (SPUD_HEIGHT * 0.5)
        distance = math.sqrt(across * across + down * down)
        if distance > 1:
            across = across / distance
            down = down / distance

        serving = ToppingServing(item, across * SPUD_WIDTH * 0.66,
                                 down * SPUD_HEIGHT * 0.5)
        self.servings.append(serving)
        if item not in self.toppings:
            self.toppings.append(item)

    def undo_topping(self):
        """Take off the newest serving."""
        if len(self.servings) > 0:
            self.servings.pop()
            # Rebuild the list of names from what is still on the spud
            self.toppings = []
            for serving in self.servings:
                if serving.name not in self.toppings:
                    self.toppings.append(serving.name)

    def draw(self, canvas, x, y, scale, tag):
        width = SPUD_WIDTH * scale
        height = SPUD_HEIGHT * scale

        # The potato skin
        canvas.create_polygon(get_lumpy_shape(x, y, width, height),
                              smooth=True, fill="#b07a45", outline="#7a4e28",
                              width=max(1, 4 * scale), tags=tag)
        canvas.create_polygon(
            get_lumpy_shape(x - width * 0.05, y - height * 0.12,
                            width * 0.86, height * 0.74),
            smooth=True, fill="#c48d55", outline="", tags=tag)
        for freckle_x, freckle_y in self.freckles:
            fx = x + freckle_x * scale
            fy = y + freckle_y * scale
            canvas.create_oval(fx - 2 * scale, fy - 1.5 * scale,
                               fx + 3 * scale, fy + 1.5 * scale,
                               fill="#8a5a30", outline="", tags=tag)

        if self.is_cut:
            self.draw_fluffy_inside(canvas, x, y, scale, tag)
        elif self.cut_progress > 0:
            length = width * 0.8 * min(1, self.cut_progress / CUT_LENGTH)
            canvas.create_line(x - length, y, x + length, y, fill="#ffe9a8",
                               width=8 * scale, capstyle="round", tags=tag)

        for serving in self.servings:
            serving.draw(canvas, x, y, scale, tag)

        if self.has_foil:
            self.draw_foil(canvas, x, y, scale, tag)

    def draw_fluffy_inside(self, canvas, x, y, scale, tag):
        width = SPUD_WIDTH * scale
        height = SPUD_HEIGHT * scale
        canvas.create_polygon(
            get_lumpy_shape(x, y, width * 0.86, height * 0.72),
            smooth=True, fill="#f3cf7a", outline="#8a5a30",
            width=max(1, 3 * scale), tags=tag)
        canvas.create_polygon(
            get_lumpy_shape(x, y - height * 0.03, width * 0.78, height * 0.6),
            smooth=True, fill="#ffedb3", outline="", tags=tag)
        # Fluffy crumbs, made from the freckle spots so they stay still
        for crumb_x, crumb_y in self.freckles:
            cx = x + crumb_x * 0.7 * scale
            cy = y + crumb_y * 0.5 * scale
            canvas.create_oval(cx - 7 * scale, cy - 4 * scale,
                               cx + 7 * scale, cy + 4 * scale,
                               fill="#fff7d6", outline="#f5dc95", tags=tag)

    def draw_foil(self, canvas, x, y, scale, tag):
        """Draw one crinkly piece of foil for every layer that is left."""
        piece_width = 2 * (SPUD_WIDTH + 10) * scale / FOIL_LAYERS
        left = x - (SPUD_WIDTH + 10) * scale
        for piece in range(self.foil_left):
            start = left + piece * piece_width
            top_edge = []
            bottom_edge = []
            for step in range(7):
                point_x = start + piece_width * step / 6
                across = (point_x - x) / ((SPUD_WIDTH + 10) * scale)
                bulge = math.sqrt(max(0.06, 1 - across * across))
                crinkle = 4 * scale * (-1) ** step
                tall = (SPUD_HEIGHT + 8) * scale * bulge
                top_edge.append((point_x, y - tall + crinkle))
                bottom_edge.append((point_x, y + tall + crinkle))
            points = []
            for point in top_edge + bottom_edge[::-1]:
                points.append(point[0])
                points.append(point[1])
            if piece % 2 == 0:
                color = "#cfd6dc"
            else:
                color = "#bcc5cd"
            canvas.create_polygon(points, fill=color, outline="#98a3ad",
                                  width=max(1, 2 * scale), tags=tag)
            # Shiny crinkle lines
            for step in range(1, 6):
                point_x, point_top = top_edge[step]
                tall = y - point_top
                if step % 2 == 0:
                    shine = "#f4f8fb"
                else:
                    shine = "#a3aeb8"
                canvas.create_line(point_x, y - tall * 0.75,
                                   point_x + 8 * scale, y - tall * 0.1,
                                   point_x - 5 * scale, y + tall * 0.65,
                                   fill=shine, width=max(1, 2 * scale),
                                   tags=tag)


# ----------------------------------------------------------------------
# CLASS 2: ONE SERVING OF A TOPPING
# ----------------------------------------------------------------------
class ToppingServing:
    def __init__(self, name, x, y):
        self.name = name
        self.x = x                   # measured from the middle of the spud
        self.y = y
        self.drop = 70               # how high above the spud it still is
        self.bits = []               # (x, y, random number from 0 to 1)
        for number in range(14):
            self.bits.append((random.uniform(-1, 1), random.uniform(-1, 1),
                              random.random()))

    def fall(self):
        self.drop = move_toward(self.drop, 0, 12)

    def draw(self, canvas, spud_x, spud_y, scale, tag):
        x = spud_x + self.x * scale
        y = spud_y + (self.y - self.drop) * scale
        draw_topping(canvas, self.name, x, y, scale, self.bits, tag)


def draw_dots(canvas, x, y, s, bits, spread, size, colors, tag):
    """Draw little round or bean-shaped bits."""
    for bit_x, bit_y, chance in bits:
        color = colors[int(chance * len(colors))]
        cx = x + bit_x * spread * s
        cy = y + bit_y * spread * 0.5 * s
        canvas.create_oval(cx - size * s, cy - size * 0.7 * s,
                           cx + size * s, cy + size * 0.7 * s,
                           fill=color, outline="", tags=tag)


def draw_shreds(canvas, x, y, s, bits, length, thickness, colors, tag):
    """Draw thin curly strips, like grated cheese."""
    for bit_x, bit_y, chance in bits:
        color = colors[int(chance * len(colors))]
        cx = x + bit_x * 30 * s
        cy = y + bit_y * 15 * s
        angle = chance * 20
        end_x = math.cos(angle) * length * s
        end_y = math.sin(angle) * length * 0.6 * s
        canvas.create_line(cx - end_x, cy - end_y, cx + 3 * s, cy - 3 * s,
                           cx + end_x, cy + end_y, smooth=True, fill=color,
                           width=max(1, thickness * s), capstyle="round",
                           tags=tag)


def draw_chunks(canvas, x, y, s, bits, size, color, outline, tag):
    """Draw chunky pieces, like tuna or chicken."""
    for bit_x, bit_y, chance in bits:
        cx = x + bit_x * 26 * s
        cy = y + bit_y * 12 * s
        big = size * (0.7 + chance * 0.5) * s
        canvas.create_polygon(cx - big, cy, cx - big * 0.4, cy - big * 0.7,
                              cx + big * 0.8, cy - big * 0.5, cx + big, cy,
                              cx + big * 0.3, cy + big * 0.6, smooth=True,
                              fill=color, outline=outline, tags=tag)


def draw_blob(canvas, x, y, s, width, height, color, outline, tag):
    canvas.create_polygon(get_lumpy_shape(x, y, width * s, height * s),
                          smooth=True, fill=color, outline=outline,
                          width=max(1, 2 * s), tags=tag)


def draw_butter_pat(canvas, x, y, s, color, tag):
    draw_blob(canvas, x, y + 5 * s, s, 32, 13, "#ffe27a", "", tag)
    canvas.create_polygon(x - 20 * s, y - 4 * s, x + 4 * s, y - 13 * s,
                          x + 22 * s, y - 4 * s, x - 2 * s, y + 6 * s,
                          fill=color, outline="#d9a92e", tags=tag)
    canvas.create_polygon(x - 20 * s, y - 4 * s, x - 2 * s, y + 6 * s,
                          x - 2 * s, y + 13 * s, x - 20 * s, y + 3 * s,
                          fill="#f2c33d", outline="#d9a92e", tags=tag)
    canvas.create_polygon(x - 2 * s, y + 6 * s, x + 22 * s, y - 4 * s,
                          x + 22 * s, y + 3 * s, x - 2 * s, y + 13 * s,
                          fill="#e8b430", outline="#d9a92e", tags=tag)


def draw_topping(canvas, name, x, y, s, bits, tag):
    """Choose how to draw each topping. s is the size (1 = full size)."""
    if name == "Salt":
        draw_dots(canvas, x, y, s, bits, 36, 2.2, ["#ffffff", "#dfe7ee"], tag)
    elif name == "Pepper":
        draw_dots(canvas, x, y, s, bits, 36, 2.2, ["#2f2a28", "#5b5048"], tag)
    elif name == "Spud Dust":
        draw_dots(canvas, x, y, s, bits, 36, 2.6,
                  ["#e0701f", "#c8451b", "#f0a030"], tag)
    elif name == "Butter":
        draw_butter_pat(canvas, x, y, s, "#ffdf66", tag)
    elif name == "Garlic Butter":
        draw_butter_pat(canvas, x, y, s, "#fff0a0", tag)
        draw_dots(canvas, x, y - 3 * s, s, bits[:8], 14, 2.2,
                  ["#4f8f3a", "#7db55a"], tag)
    elif name == "Sour Cream":
        draw_blob(canvas, x, y + 3 * s, s, 34, 16, "#f4f1ea", "#d8d2c4", tag)
        draw_blob(canvas, x - 2 * s, y - 4 * s, s, 22, 10, "#ffffff", "", tag)
        draw_blob(canvas, x + 2 * s, y - 11 * s, s, 9, 6, "#ffffff",
                  "#e2dccf", tag)
    elif name == "Beans":
        draw_blob(canvas, x, y, s, 36, 17, "#c9622c", "", tag)
        draw_dots(canvas, x, y, s, bits[:10], 26, 7,
                  ["#8f3f1c", "#a84f25", "#7a3216"], tag)
    elif name == "Tuna":
        draw_chunks(canvas, x, y, s, bits[:10], 11, "#e9c3a6", "#c79a7c", tag)
    elif name == "Garlic Chili Chicken":
        draw_chunks(canvas, x, y, s, bits[:8], 14, "#d9622b", "#97351a", tag)
        draw_dots(canvas, x, y - 2 * s, s, bits[8:], 26, 2.5,
                  ["#fff1c9", "#e02d1b"], tag)
    elif name == "Coleslaw":
        draw_shreds(canvas, x, y, s, bits, 11, 4,
                    ["#e4efc0", "#c5dd95", "#9a5fa5", "#f0903c"], tag)
    elif name == "Chili":
        draw_blob(canvas, x, y, s, 38, 18, "#8e2a17", "#6e1d0e", tag)
        draw_dots(canvas, x, y, s, bits, 28, 4.5,
                  ["#5c1a10", "#b5452a", "#d06a3a"], tag)
    elif name == "Cheese":
        draw_shreds(canvas, x, y, s, bits, 12, 4,
                    ["#ffb62e", "#ffcf4d", "#f59a1b"], tag)
    elif name == "Special Sauce":
        points = []
        for step in range(9):
            points.append(x + (step - 4) * 10 * s)
            points.append(y + 11 * s * (-1) ** step)
        canvas.create_line(points, smooth=True, fill="#ee8a6b",
                           width=max(1, 7 * s), capstyle="round", tags=tag)
        canvas.create_line(points, smooth=True, fill="#f9b394",
                           width=max(1, 2 * s), capstyle="round", tags=tag)
    else:
        # Crispy Onions
        draw_shreds(canvas, x, y, s, bits, 8, 6, ["#b8732a", "#8f5520"], tag)
        draw_shreds(canvas, x, y - 2 * s, s, bits, 7, 3,
                    ["#e3a548", "#d18f35"], tag)


# ----------------------------------------------------------------------
# CLASS 3: THE TOPPING BAR
# ----------------------------------------------------------------------
class ToppingBar:
    def __init__(self):
        self.menu = [
            "Salt", "Pepper", "Spud Dust", "Butter", "Garlic Butter",
            "Sour Cream", "Beans", "Tuna", "Garlic Chili Chicken",
            "Coleslaw", "Chili", "Cheese", "Special Sauce", "Crispy Onions"
        ]
        self.shakers = ["Salt", "Pepper", "Spud Dust"]
        self.items_per_row = 7
        self.holding = None          # the topping in the player's hand

    def get_spot(self, number):
        """Return the middle of a topping's tub on the shelves."""
        row = number // self.items_per_row
        column = number % self.items_per_row
        return 343 + column * 114, 366 + row * 86

    def find_topping(self, x, y):
        """Return the name of the topping under the mouse, or None."""
        for number in range(len(self.menu)):
            spot_x, spot_y = self.get_spot(number)
            if is_inside(x, y, spot_x - 54, spot_y - 28,
                         spot_x + 54, spot_y + 54):
                return self.menu[number]
        return None

    def choose_topping(self, spud, x, y):
        """Put the held topping on the spud. Returns a message."""
        if len(spud.servings) >= MAX_SERVINGS:
            return "That spud is piled sky high! Time for a tray."
        elif self.holding == "Butter" and "Garlic Butter" in spud.toppings:
            return "One kind of butter per spud, partner!"
        elif self.holding == "Garlic Butter" and "Butter" in spud.toppings:
            return "One kind of butter per spud, partner!"
        else:
            spud.add_topping(self.holding, x, y)
            return "Added " + self.holding + "! Add more, or click All Done."

    def draw_menu(self, canvas, tag):
        """Draw two shelves with every topping and its name."""
        for row in range(2):
            shelf_y = 336 + row * 86
            canvas.create_rectangle(280, shelf_y, 1094, shelf_y + 84,
                                    fill="#8a5a33", outline=DARK_WOOD,
                                    width=3, tags=tag)
            canvas.create_rectangle(283, shelf_y + 56, 1091, shelf_y + 82,
                                    fill=LIGHT_WOOD, outline="", tags=tag)

        sample = random.Random(7)    # same "random" picture every time
        for number in range(len(self.menu)):
            name = self.menu[number]
            x, y = self.get_spot(number)
            if name in self.shakers:
                draw_shaker(canvas, name, x, y, tag)
            else:
                canvas.create_rectangle(x - 47, y - 22, x + 47, y + 25,
                                        fill="#8d99a3", outline="#59646d",
                                        width=2, tags=tag)
                canvas.create_rectangle(x - 41, y - 17, x + 41, y + 20,
                                        fill="#5d6871", outline="", tags=tag)
                for pile in range(3):
                    bits = []
                    for bit in range(14):
                        bits.append((sample.uniform(-1, 1),
                                     sample.uniform(-1, 1), sample.random()))
                    draw_topping(canvas, name, x - 20 + pile * 20,
                                 y + 2 + (pile % 2) * 5, 0.6, bits, tag)
            canvas.create_text(x, y + 39, text=name, width=108,
                               justify="center", font=make_font(11),
                               fill=INK, tags=tag)


def draw_shaker(canvas, name, x, y, tag):
    if name == "Salt":
        color = "#ffffff"
        letter = "S"
    elif name == "Pepper":
        color = "#6a5f58"
        letter = "P"
    else:
        color = "#e8843c"
        letter = "SD"
    canvas.create_rectangle(x - 14, y - 10, x + 14, y + 25, fill=color,
                            outline=INK, width=2, tags=tag)
    canvas.create_arc(x - 14, y - 26, x + 14, y + 6, start=0, extent=180,
                      fill="#c3ccd3", outline=INK, width=2, tags=tag)
    canvas.create_oval(x - 10, y - 2, x + 10, y + 18, fill=CREAM,
                       outline="", tags=tag)
    canvas.create_text(x, y + 8, text=letter, font=make_font(12),
                       fill=INK, tags=tag)


# ----------------------------------------------------------------------
# CLASS 4: THE SERVING TRAY
# ----------------------------------------------------------------------
class ServingTray:
    def __init__(self):
        self.has_spud = False
        self.has_fork = False

    def add_spud(self):
        self.has_spud = True
        return "Snug as a bug! Now grab a fork."

    def add_fork(self):
        self.has_fork = True
        return "Looks delicious! Click your customer to serve."

    def draw_back(self, canvas, x, y, scale, tag):
        """The part of the tray behind the potato."""
        s = scale
        canvas.create_polygon(x - 185 * s, y - 22 * s, x + 185 * s, y - 22 * s,
                              x + 150 * s, y + 72 * s, x - 150 * s, y + 72 * s,
                              fill="#e9d9b8", outline="#b99b6b", width=2,
                              tags=tag)

    def draw_front(self, canvas, x, y, scale, tag):
        """The checkered front, which hugs the potato."""
        s = scale
        squares = 12
        for row in range(2):
            for square in range(squares):
                if (row + square) % 2 == 0:
                    color = RED
                else:
                    color = CREAM
                top = 34 + row * 24
                top_half = 168 - row * 10
                low_half = 158 - row * 10
                left_part = square / squares * 2 - 1
                right_part = (square + 1) / squares * 2 - 1
                canvas.create_polygon(
                    x + left_part * top_half * s, y + top * s,
                    x + right_part * top_half * s, y + top * s,
                    x + right_part * low_half * s, y + (top + 24) * s,
                    x + left_part * low_half * s, y + (top + 24) * s,
                    fill=color, outline="", tags=tag)
        canvas.create_line(x - 168 * s, y + 34 * s, x + 168 * s, y + 34 * s,
                           fill="#b99b6b", width=max(1, 4 * s), tags=tag)
        if self.has_fork:
            draw_fork(canvas, x + 120 * s, y - 45 * s, s, tag)


def draw_fork(canvas, x, y, scale, tag):
    """Draw a wooden fork standing up with its points at (x, y)."""
    s = scale
    for prong in range(-1, 2):
        canvas.create_line(x + prong * 8 * s, y - 28 * s, x + prong * 8 * s,
                           y, fill="#c08a4a", width=max(1, 5 * s),
                           capstyle="round", tags=tag)
    canvas.create_line(x - 8 * s, y, x + 8 * s, y, fill="#c08a4a",
                       width=max(1, 8 * s), capstyle="round", tags=tag)
    canvas.create_line(x, y, x - 4 * s, y + 62 * s, fill="#a9713f",
                       width=max(1, 8 * s), capstyle="round", tags=tag)


# ----------------------------------------------------------------------
# CLASS 5: THE CUSTOMERS
# ----------------------------------------------------------------------
class Customer:
    def __init__(self, menu):
        self.name = random.choice(CUSTOMER_NAMES)
        self.greeting = random.choice(GREETINGS)
        self.skin = random.choice(["#f2c9a1", "#d9a074", "#a86f45", "#7c4d2e"])
        self.shirt = random.choice(["#4f7c8a", "#8a5a83", "#6b8f4e", "#c98a2b"])
        self.hat = random.choice(["#7a4a25", "#b98a52", "#4b4039", "#a34a35"])
        self.x = SCREEN_WIDTH + 80
        self.hearts = 0
        self.wanted = self.make_order(menu)

    def make_order(self, menu):
        """Pick three toppings. Sometimes the customer wants a surprise!"""
        order = []
        if random.randint(1, 5) == 1:
            return order             # an empty order means "surprise me"
        while len(order) < 3:
            item = random.choice(menu)
            if item in order:
                continue
            elif item == "Butter" and "Garlic Butter" in order:
                continue
            elif item == "Garlic Butter" and "Butter" in order:
                continue
            else:
                order.append(item)
        return order

    def get_order_text(self):
        if len(self.wanted) == 0:
            return "Surprise me, partner! Make it however you like."
        else:
            return self.greeting + " " + ", ".join(self.wanted) + "."

    def taste(self, spud):
        """Give one, two or three hearts. Nobody is ever mean here."""
        matches = 0
        for item in self.wanted:
            if item in spud.toppings:
                matches = matches + 1

        if len(self.wanted) == 0:
            # A surprise order: more kinds of toppings, more love
            matches = min(3, len(spud.toppings))

        if matches == 3:
            self.hearts = 3
        elif matches == 2:
            self.hearts = 2
        else:
            self.hearts = 1

    def get_thanks(self):
        if self.hearts == 3:
            return "Yeehaw! Best spud in the whole West!"
        elif self.hearts == 2:
            return "Mmm, that's mighty tasty!"
        else:
            return "Not quite my order, but it sure is warm!"

    def draw(self, canvas, clock, is_walking, tag):
        x = self.x
        if is_walking:
            y = 205 + abs(math.sin(clock * 8)) * -6
        else:
            y = 205 + math.sin(clock * 2) * 1.5

        # Body and bandana
        canvas.create_polygon(x - 62, 350, x - 52, y + 62, x - 22, y + 40,
                              x + 22, y + 40, x + 52, y + 62, x + 62, 350,
                              smooth=True, fill=self.shirt, outline=INK,
                              width=2, tags=tag)
        canvas.create_rectangle(x - 11, y + 22, x + 11, y + 46,
                                fill=self.skin, outline="", tags=tag)
        canvas.create_polygon(x - 28, y + 38, x + 28, y + 38, x, y + 68,
                              fill=RED, outline=INK, width=2, tags=tag)
        # Face
        canvas.create_oval(x - 32, y - 34, x + 32, y + 36, fill=self.skin,
                           outline=INK, width=2, tags=tag)
        if self.hearts > 0 or clock % 4 < 0.15:
            for side in (-1, 1):     # happy (or blinking) closed eyes
                canvas.create_arc(x + side * 12 - 5, y - 4, x + side * 12 + 5,
                                  y + 6, start=0, extent=180, style="arc",
                                  outline=INK, width=2, tags=tag)
        else:
            for side in (-1, 1):
                canvas.create_oval(x + side * 12 - 3, y - 3, x + side * 12 + 3,
                                   y + 5, fill=INK, outline="", tags=tag)
        for side in (-1, 1):
            canvas.create_oval(x + side * 20 - 5, y + 7, x + side * 20 + 5,
                               y + 13, fill="#e8927c", outline="", tags=tag)
        canvas.create_arc(x - 9, y + 5, x + 9, y + 21, start=180, extent=180,
                          style="arc", outline=INK, width=2, tags=tag)
        # Cowboy hat
        canvas.create_polygon(x - 28, y - 20, x - 24, y - 58, x - 6, y - 52,
                              x + 6, y - 52, x + 24, y - 58, x + 28, y - 20,
                              smooth=True, fill=self.hat, outline=INK,
                              width=2, tags=tag)
        canvas.create_polygon(x - 58, y - 32, x - 30, y - 18, x + 30, y - 18,
                              x + 58, y - 32, x + 34, y - 8, x - 34, y - 8,
                              smooth=True, fill=self.hat, outline=INK,
                              width=2, tags=tag)


# ----------------------------------------------------------------------
# CLASS 6: TUMBLEWEEDS
# ----------------------------------------------------------------------
class Tumbleweed:
    def __init__(self):
        self.x = random.randint(250, SCREEN_WIDTH)
        self.twigs = []
        for number in range(26):
            self.twigs.append((random.uniform(0, 2 * math.pi),
                               random.uniform(0.5, 1)))
        self.pick_new_path()

    def pick_new_path(self):
        self.size = random.randint(12, 23)
        self.ground = HORIZON + self.size + random.randint(-4, 14)
        self.speed = random.uniform(1.5, 3.2)

    def roll(self):
        self.x = self.x + self.speed
        if self.x > SCREEN_WIDTH + 40:
            self.x = random.randint(-300, 200)
            self.pick_new_path()

    def draw(self, canvas, tag, lower=0):
        """Draw the tumbleweed. "lower" moves it down the screen."""
        ground = self.ground + lower
        turn = self.x / self.size
        bounce = abs(math.sin(self.x / 38)) * 16
        y = ground - bounce
        canvas.create_oval(self.x - self.size, ground + self.size - 4,
                           self.x + self.size, ground + self.size + 3,
                           fill="#cf9a5b", outline="", tags=tag)
        points = []
        for angle, distance in self.twigs:
            points.append(self.x + math.cos(angle + turn) * distance * self.size)
            points.append(y + math.sin(angle + turn) * distance * self.size)
        canvas.create_line(points, smooth=True, fill="#8a5f2d", width=2,
                           tags=tag)
        canvas.create_oval(self.x - self.size, y - self.size,
                           self.x + self.size, y + self.size, fill="",
                           outline="#a97a3f", width=2, tags=tag)


# ----------------------------------------------------------------------
# CLASS 7: BUTTONS
# ----------------------------------------------------------------------
class CozyButton:
    def __init__(self, label, x, y, width, color):
        self.label = label
        self.x = x
        self.y = y
        self.width = width
        self.color = color

    def is_hit(self, x, y):
        return is_inside(x, y, self.x - self.width / 2, self.y - 21,
                         self.x + self.width / 2, self.y + 21)

    def draw(self, canvas, mouse_x, mouse_y, tag):
        if self.is_hit(mouse_x, mouse_y):
            outline = "#ffe08a"
        else:
            outline = INK
        draw_rounded_box(canvas, self.x - self.width / 2, self.y - 21,
                         self.x + self.width / 2, self.y + 21,
                         self.color, outline, tag)
        canvas.create_text(self.x, self.y, text=self.label, fill="white",
                           font=make_font(17), tags=tag)


# ----------------------------------------------------------------------
# CLASS 8: THE COZY STAND (this runs the whole game)
# ----------------------------------------------------------------------
class CozyStand:
    def __init__(self):
        self.spuds_made = 0
        self.tips = 0
        self.shop_open = True

        self.window = tkinter.Tk()
        self.window.title("The Cozy Spud Stand")
        self.window.resizable(False, False)
        self.canvas = tkinter.Canvas(self.window, width=SCREEN_WIDTH,
                                     height=SCREEN_HEIGHT, bg="#8fd3ee",
                                     highlightthickness=0)
        self.canvas.pack()

        # Tell the window which method to run when something happens
        self.window.protocol("WM_DELETE_WINDOW", self.quit_game)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<Button-1>", self.on_click)
        self.window.bind("<Escape>", self.on_escape)
        self.window.bind("z", self.on_undo_key)

        self.mouse_x = 760
        self.mouse_y = 640
        self.clock = 0
        self.oven_door = 0           # 0 is closed and 1 is wide open
        self.holding_knife = False
        self.spud_x = OVEN_SPUD_X
        self.spud_y = OVEN_SPUD_Y
        self.spud_scale = 0.5
        self.message = "Welcome to the Cozy Spud Stand!"
        self.stage = "title"         # which part of the game we are in

        self.tumbleweeds = []
        for number in range(3):
            self.tumbleweeds.append(Tumbleweed())
        self.clouds = [320, 640, 980]

        self.bar = ToppingBar()
        self.customer = Customer(self.bar.menu)
        self.start_new_spud()

        self.title_spud = self.make_title_spud()

        self.start_button = CozyButton("Open the Stand", 560, 400, 210, RED)
        self.done_button = CozyButton("All Done!", 137, 572, 220, "#6b8f4e")
        self.undo_button = CozyButton("Undo Topping", 137, 624, 220, WOOD)
        self.over_button = CozyButton("Start Over", 137, 676, 220, "#8a6d5a")
        self.next_button = CozyButton("Next Customer", 137, 596, 220,
                                      "#6b8f4e")
        self.close_button = CozyButton("Close Up Shop", 137, 652, 220, RED)
        self.again_button = CozyButton("Open Again", 450, 480, 190, "#6b8f4e")
        self.quit_button = CozyButton("Head Home", 670, 480, 190, RED)

        self.draw_background()
        self.draw_stand()

    # ------------------------- MAIN GAME LOOP -------------------------
    def start_game(self):
        """Show the first frame, then let the window run the game."""
        self.run_one_frame()
        self.window.mainloop()

    def run_one_frame(self):
        """Update, draw, then set a timer to do it all again.

        This works like "while self.shop_open:", but the timer gives the
        window time to notice clicks in between frames.
        """
        if self.shop_open:
            self.update_game()
            self.draw_game()
            self.window.after(1000 // FRAMES_PER_SECOND, self.run_one_frame)
        else:
            self.window.destroy()

    def make_title_spud(self):
        """Make a finished potato to show off on the title screen."""
        spud = BakedSpud()
        spud.has_foil = False
        spud.is_cut = True
        spud.add_topping("Cheese", SPUD_X - 50, SPUD_Y)
        spud.add_topping("Sour Cream", SPUD_X, SPUD_Y)
        spud.add_topping("Chili", SPUD_X + 55, SPUD_Y)
        spud.add_topping("Butter", SPUD_X - 5, SPUD_Y - 12)
        for serving in spud.servings:
            serving.drop = 0
        return spud

    def quit_game(self):
        self.shop_open = False

    def start_new_spud(self):
        self.spud = BakedSpud()
        self.tray = ServingTray()
        self.bar.holding = None
        self.holding_knife = False
        self.spud_x = OVEN_SPUD_X
        self.spud_y = OVEN_SPUD_Y
        self.spud_scale = 0.5

    def new_customer(self):
        self.customer = Customer(self.bar.menu)
        self.start_new_spud()
        self.stage = "arrive"
        self.message = "Somebody's moseying over..."

    # ---------------------------- UPDATING ----------------------------
    def update_game(self):
        """Move everything a tiny bit. This runs 30 times a second."""
        self.clock = self.clock + 1 / FRAMES_PER_SECOND

        for tumbleweed in self.tumbleweeds:
            tumbleweed.roll()
        for number in range(len(self.clouds)):
            self.clouds[number] = self.clouds[number] + 0.25
            if self.clouds[number] > SCREEN_WIDTH + 80:
                self.clouds[number] = 150
        for serving in self.spud.servings:
            serving.fall()

        # The oven door swings open, then shuts when the spud is out
        if self.stage == "take_out":
            self.oven_door = move_toward(self.oven_door, 1, 0.12)
        else:
            self.oven_door = move_toward(self.oven_door, 0, 0.08)

        if self.stage == "arrive":
            self.customer.x = move_toward(self.customer.x, CUSTOMER_SPOT, 6)
            if self.customer.x == CUSTOMER_SPOT:
                self.stage = "open_oven"
                self.message = "Click the big oven to open it."
        elif self.stage == "to_board":
            if self.move_spud(SPUD_X, SPUD_Y, 1):
                self.stage = "unwrap"
        elif self.stage == "to_customer":
            if self.move_spud(self.customer.x - 75, 285, 0.3):
                self.finish_serving()
        elif self.stage == "leave":
            self.customer.x = move_toward(self.customer.x, 180, 8)
            self.spud_x = self.customer.x - 75
            if self.customer.x == 180:
                self.new_customer()

    def move_spud(self, goal_x, goal_y, goal_scale):
        """Glide the spud to a place. Returns True when it gets there."""
        self.spud_x = self.spud_x + (goal_x - self.spud_x) * 0.18
        self.spud_y = self.spud_y + (goal_y - self.spud_y) * 0.18
        self.spud_scale = (self.spud_scale
                           + (goal_scale - self.spud_scale) * 0.18)
        if abs(goal_x - self.spud_x) < 2 and abs(goal_y - self.spud_y) < 2:
            self.spud_x = goal_x
            self.spud_y = goal_y
            self.spud_scale = goal_scale
            return True
        else:
            return False

    def finish_serving(self):
        self.customer.taste(self.spud)
        self.spuds_made = self.spuds_made + 1
        self.tips = self.tips + self.customer.hearts
        self.stage = "happy"
        self.message = "Order served! Care to make another?"

    # ------------------------- MOUSE AND KEYS -------------------------
    def on_mouse_move(self, event):
        self.mouse_x = event.x
        self.mouse_y = event.y

    def on_mouse_drag(self, event):
        """Dragging the knife across the potato cuts it open."""
        distance = abs(event.x - self.mouse_x)
        self.mouse_x = event.x
        self.mouse_y = event.y
        if (self.stage == "cut" and self.holding_knife
                and is_on_spud(event.x, event.y)):
            self.spud.cut_progress = self.spud.cut_progress + distance
            if self.spud.cut_progress >= CUT_LENGTH:
                self.message = self.spud.prep_spud("cut")
                self.holding_knife = False
                self.stage = "toppings"

    def on_escape(self, event):
        self.bar.holding = None

    def on_undo_key(self, event):
        if self.stage == "toppings":
            self.spud.undo_topping()

    def on_click(self, event):
        """Decide what a click does, based on the stage of the game."""
        x = event.x
        y = event.y
        self.mouse_x = x
        self.mouse_y = y

        if self.stage == "title":
            if self.start_button.is_hit(x, y):
                self.new_customer()

        elif self.stage == "open_oven":
            if is_inside(x, y, 10, 120, 265, 530):
                self.stage = "take_out"
                self.message = "Cozy and warm! Click the foil spud."

        elif self.stage == "take_out":
            if is_inside(x, y, 45, 235, 230, 425):
                self.message = self.spud.prep_spud("oven")
                self.stage = "to_board"

        elif self.stage == "unwrap":
            if is_on_spud(x, y):
                self.message = self.spud.prep_spud("unwrap")
                if not self.spud.has_foil:
                    self.stage = "knife"

        elif self.stage == "knife":
            if is_inside(x, y, 805, 525, 858, 710):
                self.holding_knife = True
                self.stage = "cut"
                self.message = "Hold the mouse and drag across the spud."

        elif self.stage == "toppings":
            self.click_toppings(x, y)

        elif self.stage == "tray":
            if is_inside(x, y, 285, 530, 435, 710):
                self.message = self.tray.add_spud()
                self.stage = "fork"

        elif self.stage == "fork":
            if is_inside(x, y, 862, 525, 935, 710):
                self.message = self.tray.add_fork()
                self.stage = "serve"

        elif self.stage == "serve":
            if is_inside(x, y, 770, 110, 930, 335):
                self.stage = "to_customer"
                self.message = "Order up!"

        elif self.stage == "happy":
            if self.next_button.is_hit(x, y):
                self.stage = "leave"
                self.message = "Happy trails, " + self.customer.name + "!"
            elif self.close_button.is_hit(x, y):
                self.stage = "closed"

        elif self.stage == "closed":
            if self.again_button.is_hit(x, y):
                self.spuds_made = 0
                self.tips = 0
                self.new_customer()
            elif self.quit_button.is_hit(x, y):
                self.quit_game()

    def click_toppings(self, x, y):
        topping = self.bar.find_topping(x, y)
        if topping is not None:
            self.bar.holding = topping
            self.message = topping + " in hand. Click the spud to add it!"
        elif self.done_button.is_hit(x, y):
            self.bar.holding = None
            self.stage = "tray"
            self.message = "Yum! Click the trays to box it up."
        elif self.undo_button.is_hit(x, y):
            self.spud.undo_topping()
        elif self.over_button.is_hit(x, y):
            self.start_new_spud()
            self.stage = "open_oven"
            self.message = "Fresh start! Click the big oven to open it."
        elif is_on_spud(x, y):
            if self.bar.holding is None:
                self.message = "Pick a topping from the shelves first."
            else:
                self.message = self.bar.choose_topping(self.spud, x, y)

    # ----------------- DRAWING THINGS THAT NEVER MOVE -----------------
    def draw_background(self):
        """Sky, sun, mesas, saloon and cactuses. Drawn only once."""
        canvas = self.canvas
        for band in range(14):
            part = band / 13
            red = int(112 + part * 140)
            green = int(196 + part * 34)
            blue = int(232 - part * 42)
            color = "#%02x%02x%02x" % (red, green, blue)
            canvas.create_rectangle(0, band * 20, SCREEN_WIDTH,
                                    band * 20 + 20, fill=color, outline="",
                                    tags="sky")
        for ray in range(12):
            angle = ray / 12 * 2 * math.pi
            canvas.create_line(1005 + math.cos(angle) * 46,
                               140 + math.sin(angle) * 46,
                               1005 + math.cos(angle) * 62,
                               140 + math.sin(angle) * 62, fill="#ffe08a",
                               width=5, capstyle="round", tags="sky")
        canvas.create_oval(967, 102, 1043, 178, fill="#ffd95a",
                           outline="#ffeeb0", width=4, tags="sky")

        mesas = [(470, 120, 88, "#d9886a"), (720, 170, 70, "#cf7656"),
                 (1030, 140, 60, "#d9886a")]
        for x, width, height, color in mesas:
            top = HORIZON - height
            canvas.create_polygon(x - width, HORIZON, x - width * 0.6, top + 24,
                                  x - width * 0.5, top, x + width * 0.45, top,
                                  x + width * 0.6, top + 28, x + width, HORIZON,
                                  fill=color, outline="", tags="sky")
            canvas.create_line(x - width * 0.6, top + 30, x + width * 0.6,
                               top + 30, fill="#b9603f", width=4, tags="sky")
        canvas.create_rectangle(0, HORIZON, SCREEN_WIDTH, COUNTER_TOP + 10,
                                fill="#e6b877", outline="", tags="sky")
        canvas.create_polygon(560, HORIZON, 610, HORIZON, 760, 345, 420, 345,
                              fill="#f0cb92", outline="", tags="sky")

        # The saloon
        canvas.create_rectangle(300, 205, 430, 285, fill="#a8683d",
                                outline=INK, width=2, tags="sky")
        canvas.create_rectangle(292, 168, 438, 208, fill="#c08050",
                                outline=INK, width=2, tags="sky")
        canvas.create_text(365, 188, text="SALOON", font=make_font(20),
                           fill=CREAM, tags="sky")
        for window_x in (314, 396):
            canvas.create_rectangle(window_x, 222, window_x + 22, 250,
                                    fill="#ffe7a0", outline=INK, width=2,
                                    tags="sky")
        for door_x in (348, 366):
            canvas.create_rectangle(door_x, 236, door_x + 17, 272,
                                    fill=DARK_WOOD, outline=INK, tags="sky")

        for x, size in ((520, 1.0), (965, 1.25), (660, 0.6)):
            self.draw_cactus(x, HORIZON + 14 * size, size)

    def draw_cactus(self, x, y, size):
        green = "#5d8a4a"
        parts = [(0, 0, 0, -62), (-20, -24, -20, -44), (20, -32, 20, -54),
                 (-20, -24, 0, -24), (20, -32, 0, -32)]
        for x1, y1, x2, y2 in parts:
            if x1 == 0:
                thickness = 15 * size
            else:
                thickness = 10 * size
            self.canvas.create_line(x + x1 * size, y + y1 * size,
                                    x + x2 * size, y + y2 * size, fill=green,
                                    width=thickness, capstyle="round",
                                    tags="sky")

    def draw_stand(self):
        """The inside of the stand. Drawn only once."""
        canvas = self.canvas
        # Wall behind the oven, window posts and the counter
        canvas.create_rectangle(0, 60, 274, 560, fill="#b98352", outline="",
                                tags="stand")
        for line_x in range(0, 274, 46):
            canvas.create_line(line_x, 60, line_x, 560, fill="#a06d40",
                               width=3, tags="stand")
        canvas.create_rectangle(262, COUNTER_TOP, SCREEN_WIDTH, 512,
                                fill=DARK_WOOD, outline="", tags="stand")
        canvas.create_rectangle(266, 60, 282, 340, fill=DARK_WOOD,
                                outline=INK, width=2, tags="stand")
        canvas.create_rectangle(1086, 60, 1102, 340, fill=DARK_WOOD,
                                outline=INK, width=2, tags="stand")
        canvas.create_rectangle(0, 508, SCREEN_WIDTH, SCREEN_HEIGHT,
                                fill=LIGHT_WOOD, outline="", tags="stand")
        for line_y in (562, 616, 670):
            canvas.create_line(0, line_y, SCREEN_WIDTH, line_y,
                               fill="#c48f52", width=3, tags="stand")
        self.bar.draw_menu(canvas, "stand")

        # Striped awning
        stripe = 55
        for number in range(SCREEN_WIDTH // stripe):
            if number % 2 == 0:
                color = RED
            else:
                color = CREAM
            left = number * stripe
            canvas.create_oval(left, 42, left + stripe, 80, fill=color,
                               outline="#a34a35", tags="stand")
            canvas.create_rectangle(left, 0, left + stripe, 61, fill=color,
                                    outline="", tags="stand")

        # Oven body (the door is drawn every frame because it moves)
        draw_rounded_box(canvas, 14, 126, 260, 532, "#5f7f80", INK, "stand")
        canvas.create_rectangle(26, 140, 248, 196, fill="#4c6869",
                                outline=INK, width=2, tags="stand")
        for knob_x in (55, 95, 179, 219):
            canvas.create_oval(knob_x - 13, 155, knob_x + 13, 181, fill=CREAM,
                               outline=INK, width=2, tags="stand")
            canvas.create_line(knob_x, 168, knob_x + 6, 158, fill=INK,
                               width=3, tags="stand")
        canvas.create_text(137, 168, text="SPUDS", font=make_font(13),
                           fill="#ffd98a", tags="stand")

        # Cutting board
        draw_rounded_box(canvas, 448, 520, 792, 706, "#c98f52", DARK_WOOD,
                         "stand")
        for line_y in (556, 600, 650):
            canvas.create_line(462, line_y, 778, line_y, fill="#b97f45",
                               width=2, tags="stand")

        # Stack of paper trays
        for number in range(4):
            y = 655 - number * 22
            canvas.create_polygon(296, y - 14, 424, y - 14, 408, y + 24,
                                  312, y + 24, fill="#e9d9b8",
                                  outline="#b99b6b", width=2, tags="stand")
            for square in range(0, 6, 2):
                canvas.create_rectangle(316 + square * 15, y + 4,
                                        331 + square * 15, y + 18, fill=RED,
                                        outline="", tags="stand")
        canvas.create_text(360, 695, text="Trays", font=make_font(14),
                           fill=INK, tags="stand")

        # Cup of forks
        for fork_x in (878, 898, 918):
            draw_fork(canvas, fork_x, 568, 0.7, "stand")
        canvas.create_polygon(870, 600, 926, 600, 919, 678, 877, 678,
                              fill="#7fa8a8", outline=INK, width=2,
                              tags="stand")
        canvas.create_text(898, 695, text="Forks", font=make_font(14),
                           fill=INK, tags="stand")
        canvas.create_text(831, 695, text="Knife", font=make_font(14),
                           fill=INK, tags="stand")

    # ----------------------- DRAWING EVERY FRAME ----------------------
    def draw_game(self):
        """Erase the moving things and draw them in their new places."""
        canvas = self.canvas
        canvas.delete("back")
        canvas.delete("front")

        # 1. Outside things, which must be BEHIND the stand
        for cloud_x in self.clouds:
            for puff_x, puff_y, size in ((-30, 4, 17), (0, -4, 24), (30, 5, 16)):
                canvas.create_oval(cloud_x + puff_x - size, 118 + puff_y - size,
                                   cloud_x + puff_x + size,
                                   118 + puff_y + size * 0.7, fill="#fffaf0",
                                   outline="", tags="back")
        for tumbleweed in self.tumbleweeds:
            tumbleweed.draw(canvas, "back")
        if self.stage != "title" and self.stage != "closed":
            is_walking = self.stage == "arrive" or self.stage == "leave"
            self.customer.draw(canvas, self.clock, is_walking, "back")
            if self.stage == "leave":
                self.draw_spud_and_tray("back")
        canvas.tag_raise("stand")

        # 2. Inside things, in FRONT of the stand
        self.draw_oven_door()
        if self.stage == "title":
            self.draw_title()
        elif self.stage == "closed":
            self.draw_closing_screen()
        else:
            self.draw_play_screen()

    def draw_play_screen(self):
        canvas = self.canvas
        if not self.holding_knife:
            self.draw_knife(831, 540)
        if not self.spud.in_oven and self.stage != "leave":
            self.draw_spud_and_tray("front")
        if self.stage == "cut":
            canvas.create_line(SPUD_X - 120, SPUD_Y, SPUD_X + 120, SPUD_Y,
                               fill=CREAM, width=3, dash=(8, 6), tags="front")
        if (self.stage in ("knife", "cut", "toppings", "tray")):
            self.draw_steam()

        self.draw_highlight()
        self.draw_order_ticket()
        self.draw_signs()
        if self.stage == "happy":
            self.draw_speech(self.customer.get_thanks())
            for number in range(self.customer.hearts):
                float_y = math.sin(self.clock * 3 + number) * 6
                draw_heart(canvas, CUSTOMER_SPOT - 34 + number * 34,
                           126 + float_y, 13, "#e5566d", "front")
            self.next_button.draw(canvas, self.mouse_x, self.mouse_y, "front")
            self.close_button.draw(canvas, self.mouse_x, self.mouse_y, "front")
        elif self.stage not in ("arrive", "leave", "to_customer"):
            self.draw_speech(self.customer.get_order_text())
        if self.stage == "toppings":
            for button in (self.done_button, self.undo_button,
                           self.over_button):
                button.draw(canvas, self.mouse_x, self.mouse_y, "front")
        self.draw_hands()

    def draw_spud_and_tray(self, tag):
        if self.tray.has_spud:
            self.tray.draw_back(self.canvas, self.spud_x, self.spud_y,
                                self.spud_scale, tag)
        self.spud.draw(self.canvas, self.spud_x, self.spud_y,
                       self.spud_scale, tag)
        if self.tray.has_spud:
            self.tray.draw_front(self.canvas, self.spud_x, self.spud_y,
                                 self.spud_scale, tag)

    def draw_oven_door(self):
        canvas = self.canvas
        # The warm glowing inside
        glow = int(150 + math.sin(self.clock * 3) * 18)
        canvas.create_rectangle(36, 226, 238, 432,
                                fill="#%02x%02x%02x" % (250, glow, 62),
                                outline=INK, width=3, tags="front")
        for rack_y in (302, 386):
            canvas.create_line(38, rack_y, 236, rack_y, fill="#7a3f1d",
                               width=4, tags="front")
        if self.oven_door > 0:
            if self.spud.in_oven:
                self.spud.draw(canvas, OVEN_SPUD_X, OVEN_SPUD_Y, 0.5, "front")
        # The door gets shorter as it folds down toward us
        door_top = 226 + 206 * self.oven_door
        if self.oven_door < 1:
            canvas.create_rectangle(36, door_top, 238, 432, fill="#476263",
                                    outline=INK, width=3, tags="front")
            if self.oven_door < 0.4:
                canvas.create_rectangle(66, door_top + 46, 208, 408,
                                        fill="#e08a3c", outline=INK, width=3,
                                        tags="front")
                canvas.create_line(86, 398, 120, door_top + 62,
                                   fill="#f3b36e", width=6, tags="front")
                canvas.create_line(70, door_top + 22, 204, door_top + 22,
                                   fill="#dfe6e8", width=9, capstyle="round",
                                   tags="front")
        if self.oven_door > 0:
            reach = 70 * self.oven_door
            canvas.create_polygon(36, 432, 238, 432, 238 + reach * 0.25,
                                  432 + reach, 36 - reach * 0.25, 432 + reach,
                                  fill="#54726f", outline=INK, width=3,
                                  tags="front")

    def draw_knife(self, x, y):
        """Draw the little knife with its tip at (x, y)."""
        canvas = self.canvas
        canvas.create_polygon(x, y, x + 14, y + 26, x + 14, y + 78, x - 4,
                              y + 78, x - 4, y + 20, fill="#e3e9ed",
                              outline="#7f8b94", width=2, tags="front")
        canvas.create_line(x + 5, y + 82, x + 5, y + 132, fill=RED, width=16,
                           capstyle="round", tags="front")

    def draw_steam(self):
        for number in range(3):
            points = []
            base_x = self.spud_x - 60 + number * 60
            for step in range(6):
                wiggle = math.sin(self.clock * 3 + step + number * 2) * 8
                points.append(base_x + wiggle)
                points.append(self.spud_y - 55 - step * 9)
            self.canvas.create_line(points, smooth=True, fill="#fff8ea",
                                    width=4, capstyle="round", tags="front")

    def draw_highlight(self):
        """Put a golden, pulsing box around the thing to click next."""
        box = None
        if self.stage == "open_oven":
            box = (14, 126, 260, 532)
        elif self.stage == "take_out":
            box = (52, 305, 222, 396)
        elif self.stage == "knife":
            box = (808, 530, 856, 708)
        elif self.stage == "tray":
            box = (288, 562, 432, 708)
        elif self.stage == "fork":
            box = (866, 536, 930, 708)
        elif self.stage == "serve":
            box = (782, 132, 918, 333)
        elif self.stage == "toppings":
            # Here the box follows the mouse along the topping shelves
            for number in range(len(self.bar.menu)):
                x, y = self.bar.get_spot(number)
                name = self.bar.menu[number]
                hover = self.bar.find_topping(self.mouse_x, self.mouse_y)
                if name == hover or name == self.bar.holding:
                    self.canvas.create_rectangle(x - 54, y - 27, x + 54,
                                                 y + 53, outline="#ffe08a",
                                                 width=4, tags="front")
        if box is not None:
            thickness = 4 + math.sin(self.clock * 5) * 2
            self.canvas.create_rectangle(box, outline="#ffe08a",
                                         width=thickness, tags="front")

    def draw_order_ticket(self):
        """The paper ticket that shows what the customer wants."""
        canvas = self.canvas
        canvas.create_polygon(946, 528, 1088, 522, 1092, 702, 950, 706,
                              fill="#fffdf2", outline="#c9b68c", width=2,
                              tags="front")
        canvas.create_text(1019, 545, text=self.customer.name + "'s Spud",
                           font=make_font(14), fill=RED, tags="front")
        canvas.create_line(960, 560, 1078, 558, fill="#c9b68c", width=2,
                           tags="front")
        if len(self.customer.wanted) == 0:
            canvas.create_text(1019, 620, text="Surprise me!\nAnything goes.",
                               justify="center", font=make_font(15),
                               fill=INK, tags="front")
        for number in range(len(self.customer.wanted)):
            item = self.customer.wanted[number]
            y = 586 + number * 42
            canvas.create_rectangle(958, y - 8, 974, y + 8, outline=INK,
                                    fill="white", width=2, tags="front")
            if item in self.spud.toppings:
                canvas.create_line(961, y, 966, y + 6, 976, y - 9,
                                   fill="#5a9a3c", width=4, tags="front")
            canvas.create_text(982, y, text=item, anchor="w", width=104,
                               font=make_font(13), fill=INK, tags="front")

    def draw_signs(self):
        canvas = self.canvas
        for rope_x in (340, 750):
            canvas.create_line(rope_x, 40, rope_x, 68, fill="#d8b987",
                               width=4, tags="front")
        draw_rounded_box(canvas, 290, 62, 800, 102, WOOD, INK, "front")
        canvas.create_text(545, 82, text=self.message, font=make_font(16),
                           fill=CREAM, tags="front")
        draw_rounded_box(canvas, 16, 84, 258, 118, WOOD, INK, "front")
        score = "Served: " + str(self.spuds_made) + "    Tips: $" + str(self.tips)
        canvas.create_text(137, 101, text=score, font=make_font(16),
                           fill=CREAM, tags="front")

    def draw_speech(self, words):
        canvas = self.canvas
        draw_rounded_box(canvas, 490, 122, 760, 218, "#fffdf2", INK, "front")
        canvas.create_polygon(756, 180, 792, 194, 756, 200, fill="#fffdf2",
                              outline="", tags="front")
        canvas.create_line(759, 180, 792, 194, 759, 200, fill=INK, width=3,
                           tags="front")
        canvas.create_text(625, 170, text=words, width=246, justify="center",
                           font=make_font(15), fill=INK, tags="front")

    def draw_hands(self):
        """Your own two hands, because the game is in first person."""
        # Wear oven mitts for hot jobs and clean gloves for the rest
        if self.stage in ("arrive", "open_oven", "take_out", "to_board"):
            color = RED
            edge = "#8f3a29"
        else:
            color = "#f7efe0"
            edge = "#b5a58c"

        # The left hand rests beside the cutting board
        self.draw_arm(395, SCREEN_HEIGHT + 60, 452, 690, color, edge, 1)

        # The right hand follows the mouse and holds things
        x = self.mouse_x
        y = self.mouse_y
        if self.holding_knife:
            self.draw_knife(x, y)
            hand_x = x + 10
            hand_y = y + 112
        elif self.bar.holding is not None:
            self.draw_held_topping(x, y)
            hand_x = x + 48
            hand_y = y + 42
        else:
            hand_x = x + 22
            hand_y = y + 34
        self.draw_arm(hand_x + 110, SCREEN_HEIGHT + 60, hand_x, hand_y,
                      color, edge, -1)

    def draw_arm(self, start_x, start_y, hand_x, hand_y, color, edge, thumb):
        canvas = self.canvas
        # The sleeve is narrow at the wrist and wide near us, which makes
        # it look like our own arm reaching into the picture
        wrist_y = hand_y + 18
        if wrist_y < start_y:
            canvas.create_polygon(hand_x - 17, wrist_y, hand_x + 17, wrist_y,
                                  start_x + 42, start_y, start_x - 42, start_y,
                                  fill="#4f7c8a", outline=INK, width=3,
                                  tags="front")
        canvas.create_oval(hand_x - 21, hand_y - 18, hand_x + 21, hand_y + 26,
                           fill=color, outline=edge, width=2, tags="front")
        for finger in range(3):
            finger_x = hand_x - 12 + finger * 12
            canvas.create_oval(finger_x - 7, hand_y - 28, finger_x + 7,
                               hand_y + 4, fill=color, outline=edge, width=2,
                               tags="front")
        canvas.create_oval(hand_x + thumb * 20 - 8, hand_y - 12,
                           hand_x + thumb * 20 + 8, hand_y + 14, fill=color,
                           outline=edge, width=2, tags="front")

    def draw_held_topping(self, x, y):
        """Hold a shaker for seasonings and a big spoon for the rest."""
        name = self.bar.holding
        if name in self.bar.shakers:
            draw_shaker(self.canvas, name, x + 18, y + 6, "front")
        else:
            self.canvas.create_line(x + 8, y + 4, x + 62, y + 50,
                                    fill="#b98a52", width=9, capstyle="round",
                                    tags="front")
            self.canvas.create_oval(x - 26, y - 15, x + 26, y + 15,
                                    fill="#d3a868", outline=INK, width=2,
                                    tags="front")
            bits = []
            for number in range(14):
                bits.append((math.sin(number * 5), math.cos(number * 3),
                             number / 14))
            draw_topping(self.canvas, name, x, y - 4, 0.6, bits, "front")

    def draw_title(self):
        canvas = self.canvas
        draw_rounded_box(canvas, 320, 130, 800, 460, WOOD, INK, "front")
        draw_rounded_box(canvas, 334, 144, 786, 446, CREAM, DARK_WOOD, "front")
        canvas.create_text(560, 190, text="The Cozy Spud Stand", fill=RED,
                           font=make_font(36), tags="front")
        self.title_spud.draw(canvas, 560, 275, 0.75, "front")
        canvas.create_text(560, 350, text="Warm spuds, sunny skies, no hurry.",
                           font=make_font(17, "italic"), fill=INK,
                           tags="front")
        self.start_button.draw(canvas, self.mouse_x, self.mouse_y, "front")

    def draw_closing_screen(self):
        """A quiet sunset at the end of the day."""
        canvas = self.canvas
        colors = ["#4a3b63", "#6f4a70", "#9c5b72", "#c9705f", "#e8935a",
                  "#f5b865"]
        for number in range(len(colors)):
            canvas.create_rectangle(0, number * 95, SCREEN_WIDTH,
                                    number * 95 + 95, fill=colors[number],
                                    outline="", tags="front")
        canvas.create_oval(470, 480, 650, 660, fill="#ffdf8a", outline="",
                           tags="front")
        canvas.create_rectangle(0, 570, SCREEN_WIDTH, SCREEN_HEIGHT,
                                fill="#5a3527", outline="", tags="front")
        for tumbleweed in self.tumbleweeds:
            tumbleweed.draw(canvas, "front", 300)
        draw_rounded_box(canvas, 320, 150, 800, 430, CREAM, DARK_WOOD, "front")
        canvas.create_text(560, 195, text="Closing Time", font=make_font(34),
                           fill=RED, tags="front")
        if self.spuds_made == 1:
            served = "You served 1 warm spud"
        else:
            served = "You served " + str(self.spuds_made) + " warm spuds"
        words = (served + "\nand earned $" + str(self.tips) + " in tips.\n\n"
                 + self.get_rank() + "\nThanks for playing!")
        canvas.create_text(560, 320, text=words, justify="center",
                           font=make_font(21), fill=INK, tags="front")
        self.again_button.draw(canvas, self.mouse_x, self.mouse_y, "front")
        self.quit_button.draw(canvas, self.mouse_x, self.mouse_y, "front")

    def get_rank(self):
        """Give the player a title based on their average tip."""
        average = self.tips / max(1, self.spuds_made)
        if average == 3:
            return "Rank: Legendary Spud Wrangler"
        elif average >= 2:
            return "Rank: Trusty Tater Cook"
        else:
            return "Rank: Friendly Spud Rookie"


# ----------------------------------------------------------------------
# START THE GAME
# ----------------------------------------------------------------------
if __name__ == "__main__":
    if tkinter.TkVersion < 8.6:
        # Old versions of Tk open a blank window on newer Macs
        print("This Python is too old to draw the game window.")
        print("Install the newest Python from https://www.python.org/downloads/")
        print("Then open a new terminal and run the game again.")
    else:
        stand = CozyStand()
        stand.start_game()
