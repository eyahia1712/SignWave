"""Draw the surface textures for the SignWave / ESP-Mosaico 3D model.

All artwork is drawn here (not copied from Espressif's photos), following the layout
of the ESP-Mosaico V1.2 boards shown in Espressif's public user guide.
Output: tex/*.png|jpg, 2048 px for boards, sized to the model's mm proportions.
"""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tex")
os.makedirs(OUT, exist_ok=True)
FONT = "/System/Library/Fonts/HelveticaNeue.ttc"
MONO = "/System/Library/Fonts/SFNSMono.ttf"
def f(size, bold=False, mono=False):
    if mono: return ImageFont.truetype(MONO, size)
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)

PCB = (17, 18, 20)
MASK_HI = (28, 30, 33)
GOLD = (214, 172, 92)
SILK = (236, 236, 236)
random.seed(7)

def traces(d, n, box, w=3):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = random.randint(x0, x1), random.randint(y0, y1)
        for _ in range(random.randint(2, 5)):
            if random.random() < .5: nx, ny = x + random.choice([-1, 1]) * random.randint(40, 260), y
            else: nx, ny = x, y + random.choice([-1, 1]) * random.randint(40, 260)
            nx, ny = max(x0, min(x1, nx)), max(y0, min(y1, ny))
            d.line([(x, y), (nx, ny)], fill=MASK_HI, width=w); x, y = nx, ny

def vias(d, n, box):
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = random.randint(x0, x1), random.randint(y0, y1)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(60, 62, 66)); d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(10, 10, 10))

def mount_ring(d, cx, cy, r=46):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD)
    d.ellipse((cx - r * .55, cy - r * .55, cx + r * .55, cy + r * .55), fill=(236, 232, 220))

def board_base(size=2048, notch=150):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # board outline with the corner notches seen on the real boards
    s, n = size, notch
    poly = [(n, 0), (s - n, 0), (s - n, n * .45), (s, n * .45), (s, s - n * .45), (s - n, s - n * .45), (s - n, s), (n, s), (n, s - n * .45), (0, s - n * .45), (0, n * .45), (n, n * .45)]
    d.polygon(poly, fill=PCB)
    return im, d

# ---------------------------------------------------------------- coreboard (top side)
def coreboard():
    S = 2048
    im, d = board_base(S)
    traces(d, 160, (180, 160, S - 180, S - 160))
    vias(d, 260, (180, 160, S - 180, S - 160))
    for cx, cy in [(330, 330), (S - 330, 330), (330, S - 330), (S - 330, S - 330)]:
        mount_ring(d, cx, cy)
    # silkscreen
    d.text((1000, 300), "ESP", font=f(140, True), fill=SILK)
    d.text((1000 + d.textlength("ESP", font=f(140, True)) + 4, 300), "-Mosaico", font=f(140), fill=SILK)
    d.rounded_rectangle((995, 470, 1500, 560), 8, fill=SILK); d.text((1015, 470), "Coreboard", font=f(84, True), fill=PCB)
    d.text((1000, 600), "V1.2", font=f(70), fill=SILK); d.text((1000, 680), "260821", font=f(70), fill=SILK)
    d.text((520, 430), "ESP32-S31", font=f(44), fill=SILK)
    d.text((1010, 870), "IMU", font=f(40, True), fill=SILK)
    d.rectangle((1000, 860, 1160, 1000), outline=SILK, width=4)
    d.text((1660, 990), "MAC", font=f(40, True), fill=SILK)
    d.text((520, 1150), "MAC", font=f(40, True), fill=SILK)
    d.text((910, 1720), "CHR", font=f(52, True), fill=SILK)
    # component footprints (3D parts sit on top of these)
    for (x, y, w, h) in [(540, 900, 300, 250), (850, 900, 230, 250), (1600, 1130, 120, 160), (1400, 1250, 170, 120), (700, 1250, 160, 120), (1220, 1470, 180, 110), (1430, 1560, 130, 110), (560, 1450, 130, 130)]:
        d.rectangle((x - 8, y - 8, x + w + 8, y + h + 8), outline=SILK, width=3)
    for _ in range(140):  # small passives
        x, y = random.randint(220, S - 220), random.randint(220, S - 220)
        w, h = random.choice([(28, 14), (14, 28), (22, 12), (12, 22)])
        d.rectangle((x, y, x + w, y + h), fill=random.choice([(70, 60, 40), (150, 140, 120), (40, 40, 40)]))
        d.rectangle((x - 3, y - 3, x + 3, y + h + 3), fill=(190, 190, 190))
    # Espressif-style pad clusters near the edges
    for x in range(720, 1320, 60): d.rectangle((x, 160, x + 30, 205), fill=GOLD)
    im.save(os.path.join(OUT, "coreboard.png"))

