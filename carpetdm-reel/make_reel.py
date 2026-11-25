#!/usr/bin/env python3
"""Render the CarpetDM "voice-message" Reel (1080x1920, 30 fps).

    python3 make_reel.py --audio Carpet_DM.m4a --image workshop.jpg --out reel.mp4

Layout follows the reference reel: hanging white bars at the top edge, a dark
rounded "voice message" card with a live waveform, and a bold outlined caption
under it, all over the workshop photo. Every visual reacts to the real
loudness / spectrum of the recording. Audio is copied through untouched
(re-encoded to AAC only, same length, same speed). Needs: ffmpeg, numpy, Pillow (with raqm).
"""
import argparse, json, math, pathlib, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

HERE = pathlib.Path(__file__).parent
W, H, FPS, SR = 1080, 1920, 30, 48000

# palette: CarpetDM turquoise in place of the reference's bakery brown
SKY = (158, 228, 232)       # light turquoise top wash (reference: light blue)
CARD = (13, 86, 92)         # deep studio-wall turquoise (reference: brown card)
CIRCLE = (158, 228, 232)
WHITE = (255, 255, 255)
BLACK = (12, 12, 12)

# caption styles per speaker
STYLE = {
    "C": dict(fill=BLACK, stroke=WHITE),   # customer: black, white outline (reference look)
    "O": dict(fill=WHITE, stroke=CARD),    # owner: white, turquoise outline
}

CARD_BOX = (70, 230, 1010, 395)
CAPTION_Y = 500          # caption block centre
BANNER_BOX = (50, 615, 1030, 865)
BANNER = ["הלם!!", "האזינו לשיחה שיצאה משליטה", "עם הסדנה הכי שווה בתל אביב"]
CAPTION_MAXW = 960


