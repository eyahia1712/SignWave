"""Build SignWave website images.
Usage: python3 build_images.py [girl_image]
Puts the signing-girl picture onto the device screen in the hand photo (perspective warp)
and onto the front-view device, and resizes team photos."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))           # ATOX x APU
REF = os.path.join(ROOT, "design-reference")
OUT = os.path.join(HERE, "..", "assets")
girl_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "girl-signing-preview-200.png")
girl = Image.open(girl_path).convert("RGB")
w = min(girl.size); girl = girl.crop(((girl.width-w)//2, (girl.height-w)//2, (girl.width+w)//2, (girl.height+w)//2))

def rounded_mask(size, r, ss=4):
    m = Image.new("L", (size[0]*ss, size[1]*ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0]*ss-1, size[1]*ss-1), r*ss, fill=255)
    return m.resize(size, Image.LANCZOS)

def coeffs(dst, src):
    # perspective coefficients mapping output (dst) points to input (src) points
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u*x, -u*y], [0, 0, 0, x, y, 1, -v*x, -v*y]]
        B += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()

# ---------- 1. hand photo ----------
hand = Image.open(os.path.join(REF, "mosaico-hand-original.webp")).convert("RGB")
quad = [(1338, 205.5), (1761.5, 251.5), (1759.5, 705.5), (1338, 674)]   # TL TR BR BL of the screen
S = 1200                                                                  # working size of the flat screen
from PIL import ImageEnhance
m = int(S*0.03)                                                           # thin dark bezel like a real display
content = ImageEnhance.Brightness(girl.resize((S-2*m, S-2*m), Image.LANCZOS)).enhance(0.92)
content = ImageEnhance.Contrast(content).enhance(1.04)
screen = Image.new("RGB", (S, S), (19, 19, 21))
screen.paste(content, (m, m), rounded_mask(content.size, int(S*0.055)))
# soft glass: a faint top-left sheen like the original screen
sheen = Image.new("L", (S, S), 0); sd = ImageDraw.Draw(sheen)
for k in range(S):
    sd.line([(k, 0), (0, k)], fill=int(max(0, 34 - k*34/(S*0.9))))
screen = Image.composite(Image.new("RGB", (S, S), "white"), screen, sheen)
mask = rounded_mask((S, S), int(S*0.075))
src_pts = [(0, 0), (S, 0), (S, S), (0, S)]
c = coeffs(quad, src_pts)
warped = screen.transform(hand.size, Image.PERSPECTIVE, c, Image.BICUBIC)
wmask = mask.transform(hand.size, Image.PERSPECTIVE, c, Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.6))
hero = Image.composite(warped, hand, wmask)
hero.save(os.path.join(OUT, "hero-hand.jpg"), quality=90, optimize=True, progressive=True)
hero.crop((1050, 60, 1950, 960)).resize((800, 800), Image.LANCZOS).save(os.path.join(OUT, "hero-hand-crop.jpg"), quality=88, optimize=True)

# ---------- 2. front view (BiCara-style render) ----------
front = Image.open(os.path.join(REF, "bicara-device-front-old.png")).convert("RGB")
box = (459, 242, 840, 632)                     # inner screen area
bw, bh = box[2]-box[0], box[3]-box[1]
g = girl.resize((max(bw, bh),)*2, Image.LANCZOS).crop((0, 0, bw, bh))
front.paste(g, box[:2], rounded_mask((bw, bh), 18))
front.save(os.path.join(OUT, "device-front.jpg"), quality=90, optimize=True)

# ---------- 3. team photos ----------
P = os.path.join(ROOT, "team", "photos")
for name in ["eya-hia.png", "nathan-hor.png", "thin-yati-oo.jpeg", "ho-xiang-ting.png", "elmutaz-hussain.png"]:
    im = Image.open(os.path.join(P, name)).convert("RGB")
    w = min(im.size); im = im.crop(((im.width-w)//2, (im.height-w)//2, (im.width+w)//2, (im.height+w)//2)).resize((480, 480), Image.LANCZOS)
    im.save(os.path.join(OUT, "team", os.path.splitext(name)[0] + ".jpg"), quality=86, optimize=True)
print("girl source:", girl_path, girl.size)

# ---------- 4. device cut-out (transparent PNG) for the video poster ----------
fr = Image.open(os.path.join(OUT, "device-front.jpg")).convert("RGB")
cut = Image.new("L", fr.size, 0); cd = ImageDraw.Draw(cut)
cd.rounded_rectangle((276, 216, 433, 658), 12, fill=255)   # camera module (incl. side clips)
cd.rounded_rectangle((433, 214, 866, 659), 16, fill=255)   # main body
dev = fr.copy(); dev.putalpha(cut.filter(ImageFilter.GaussianBlur(0.8)))
dev.crop((270, 208, 872, 666)).save(os.path.join(OUT, "device-cutout.png"), optimize=True)
