import math
import os
import shutil
import subprocess
import tempfile
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont

TARGET_URL = "https://hospitalityqr.github.io/Musk-Saffron/"
VIDEO_FILE = "video.mp4"


def extract_frames_from_video(video_path=VIDEO_FILE):
    """Extract opening poster frame and end-card brand emblem frame from video.mp4."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Missing {video_path} in {os.getcwd()}")

    first_frame = None
    end_frame = None

    try:
        import cv2

        cap = cv2.VideoCapture(video_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        ok, frame0 = cap.read()
        if ok and frame0 is not None:
            first_frame = Image.fromarray(cv2.cvtColor(frame0, cv2.COLOR_BGR2RGB))

        target_idx = max(0, int(total_frames * 0.94))
        cap.set(cv2.CAP_PROP_POS_FRAMES, target_idx)
        ok_end, frame_end = cap.read()
        if ok_end and frame_end is not None:
            end_frame = Image.fromarray(cv2.cvtColor(frame_end, cv2.COLOR_BGR2RGB))
        cap.release()
    except Exception:
        pass

    if end_frame is None and shutil.which("ffmpeg"):
        with tempfile.TemporaryDirectory() as tmpdir:
            p0 = os.path.join(tmpdir, "first.jpg")
            p1 = os.path.join(tmpdir, "end.jpg")
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "0.2", "-i", video_path, "-vframes", "1", p0],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-sseof", "-0.6", "-i", video_path, "-vframes", "1", p1],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if os.path.exists(p0):
                first_frame = Image.open(p0).convert("RGB")
            if os.path.exists(p1):
                end_frame = Image.open(p1).convert("RGB")

    if first_frame is None or end_frame is None:
        raise RuntimeError("Could not read frames from video.mp4. Install opencv-python or ffmpeg.")

    return first_frame, end_frame


def build_logo_medallion(end_frame, size=512):
    """
    Crop the Musk Saffron oval emblem from the end-card frame and place it inside
    a 24k Gold & Deep Maroon circular medallion matching Mudoven's QR center style.
    """
    w, h = end_frame.size
    # End-card oval emblem sits in upper-center region (y: 14%..42%, x: 10%..90%)
    y1, y2 = int(h * 0.14), int(h * 0.42)
    x1, x2 = int(w * 0.10), int(w * 0.90)
    roi = np.array(end_frame.crop((x1, y1, x2, y2)))

    # Detect bright gold rim & crimson oval pixels against dark maroon background
    r, g, b = roi[:, :, 0].astype(int), roi[:, :, 1].astype(int), roi[:, :, 2].astype(int)
    gold_or_red = ((r > 135) & (r - b > 45)) | ((r > 175) & (g > 135))
    ys, xs = np.where(gold_or_red)

    if len(xs) > 100 and len(ys) > 100:
        bx1, bx2 = max(0, xs.min() - 6), min(roi.shape[1], xs.max() + 6)
        by1, by2 = max(0, ys.min() - 6), min(roi.shape[0], ys.max() + 6)
        emblem = Image.fromarray(roi).crop((bx1, by1, bx2, by2)).convert("RGBA")
    else:
        emblem = end_frame.crop((int(w * 0.16), int(h * 0.18), int(w * 0.84), int(h * 0.36))).convert("RGBA")

    # Build circular deep-maroon & 24k-gold medallion
    medallion = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(medallion)

    # Outer 24k gold ring
    draw.ellipse([0, 0, size - 1, size - 1], fill=(212, 175, 55, 255))
    # Bright champagne gold inner rim
    pad1 = int(size * 0.025)
    draw.ellipse([pad1, pad1, size - 1 - pad1, size - 1 - pad1], fill=(247, 223, 148, 255))
    # Rich Musk Saffron deep maroon disc
    pad2 = int(size * 0.05)
    draw.ellipse([pad2, pad2, size - 1 - pad2, size - 1 - pad2], fill=(92, 12, 16, 255))

    # Fit the oval Musk Saffron emblem cleanly inside the circular disc
    inner_diam = size - 2 * int(size * 0.09)
    ew, eh = emblem.size
    scale = inner_diam / max(ew, eh)
    new_w = max(1, int(ew * scale))
    new_h = max(1, int(eh * scale))
    emblem_resized = emblem.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Softly mask emblem edges so it blends cleanly onto the maroon disc
    mask = Image.new("L", (new_w, new_h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([0, 0, new_w - 1, new_h - 1], radius=min(new_w, new_h) // 2, fill=255)

    px = (size - new_w) // 2
    py = (size - new_h) // 2
    medallion.paste(emblem_resized, (px, py), mask=mask)

    # Circular clip so outer corners stay 100% transparent
    circle_alpha = Image.new("L", (size, size), 0)
    ImageDraw.Draw(circle_alpha).ellipse([0, 0, size - 1, size - 1], fill=255)
    medallion.putalpha(circle_alpha)
    return medallion


def generate_styled_qr(url, logo_path="logo_with_gold_rim.png", box_size=16, border=2):
    """
    Generate Mudoven-style luxury QR code with Musk Saffron Crimson/Gold/Obsidian styling
    and the Musk Saffron logo medallion centered inside.
    """
    qr = qrcode.QRCode(
        version=4,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)

    matrix = qr.get_matrix()
    n = len(matrix)
    b = border
    active_n = n - 2 * b

    cell = 24
    img_size = n * cell
    img = Image.new("RGBA", (img_size, img_size), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    center_rc = (n - 1) / 2.0
    logo_clear_r_modules = active_n * 0.145

    def is_in_finder(r, c):
        ar, ac = r - b, c - b
        if 0 <= ar < 7 and 0 <= ac < 7:
            return True
        if 0 <= ar < 7 and (active_n - 7) <= ac < active_n:
            return True
        if (active_n - 7) <= ar < active_n and 0 <= ac < 7:
            return True
        return False

    pad = 2
    mod_radius = int(cell * 0.36)
    for r in range(n):
        for c in range(n):
            if not matrix[r][c] or is_in_finder(r, c):
                continue
            dist_center = math.hypot(r - center_rc, c - center_rc)
            if dist_center < logo_clear_r_modules:
                continue

            x1, y1 = c * cell + pad, r * cell + pad
            x2, y2 = (c + 1) * cell - pad, (r + 1) * cell - pad

            # High-contrast Musk Saffron palette (Crimson ring around logo + Deep Obsidian)
            if dist_center < logo_clear_r_modules + 3.2:
                mod_color = (158, 25, 30, 255)   # Musk Saffron Crimson
            elif (r + c) % 5 == 0:
                mod_color = (122, 22, 26, 255)   # Deep Maroon Accent
            else:
                mod_color = (14, 18, 30, 255)    # Deep Obsidian

            draw.rounded_rectangle([x1, y1, x2, y2], radius=mod_radius, fill=mod_color)

    finder_origins = [
        (b, b),
        (b, b + active_n - 7),
        (b + active_n - 7, b),
    ]
    for fr, fc in finder_origins:
        fx1, fy1 = fc * cell, fr * cell
        fx2, fy2 = (fc + 7) * cell, (fr + 7) * cell

        draw.rounded_rectangle(
            [fx1, fy1, fx2, fy2],
            radius=int(cell * 1.65),
            fill=(14, 18, 30, 255),
            outline=(180, 32, 36, 255),
            width=4,
        )
        draw.rounded_rectangle(
            [fx1 + cell, fy1 + cell, fx2 - cell, fy2 - cell],
            radius=int(cell * 1.15),
            fill=(255, 255, 255, 255),
            outline=(212, 175, 55, 210),
            width=2,
        )
        cx1, cy1 = fx1 + 2 * cell, fy1 + 2 * cell
        cx2, cy2 = fx2 - 2 * cell, fy2 - 2 * cell
        draw.rounded_rectangle(
            [cx1, cy1, cx2, cy2],
            radius=int(cell * 0.8),
            fill=(165, 26, 30, 255),
            outline=(14, 18, 30, 255),
            width=3,
        )

    if os.path.exists(logo_path):
        center_px = img_size // 2
        logo_diam = int(img_size * 0.235)
        halo_diam = logo_diam + 24
        accent_ring_diam = logo_diam + 12

        draw.ellipse(
            [
                center_px - halo_diam // 2,
                center_px - halo_diam // 2,
                center_px + halo_diam // 2,
                center_px + halo_diam // 2,
            ],
            fill=(255, 255, 255, 255),
            outline=(212, 175, 55, 255),
            width=3,
        )
        draw.ellipse(
            [
                center_px - accent_ring_diam // 2,
                center_px - accent_ring_diam // 2,
                center_px + accent_ring_diam // 2,
                center_px + accent_ring_diam // 2,
            ],
            fill=(165, 26, 30, 255),
        )

        logo_img = Image.open(logo_path).convert("RGBA").resize((logo_diam, logo_diam), Image.Resampling.LANCZOS)
        img.paste(logo_img, (center_px - logo_diam // 2, center_px - logo_diam // 2), mask=logo_img)

    return img


def get_font(size, bold=False):
    candidates = ["georgiab.ttf", "arialbd.ttf"] if bold else ["georgia.ttf", "arial.ttf"]
    for name in candidates:
        fp = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_printable_card(qr_img, logo_path="logo_with_gold_rim.png", out_path="qr_card_printable.png"):
    w, h = 1200, 1600
    card = Image.new("RGB", (w, h), (30, 6, 8))
    draw = ImageDraw.Draw(card)

    # Gold double border
    draw.rectangle([34, 34, w - 34, h - 34], outline=(212, 175, 55), width=4)
    draw.rectangle([50, 50, w - 50, h - 50], outline=(165, 132, 42), width=1)

    if os.path.exists(logo_path):
        logo = Image.open(logo_path).convert("RGBA").resize((190, 190), Image.Resampling.LANCZOS)
        card.paste(logo, ((w - 190) // 2, 86), mask=logo)

    f_title = get_font(58, bold=True)
    f_sub = get_font(26, bold=False)
    f_cta = get_font(34, bold=True)

    draw.text((w // 2, 320), "MUSK SAFFRON", fill=(247, 223, 148), font=f_title, anchor="mm")
    draw.text((w // 2, 376), "CAFE  •  RESTAURANT  •  INDORE", fill=(232, 212, 185), font=f_sub, anchor="mm")

    # White QR container
    qr_box_size = 760
    qx1, qy1 = (w - qr_box_size) // 2, 445
    draw.rounded_rectangle(
        [qx1 - 24, qy1 - 24, qx1 + qr_box_size + 24, qy1 + qr_box_size + 24],
        radius=32,
        fill=(255, 255, 255),
        outline=(212, 175, 55),
        width=5,
    )
    qr_resized = qr_img.convert("RGB").resize((qr_box_size, qr_box_size), Image.Resampling.LANCZOS)
    card.paste(qr_resized, (qx1, qy1))

    draw.text((w // 2, 1295), "SCAN TO WATCH OUR WELCOME MESSAGE", fill=(247, 223, 148), font=f_cta, anchor="mm")
    draw.text((w // 2, 1365), "100% PURE VEGETARIAN  •  EVERY VISIT, A SPECIAL MEMORY", fill=(220, 200, 175), font=f_sub, anchor="mm")
    draw.text((w // 2, 1495), TARGET_URL, fill=(180, 155, 110), font=get_font(22), anchor="mm")

    card.save(out_path, dpi=(300, 300))


def main():
    first_frame, end_frame = extract_frames_from_video(VIDEO_FILE)
    first_frame.save("poster.jpg", quality=92)
    print("[OK] Saved poster.jpg")

    medallion = build_logo_medallion(end_frame, size=512)
    medallion.save("logo_with_gold_rim.png")
    print("[OK] Saved logo_with_gold_rim.png")

    qr_img = generate_styled_qr(TARGET_URL, logo_path="logo_with_gold_rim.png")
    qr_img.save("qr_code.png", dpi=(300, 300))
    print("[OK] Saved qr_code.png (center-logo styled QR)")

    build_printable_card(qr_img)
    print("[OK] Saved qr_card_printable.png")


if __name__ == "__main__":
    main()