def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def analyse(a, nframes):
    """Per-video-frame loudness (0..1) and 32-band spectrum (0..1)."""
    hop = SR // FPS
    win = hop * 2
    pad = np.pad(a, (win, win))
    loud = np.zeros(nframes)
    bands = np.zeros((nframes, 32))
    edges = np.geomspace(90, 6000, 33)
    freqs = np.fft.rfftfreq(win, 1 / SR)
    idx = [np.where((freqs >= edges[k]) & (freqs < edges[k + 1]))[0] for k in range(32)]
    hann = np.hanning(win)
    for f in range(nframes):
        c = f * hop + win
        seg = pad[c - win // 2:c + win // 2]
        rms = np.sqrt(np.mean(seg ** 2) + 1e-12)
        loud[f] = 20 * np.log10(rms)
        spec = np.abs(np.fft.rfft(seg * hann))
        bands[f] = [spec[i].mean() if len(i) else 0 for i in idx]
    # dB -> 0..1 relative to the recording's own peak level
    top = np.percentile(loud, 99.5)
    loud = np.clip((loud - (top - 42)) / 42, 0, 1) ** 1.6
    bands = 20 * np.log10(bands + 1e-9)
    btop = np.percentile(bands, 99.5)
    bands = np.clip((bands - (btop - 45)) / 45, 0, 1)
    # fast attack, slower release
    sm = np.zeros_like(loud)
    for f in range(nframes):
        p = sm[f - 1] if f else 0
        sm[f] = p + (loud[f] - p) * (0.75 if loud[f] > p else 0.25)
    bs = np.zeros_like(bands)
    for f in range(nframes):
        p = bs[f - 1] if f else np.zeros(32)
        bs[f] = np.where(bands[f] > p, p + (bands[f] - p) * 0.7, p + (bands[f] - p) * 0.22)
    return sm, bs * sm[:, None] ** 0.5


def cover(img, w, h, focus_y=0.5):
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x = (img.width - w) // 2
    y = int((img.height - h) * focus_y)
    return img.crop((x, y, x + w, y + h))


def make_background(image_path, font_path):
    bg = cover(Image.open(image_path).convert("RGB"), W, H, 0.5)
    # light turquoise wash over the top (like the reference's sky-blue top half),
    # fading out before the rug so the photo stays the hero
    wash = Image.new("RGB", (W, H), SKY)
    m = np.zeros((H, 1), np.float32)
    y = np.arange(H)[:, None]
    m = np.clip(1 - (y - 380) / 420, 0, 1) ** 1.2 * 0.80
    mask = Image.fromarray((np.repeat(m, W, 1) * 255).astype(np.uint8))
    bg = Image.composite(wash, bg, mask)
    # card with soft shadow
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle([CARD_BOX[0], CARD_BOX[1] + 10, CARD_BOX[2], CARD_BOX[3] + 10], 60, fill=110)
    ImageDraw.Draw(sh).rounded_rectangle([BANNER_BOX[0], BANNER_BOX[1] + 10, BANNER_BOX[2], BANNER_BOX[3] + 10], 40, fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    bg = Image.composite(Image.new("RGB", (W, H), (0, 40, 45)), bg, sh)
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle(CARD_BOX, 60, fill=CARD)
    # pause icon (left)
    cy = (CARD_BOX[1] + CARD_BOX[3]) // 2
    for x in (128, 160):
        d.rounded_rectangle([x, cy - 24, x + 18, cy + 24], 5, fill=WHITE)
    # circle (right) with a microphone glyph - no logo is invented
    cx, r = 918, 66
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CIRCLE)
    d.rounded_rectangle([cx - 17, cy - 40, cx + 17, cy + 12], 17, fill=CARD)
    d.arc([cx - 30, cy - 22, cx + 30, cy + 26], 0, 180, fill=CARD, width=7)
    d.line([cx, cy + 26, cx, cy + 40], fill=CARD, width=7)
    d.rounded_rectangle([cx - 20, cy + 37, cx + 20, cy + 44], 3, fill=CARD)
    # hook banner (reference: title bar above the clip)
    d.rounded_rectangle(BANNER_BOX, 40, fill=CARD)
    big, small = ImageFont.truetype(font_path, 92), ImageFont.truetype(font_path, 50)
    x = (BANNER_BOX[0] + BANNER_BOX[2]) / 2
    d.text((x, BANNER_BOX[1] + 70), BANNER[0], font=big, anchor="mm", direction="rtl", fill=WHITE)
    d.text((x, BANNER_BOX[1] + 150), BANNER[1], font=small, anchor="mm", direction="rtl", fill=WHITE)
    d.text((x, BANNER_BOX[1] + 210), BANNER[2], font=small, anchor="mm", direction="rtl", fill=SKY)
    return bg


def wrap(text, font, maxw, draw):
    """One line if it fits, else the most balanced two-line split."""
    L = lambda t: draw.textlength(t, font=font, direction="rtl")
    if L(text) <= maxw:
        return [text]
    w = text.split()
    best = min(range(1, len(w)), key=lambda i: max(L(" ".join(w[:i])), L(" ".join(w[i:]))))
    return [" ".join(w[:best]), " ".join(w[best:])]


def caption_sprite(text, spk, font):
    st = STYLE[spk]
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = wrap(text, font, CAPTION_MAXW, tmp)
    lh = font.size * 1.22
    img = Image.new("RGBA", (W, int(lh * len(lines) + 60)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        d.text((W / 2, 30 + lh * (i + 0.5)), ln, font=font, anchor="mm", direction="rtl",
               fill=st["fill"], stroke_width=9, stroke_fill=st["stroke"])
    return img


def caption_schedule(caps, total):
    out = []
    for i, c in enumerate(caps):
        nxt = caps[i + 1]["start"] if i + 1 < len(caps) else total
        on = c["start"] - 0.06
        off = min(nxt - 0.02, c["end"] + 0.7)
        out.append((on, off, c))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--image", required=True)
    ap.add_argument("--captions", default=str(HERE / "data" / "captions.json"))
    ap.add_argument("--font", default=str(HERE / "fonts" / "Rubik.ttf"))
    ap.add_argument("--out", default="reel.mp4")
    ap.add_argument("--seconds", type=float, help="render only the first N seconds (preview)")
    args = ap.parse_args()
    if not features.check("raqm"):
        sys.exit("Pillow needs libraqm for correct Hebrew (RTL) shaping")

    audio = load_audio(args.audio)
    dur = len(audio) / SR
    if args.seconds:
        dur = min(dur, args.seconds)
    nframes = int(math.ceil(dur * FPS))
    loud, bands = analyse(audio, nframes)

    bg = make_background(args.image, args.font)
    font = ImageFont.truetype(args.font, 66)
    caps = json.load(open(args.captions, encoding="utf-8"))
    sched = caption_schedule(caps, dur)
    sprites = [caption_sprite(c["text"], c["speaker"], font) for _, _, c in sched]

    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", args.audio, "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{nframes / FPS:.3f}", "-movflags", "+faststart", args.out], stdin=subprocess.PIPE)

    NB = 37                                   # card waveform bars
    wx0, wx1 = 210, 830
    cy = (CARD_BOX[1] + CARD_BOX[3]) // 2
    hist = np.concatenate([np.zeros(NB), loud])
    rng = np.random.default_rng(7)
    jitter = rng.uniform(0.55, 1.0, (nframes, 64))
    for f in range(nframes):
        t = f / FPS
        fr = bg.copy()
        d = ImageDraw.Draw(fr)

        # --- hanging bars at the top edge (spectrum, mirrored around centre) ---
        nb = 30
        layer = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
        top = ImageDraw.Draw(layer)
        spec = np.concatenate([bands[f][:nb // 2][::-1], bands[f][:nb // 2]])
        for k in range(nb):
            x = 70 + k * (W - 140) / (nb - 1)
            h = 12 + spec[k] * 175 * jitter[f, k]
            top.rounded_rectangle([x - 7, -20, x + 7, h], 7, fill=(255, 255, 255, 215))

        fr.paste(layer, (0, 0), layer)

        # --- card waveform: centre = now, older loudness ripples outwards ---
        half = NB // 2
        for k in range(NB):
            age = abs(k - half)
            v = hist[NB + f - age * 2] if NB + f - age * 2 >= 0 else 0
            band = bands[f][(k * 7) % 24]
            v = v * (1 - age / (half + 3) * 0.4) * (0.35 + 0.65 * band) * (0.6 + 0.4 * jitter[f, 32 + (k % 32)])
            v = min(1, v * 1.5)
            h = 5 + v * 66
            x = wx0 + k * (wx1 - wx0) / (NB - 1)
            d.rounded_rectangle([x - 4.5, cy - h, x + 4.5, cy + h], 4.5, fill=WHITE)

        # --- caption ---
        for i, (on, off, c) in enumerate(sched):
            if on <= t < off:
                sp = sprites[i]
                p = min(1, (t - on) / 0.12)   # quick pop-in
                s = 0.9 + 0.1 * (1 - (1 - p) ** 3)
                if s < 0.999:
                    sp = sp.resize((int(sp.width * s), int(sp.height * s)), Image.BILINEAR)
                if p < 1:
                    a = sp.getchannel("A").point(lambda v: int(v * p))
                    sp = sp.copy(); sp.putalpha(a)
                fr.paste(sp, ((W - sp.width) // 2, CAPTION_Y - sp.height // 2), sp)
                break
        enc.stdin.write(fr.tobytes())
        if f % 300 == 0:
            print(f"frame {f}/{nframes}", flush=True)
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg failed")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