# ---------------------------------------------------------------- baseboard (top side)
def baseboard():
    S = 2048
    im, d = board_base(S)
    traces(d, 120, (300, 200, S - 300, S - 200))
    vias(d, 160, (300, 200, S - 300, S - 200))
    for cx, cy in [(260, 280), (S - 260, 280), (260, S - 280), (S - 260, S - 280)]:
        mount_ring(d, cx, cy)
    # header through-hole rows (left and right), 2 x 10
    for side in (0, 1):
        x0 = 330 if side == 0 else S - 420
        for r in range(10):
            for c in range(2):
                cx, cy = x0 + c * 90, 520 + r * 112
                d.ellipse((cx - 24, cy - 24, cx + 24, cy + 24), fill=(205, 205, 205)); d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(20, 20, 20))
    # bottom row of test pads
    for k in range(7):
        x = 580 + k * 140
        d.rounded_rectangle((x, S - 170, x + 90, S - 110), 8, fill=GOLD)
    d.text((880, S - 300), "2634", font=f(58), fill=SILK)
    im.save(os.path.join(OUT, "baseboard.png"))

# ---------------------------------------------------------------- back cover (outside)
def backcover():
    S = 2048
    im = Image.new("RGB", (S, S), (14, 14, 15))
    d = ImageDraw.Draw(im)
    # faint brushed texture
    for y in range(0, S, 3):
        v = 14 + random.randint(0, 3); d.line([(0, y), (S, y)], fill=(v, v, v + 1))
    d.text((S // 2, 330), "ESP-MOSAICO", font=f(118, True), fill=(236, 236, 236), anchor="mm")
    d.text((S // 2, 440), "SignWave edition", font=f(56), fill=(160, 160, 160), anchor="mm")
    # QR-like block (decorative pattern, not a real code)
    q, x0, y0 = 26, S // 2 - 13 * 26 // 2 - 120, 640
    for r in range(17):
        for c in range(17):
            if random.random() < .5 or (r < 4 and c < 4) or (r < 4 and c > 12) or (r > 12 and c < 4):
                d.rectangle((x0 + c * q, y0 + r * q, x0 + c * q + q - 2, y0 + r * q + q - 2), fill=(236, 236, 236))
    # 7 gold pads with labels
    labels = ["GND", "BOOT", "RST", "RX", "TX", "5V", "GND"]
    for k, lab in enumerate(labels):
        x = 470 + k * 170
        d.rounded_rectangle((x, 1360, x + 120, 1440), 10, fill=GOLD)
        d.text((x + 60, 1500), lab, font=f(46), fill=(200, 200, 200), anchor="mm")
    im = im.filter(ImageFilter.GaussianBlur(.6))
    im.save(os.path.join(OUT, "backcover.jpg"), quality=90)

# ---------------------------------------------------------------- side pin labels (left and right edges)
def side_label(name, rows):
    W, H = 1024, 256          # the label strip runs along the edge (W) by the shell height (H)
    im = Image.new("RGB", (W, H), (246, 246, 244))
    d = ImageDraw.Draw(im)
    cw = W / len(rows)
    for k, (a, b, hot) in enumerate(rows):
        x = k * cw
        d.rectangle((x, 0, x + cw, H - 1), outline=(30, 30, 30), width=3)
        d.line([(x, H / 2), (x + cw, H / 2)], fill=(30, 30, 30), width=3)
        if hot: d.rectangle((x + 3, 3, x + cw - 3, H / 2 - 2), fill=(236, 90, 41))
        d.text((x + cw / 2, H * .27), a, font=f(46 if len(a) < 4 else 32), fill=(255, 255, 255) if hot else (20, 20, 20), anchor="mm")
        d.text((x + cw / 2, H * .75), b, font=f(46), fill=(20, 20, 20), anchor="mm")
    im.save(os.path.join(OUT, name), quality=92)

# ---------------------------------------------------------------- screen (girl signing)
def screen():
    src = os.path.join(HERE, "..", "signwave-web", "src", "girl-signing.png")
    g = Image.open(src).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    g.save(os.path.join(OUT, "screen.jpg"), quality=90)

coreboard(); baseboard(); backcover(); screen()
side_label("label_right.jpg", [("3V", "GND", True), ("IN", "5V", False), ("UART", "0", False), ("38", "1", False), ("39", "5", False), ("10", "11", False), ("47", "46", False), ("CODEC", "", False)])
side_label("label_left.jpg", [("55", "53", False), ("19", "48", False), ("18", "13", False), ("17", "12", False), ("16", "14", False), ("USJ", "4", False), ("IN", "5V", False), ("3V", "GND", True)])
print("textures:", sorted(os.listdir(OUT)))

# ---------------------------------------------------------------- battery wrap
def battery():
    W, H = 1024, 600
    im = Image.new("RGB", (W, H), (222, 160, 52))
    d = ImageDraw.Draw(im)
    for y in range(H):  # soft sheen of the amber polyimide film
        v = int(30 * (1 - abs(y - H * .35) / (H * .65)))
        d.line([(0, y), (W, y)], fill=(min(255, 222 + v), min(255, 160 + v), 52 + v // 2))
    d.rectangle((360, 120, 960, 480), fill=(238, 232, 214))
    d.text((390, 150), "501220 65mAh", font=f(74), fill=(40, 40, 40))
    d.text((390, 300), "0.2405Wh 2GH", font=f(74), fill=(40, 40, 40))
    im.save(os.path.join(OUT, "battery.jpg"), quality=90)
battery()
