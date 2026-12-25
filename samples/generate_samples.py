"""Generate 4 deterministic, 100% synthetic visual-stress PDFs for quality benchmarking.

Zero real user data, zero copyright issues. Every PDF targets failure modes that
global average metrics often hide:
  01_passport_mrz.pdf        - Fine MRZ glyphs, tiny serial numbers, red circular seal
  02_mixed_academic.pdf      - Selectable native text, thin table rules, detailed photo figure
  03_flat_ui_scan.pdf        - Crisp dark text on tinted panels (halo test) + red status badge
  04_portfolio_gradients.pdf - Smooth gradients (banding test) + fine architectural linework
"""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont

SEED = 20261225
A4_W, A4_H = 595, 842
LAND_W, LAND_H = 842, 595


def _load_font(size: int, *, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates: list[str]
    if mono:
        candidates = [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Courier.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        ]
    elif bold:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _png_bytes(img: Image.Image) -> bytes:
    buf = BytesIO()
    img.save(buf, format="PNG", compress_level=6)
    return buf.getvalue()


def _build_passport_mrz(out_path: Path, rng: np.random.Generator) -> None:
    """1-page high-resolution simulated passport/ID scan (~2400 x 3396 px @ ~290 DPI)."""
    w, h = 2400, 3396
    # Subtle warm paper texture so compressors cannot cheat with flat solid fills.
    yy = np.linspace(0, 1, h)[:, None]
    xx = np.linspace(0, 1, w)[None, :]
    base = np.empty((h, w, 3), dtype=np.float32)
    base[:, :, 0] = 244 - 8 * yy + 3 * xx
    base[:, :, 1] = 242 - 7 * yy
    base[:, :, 2] = 236 - 10 * xx
    noise = rng.normal(0, 2.2, (h, w, 3)).astype(np.float32)
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Outer card & subtle guilloche wave lines
    card = (110, 180, 2290, 3210)
    draw.rounded_rectangle(card, radius=36, outline=(52, 72, 108), width=6)
    for k in range(26):
        y_off = 250 + k * 90
        pts = [
            (x, y_off + int(18 * np.sin(x / 110.0 + k * 0.45)))
            for x in range(130, 2270, 20)
        ]
        draw.line(pts, fill=(214, 222, 232), width=2)

    f_title = _load_font(62, bold=True)
    f_head = _load_font(38, bold=True)
    f_body = _load_font(34)
    f_small = _load_font(25)
    f_micro = _load_font(20)
    f_mrz = _load_font(56, mono=True, bold=True)

    # Header bar
    draw.rectangle((140, 220, 2260, 370), fill=(26, 52, 92))
    draw.text((190, 260), "REPUBLIC OF UTOPIA  /  SYNTHETIC SPECIMEN", font=f_title, fill=(246, 248, 252))

    # Portrait box with smooth gradient + geometric silhouette (no real face)
    px0, py0, px1, py1 = 190, 470, 820, 1290
    pw, ph = px1 - px0, py1 - py0
    gx = np.linspace(0, 1, pw)[None, :]
    gy = np.linspace(0, 1, ph)[:, None]
    p_bg = np.stack(
        [
            np.broadcast_to(188 + 45 * (1 - gy), (ph, pw)),
            np.broadcast_to(204 + 35 * (1 - gx), (ph, pw)),
            np.broadcast_to(224 + 20 * (1 - gy), (ph, pw)),
        ],
        axis=2,
    )
    p_bg = np.clip(p_bg + rng.normal(0, 2.5, (ph, pw, 3)), 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(p_bg, "RGB"), (px0, py0))
    draw.ellipse((px0 + 185, py0 + 150, px0 + 445, py0 + 470), fill=(68, 86, 114))
    draw.rounded_rectangle((px0 + 95, py0 + 510, px0 + 535, py0 + 820), radius=140, fill=(44, 62, 90))
    draw.rectangle((px0, py0, px1, py1), outline=(42, 62, 92), width=4)

    # Specimen fields
    fields = [
        ("SURNAME / NOM", "SPECIMEN"),
        ("GIVEN NAMES / PRENOMS", "OLIVER SAMPLE"),
        ("NATIONALITY", "UTOPIAN  (UTO)"),
        ("DATE OF BIRTH", "14 MAY 1998"),
        ("DOCUMENT NO.", "P98427105-A"),
        ("DATE OF EXPIRY", "14 MAY 2036"),
    ]
    fy = 490
    for label, value in fields:
        draw.text((900, fy), label, font=f_small, fill=(92, 102, 118))
        draw.text((900, fy + 34), value, font=f_head, fill=(22, 28, 38))
        draw.line((900, fy + 92, 2190, fy + 92), fill=(190, 198, 210), width=2)
        fy += 130

    # Fine serial numbers + official red stamp inside ROI seal_and_serial ([0.54, 0.36, 0.92, 0.59])
    sy = 1280
    draw.text((1330, sy), "VERIFICATION LOG (DO NOT SCALE)", font=f_small, fill=(40, 48, 62))
    serials = [
        "REF: UTO-2026-009481-X7   CHK: 8831-0294-7715",
        "ISSUER: CENTRAL REGISTRY   REV: 4.12.08-B",
        "MICRO: 0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "STATUS: VALID FOR BENCHMARK ONLY — SYNTHETIC",
    ]
    for idx, line in enumerate(serials):
        draw.text((1330, sy + 44 + idx * 34), line, font=f_micro, fill=(32, 36, 44))

    # Crisp red circular seal overlapping fine text
    cx, cy = 1860, 1620
    for rad, width in ((210, 8), (192, 3), (125, 3)):
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(198, 34, 38), width=width)
    draw.text((cx - 122, cy - 58), "OFFICIAL VERIFIED", font=f_small, fill=(198, 34, 38))
    draw.text((cx - 102, cy - 16), "2026-12-25", font=f_head, fill=(198, 34, 38))
    draw.text((cx - 88, cy + 40), "UTOPIA NO. 042", font=f_small, fill=(198, 34, 38))

    # Blue handwritten-like signature curve
    sig_pts = [
        (1340 + i * 24, 1790 + int(36 * np.sin(i * 0.85) * np.exp(-i * 0.04)) - (i % 3) * 6)
        for i in range(28)
    ]
    draw.line(sig_pts, fill=(24, 72, 168), width=6)
    draw.line((1330, 1848, 2110, 1848), fill=(95, 102, 114), width=2)
    draw.text((1330, 1860), "HOLDER SIGNATURE / SYNTHETIC BENCHMARK SAMPLE", font=f_micro, fill=(85, 92, 104))

    # Lower body notes
    draw.line((190, 2060, 2210, 2060), fill=(175, 185, 198), width=3)
    notes = [
        "1. This document is a fully synthetic benchmark fixture containing zero real personal data.",
        "2. Inspect the fine serial numbers, red circular seal edges, and bottom MRZ glyphs at 200%.",
        "3. Over-aggressive JPEG or careless binarization smears red ink and merges MRZ characters.",
        "4. Recommended portal upload test: compare compressors near the same output byte size.",
    ]
    for i, note in enumerate(notes):
        draw.text((190, 2120 + i * 64), note, font=f_body, fill=(38, 44, 54))

    # MRZ zone strictly inside ROI mrz_code ([0.06, 0.78, 0.94, 0.90])
    draw.rectangle((140, 2610, 2260, 3090), fill=(249, 249, 246), outline=(140, 150, 164), width=3)
    draw.text((190, 2650), "MACHINE READABLE ZONE (OCR / CHECKSUM TEST)", font=f_micro, fill=(100, 110, 125))
    draw.text((185, 2740), "P<UTOSPECIMEN<<OLIVER<SAMPLE<<<<<<<<<<<<<<<<", font=f_mrz, fill=(16, 18, 22))
    draw.text((185, 2860), "P984271057UTO9805142M3605149<<<<<<<<<<<<<<06", font=f_mrz, fill=(16, 18, 22))
    draw.text((185, 2990), "TINY-CHECK: 8B3D-90Q2-1L7I-O0S5-Z2X7  (confusable glyphs)", font=f_small, fill=(42, 46, 54))

    doc = pymupdf.open()
    page = doc.new_page(width=A4_W, height=A4_H)
    page.insert_image(pymupdf.Rect(0, 0, A4_W, A4_H), stream=_png_bytes(img))
    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def _make_academic_figure(w: int, h: int, rng: np.random.Generator, variant: int = 0) -> bytes:
    xx = np.linspace(0, 1, w)[None, :]
    yy = np.linspace(0, 1, h)[:, None]
    r = 120 + 110 * np.sin(xx * (3.8 + variant) + yy * 2.2)
    g = 130 + 95 * np.cos(yy * 4.1 - xx * 1.9 + variant)
    b = 165 + 75 * np.sin((xx + yy) * 5.0)
    fine = rng.normal(0, 5.5, (h, w, 3))
    arr = np.clip(np.stack([r, g, b], axis=2) + fine, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    draw = ImageDraw.Draw(img)
    # Crisp plotted curves & grid lines over rich colorful background
    for gx in range(80, w - 40, 160):
        draw.line((gx, 40, gx, h - 60), fill=(240, 244, 248), width=2)
    for gy in range(40, h - 40, 120):
        draw.line((80, gy, w - 40, gy), fill=(240, 244, 248), width=2)
    for curve_i, color in enumerate(((212, 42, 42), (24, 128, 72), (28, 66, 178))):
        pts = [
            (
                x,
                int(h * 0.52 + h * 0.24 * np.sin((x / w) * (5 + curve_i * 1.4) + variant)),
            )
            for x in range(80, w - 40, 8)
        ]
        draw.line(pts, fill=color, width=5)
    f_lbl = _load_font(28, bold=True)
    draw.rectangle((80, h - 58, w - 40, h - 10), fill=(22, 28, 38))
    draw.text((100, h - 50), f"Figure {variant + 1}: Synthetic Multi-Channel Sensor Profile (DPI Retention Test)", font=f_lbl, fill=(245, 247, 250))
    return _png_bytes(img)


def _build_mixed_academic(out_path: Path, rng: np.random.Generator) -> None:
    """3-page mixed native-text + thin-line table + high-res embedded figures."""
    doc = pymupdf.open()

    # Page 1: title, selectable prose, dense thin-line table (ROI table_lines [0.08, 0.39, 0.92, 0.62])
    p1 = doc.new_page(width=A4_W, height=A4_H)
    p1.insert_text((48, 64), "Rate-Distortion Evaluation of Document PDF Compression", fontsize=17, fontname="helv")
    p1.insert_text((48, 86), "Synthetic Benchmark Fixture  |  Version 1.0  |  Public Domain Test Corpus", fontsize=9.5, fontname="helv", color=(0.35, 0.38, 0.44))
    p1.draw_line((48, 96), (547, 96), color=(0.2, 0.25, 0.35), width=1.0)

    prose = (
        "Abstract. Online submission systems frequently enforce strict file-size caps on uploaded PDFs. "
        "While fixed preset compressors can shrink many files substantially, global average quality metrics "
        "often mask severe degradation in small table numerals, thin horizontal rules, red official stamps, "
        "and high-frequency machine-readable zones. This synthetic fixture combines native selectable vector "
        "typography with high-resolution embedded figures so visual fidelity and text-layer preservation can "
        "be inspected jointly across multiple compression engines."
    )
    p1.insert_textbox(pymupdf.Rect(48, 114, 547, 224), prose, fontsize=10, fontname="helv", lineheight=1.42)

    p1.insert_text((48, 252), "1. Experimental Notes & Searchability Check", fontsize=12.5, fontname="helv")
    body2 = (
        "Every character in this paragraph must remain selectable and searchable after compression. "
        "If an engine flattens pages to raster images to hit a smaller file size, automated plagiarism "
        "checkers (such as Turnitin) and applicant tracking parsers (ATS) will fail to read the text. "
        "Check keyword anchors: ANCHOR-ALPHA-9042, ANCHOR-SIGMA-3187, ANCHOR-OMEGA-5521."
    )
    p1.insert_textbox(pymupdf.Rect(48, 266, 547, 326), body2, fontsize=9.5, fontname="helv", lineheight=1.38)

    # Dense table cleanly inside ROI [0.08, 0.39, 0.92, 0.62] -> x:48..547, y:328..522
    p1.insert_text((48, 344), "Table 1. Synthetic Telemetry Summary (Thin-Line & Micro-Numeral Test)", fontsize=9.5, fontname="helv")
    tx0, ty0, tw = 48, 354, 499
    cols = [0, 128, 210, 290, 368, 434, 499]
    row_h = 20
    headers = ["Region / Run", "Mean (dB)", "Worst-P", "SSIM", "Edge %", "Size KB", "Text OK"]
    rows = [
        ["Run-01 MRZ", "38.42", "34.18", "0.971", "91.4%", "54.8", "YES"],
        ["Run-02 Seal", "36.10", "32.04", "0.958", "88.2%", "61.2", "YES"],
        ["Run-03 Table", "41.88", "39.11", "0.986", "96.5%", "412.0", "YES"],
        ["Run-04 Photo", "33.75", "30.92", "0.924", "79.3%", "317.4", "YES"],
        ["Run-05 Tint", "39.02", "35.67", "0.969", "93.1%", "128.6", "YES"],
        ["Run-06 Grad", "35.44", "31.88", "0.942", "84.7%", "890.5", "YES"],
        ["Run-07 Ref", "44.19", "42.05", "0.993", "98.9%", "1240.0", "YES"],
    ]
    p1.draw_rect(pymupdf.Rect(tx0, ty0, tx0 + tw, ty0 + row_h), fill=(0.90, 0.93, 0.97), color=(0.22, 0.28, 0.38), width=0.6)
    for c_i, head in enumerate(headers):
        p1.insert_text((tx0 + cols[c_i] + 5, ty0 + 14), head, fontsize=7.6, fontname="helv", color=(0.1, 0.14, 0.2))
    for r_i, row in enumerate(rows):
        ry = ty0 + row_h * (r_i + 1)
        if r_i % 2 == 1:
            p1.draw_rect(pymupdf.Rect(tx0, ry, tx0 + tw, ry + row_h), fill=(0.97, 0.98, 0.99), color=None)
        p1.draw_line((tx0, ry + row_h), (tx0 + tw, ry + row_h), color=(0.68, 0.72, 0.78), width=0.35)
        for c_i, val in enumerate(row):
            p1.insert_text((tx0 + cols[c_i] + 5, ry + 13.5), val, fontsize=7.3, fontname="helv", color=(0.15, 0.18, 0.24))
    for c_x in cols:
        p1.draw_line((tx0 + c_x, ty0), (tx0 + c_x, ty0 + row_h * (len(rows) + 1)), color=(0.68, 0.72, 0.78), width=0.35)

    p1.insert_text((48, 565), "2. Embedded Imagery & Visual Inspection", fontsize=12.5, fontname="helv")
    p1.insert_textbox(
        pymupdf.Rect(48, 580, 547, 730),
        "Pages 2 and 3 embed uncompressed high-detail synthetic figures (1800x1100 px) to stress image downsampling "
        "and JPEG chroma subsampling. Compare both overall page fidelity and zoomed ROI crops rather than trusting "
        "aggregate file-size savings alone.",
        fontsize=9.5,
        fontname="helv",
        lineheight=1.45,
    )

    # Pages 2 & 3: large high-detail embedded figures + caption text
    for idx in range(2):
        page = doc.new_page(width=A4_W, height=A4_H)
        page.insert_text((48, 60), f"Section {idx + 2}: High-Frequency Figure Analysis", fontsize=13.5, fontname="helv")
        fig_bytes = _make_academic_figure(1800, 1100, rng, variant=idx)
        page.insert_image(pymupdf.Rect(52, 92, 543, 404), stream=fig_bytes)
        page.insert_text((52, 424), f"Figure {idx + 1}. High-detail synthetic plot with fine white gridlines and primary-color curves.", fontsize=8.5, fontname="helv", color=(0.3, 0.34, 0.4))
        fig_bytes2 = _make_academic_figure(1800, 1100, rng, variant=idx + 3)
        page.insert_image(pymupdf.Rect(52, 464, 543, 776), stream=fig_bytes2)
        page.insert_text((52, 796), f"Figure {idx + 3}. Secondary figure to expose worst-page degradation on later pages.", fontsize=8.5, fontname="helv", color=(0.3, 0.34, 0.4))

    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def _build_flat_ui_scan(out_path: Path, rng: np.random.Generator) -> None:
    """2-page rasterized invoice/UI sheet (classic JPEG halo & chroma-smear test)."""
    doc = pymupdf.open()
    for p_idx in range(2):
        w, h = 2100, 2970
        img = Image.new("RGB", (w, h), (250, 251, 253))
        draw = ImageDraw.Draw(img)

        f_h1 = _load_font(62, bold=True)
        f_h2 = _load_font(40, bold=True)
        f_body = _load_font(31)
        f_small = _load_font(25)
        f_mono = _load_font(28, mono=True, bold=True)

        # Header + sharp red status badge (ROI red_badge [0.58, 0.10, 0.93, 0.25])
        draw.rectangle((100, 100, 2000, 240), fill=(24, 34, 54))
        draw.text((150, 138), f"PORTAL RECEIPT & UI SNAPSHOT  #{p_idx + 1}", font=f_h1, fill=(255, 255, 255))

        draw.rounded_rectangle((1290, 340, 1890, 495), radius=18, fill=(214, 36, 42))
        draw.text((1350, 366), "ACTION REQUIRED", font=f_h2, fill=(255, 255, 255))
        draw.text((1350, 426), "MAX: 500 KB  |  NO LOCK", font=f_small, fill=(255, 232, 232))
        draw.text((1290, 540), "CODE: ERR-413-SIZE  REV: 2026.12", font=f_mono, fill=(180, 28, 32))
        draw.text((1290, 594), "STAMP ID: #9821-7740-0032-B", font=f_small, fill=(30, 36, 46))

        # Crisp dark text on soft blue-tinted panel (ROI text_on_tint [0.07, 0.25, 0.68, 0.45])
        draw.rounded_rectangle((150, 740, 1410, 1310), radius=20, fill=(232, 240, 252), outline=(146, 174, 214), width=3)
        draw.text((200, 785), "Submission Checklist (Halo & Ringing Test)", font=f_h2, fill=(20, 32, 54))
        lines = [
            "1. Keep every dark glyph crisp against tinted backgrounds.",
            "2. Naive JPEG creates bright/dark halos around thin strokes.",
            "3. Verify decimal MB (1,000 KB) vs binary MiB (1,024 KB).",
            "4. Tiny numerals: 0O1lI  8B3D  6G9Q  $14,820.55  99.48%",
            "5. Red badges smear badly under aggressive 4:2:0 subsampling.",
            "6. Inspect letter spacing in zoomed 200% side-by-side crops.",
        ]
        for i, txt in enumerate(lines):
            draw.text((200, 868 + i * 68), txt, font=f_body, fill=(18, 22, 28))

        # Soft gray summary cards & dense horizontal rules
        for card_i in range(4):
            y0 = 1420 + card_i * 310
            tint = (242, 245, 248) if card_i % 2 == 0 else (252, 244, 240)
            draw.rounded_rectangle((150, y0, 1950, y0 + 250), radius=14, fill=tint, outline=(202, 208, 218), width=2)
            draw.text((200, y0 + 36), f"Line Item 0{card_i + 1} — Attachment Verification Record", font=f_h2, fill=(26, 32, 44))
            draw.text((200, y0 + 106), f"Reference: DOC-2026-{p_idx + 1}0{card_i + 4}  |  Original: {(card_i + 2) * 3.4:.1f} MB  |  Target: 500 KB", font=f_mono, fill=(44, 52, 66))
            draw.text((200, y0 + 168), "Status text remains crisp only when sharp edges avoid ringing artifacts.", font=f_body, fill=(68, 76, 88))

        # Micro-scale noise only inside small footer band so PNG stays crisp and small
        page = doc.new_page(width=A4_W, height=A4_H)
        page.insert_image(pymupdf.Rect(0, 0, A4_W, A4_H), stream=_png_bytes(img))
    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def _build_portfolio_gradients(out_path: Path, rng: np.random.Generator) -> None:
    """2-page landscape architectural portfolio (gradient banding + fine linework)."""
    doc = pymupdf.open()

    # Page 1: smooth multi-stop gradients + photographic texture (banding test)
    p1 = doc.new_page(width=LAND_W, height=LAND_H)
    w, h = 2400, 1696
    xx = np.linspace(0, 1, w)[None, :]
    yy = np.linspace(0, 1, h)[:, None]
    # Smooth twilight sky gradient
    r = 28 + 205 * np.power(yy, 1.35) + 18 * np.sin(xx * np.pi)
    g = 46 + 132 * np.power(yy, 1.7) + 22 * (1 - xx) * yy
    b = 98 + 110 * (1 - yy * 0.55) + 16 * np.sin(xx * 2.2)
    arr = np.clip(np.stack([r, g, b], axis=2) + rng.normal(0, 0.8, (h, w, 3)), 0, 255).astype(np.uint8)
    sky = Image.fromarray(arr, "RGB")
    draw = ImageDraw.Draw(sky)
    # Subtle architectural horizon silhouettes + warm interior window dots
    draw.polygon([(0, 1320), (360, 1020), (740, 1020), (960, 1210), (1450, 940), (1920, 940), (2400, 1180), (2400, 1696), (0, 1696)], fill=(20, 26, 36))
    for wx in range(1480, 1890, 48):
        for wy in range(980, 1280, 56):
            draw.rectangle((wx, wy, wx + 28, wy + 34), fill=(252, 214, 132))
    p1.insert_image(pymupdf.Rect(0, 0, LAND_W, LAND_H), stream=_png_bytes(sky))
    p1.insert_text((44, 526), "PORTFOLIO SPREAD 01 — GRADIENT & ATMOSPHERE STUDY", fontsize=16, fontname="helv", color=(0.95, 0.96, 0.98))
    p1.insert_text((44, 548), "Smooth low-contrast twilight gradients expose JPEG 8x8 color banding immediately.", fontsize=10, fontname="helv", color=(0.82, 0.86, 0.92))

    # Page 2: fine architectural vector-style elevation rasterized at high DPI
    p2 = doc.new_page(width=LAND_W, height=LAND_H)
    lw, lh = 2400, 1696
    plan = Image.new("RGB", (lw, lh), (252, 251, 248))
    ld = ImageDraw.Draw(plan)
    f_lbl = _load_font(28, bold=True)
    f_sm = _load_font(22)
    # Fine grid inside ROI line_art ([0.10, 0.20, 0.90, 0.72])
    for gx in range(240, 2160, 60):
        ld.line((gx, 340, gx, 1210), fill=(224, 228, 234), width=1)
    for gy in range(340, 1220, 60):
        ld.line((240, gy, 2160, gy), fill=(224, 228, 234), width=1)
    # Elevation outlines + thin hatching
    ld.rectangle((360, 520, 1180, 1120), outline=(24, 28, 36), width=5)
    ld.rectangle((1180, 400, 2020, 1120), outline=(24, 28, 36), width=5)
    for sx in range(390, 1150, 32):
        ld.line((sx, 540, sx, 1100), fill=(52, 58, 68), width=2)
    for dy in range(440, 1100, 28):
        ld.line((1220, dy, 1980, dy), fill=(88, 96, 110), width=2)
    for win_x in range(1260, 1900, 160):
        ld.rectangle((win_x, 520, win_x + 110, 740), fill=(220, 234, 246), outline=(24, 28, 36), width=3)
        ld.line((win_x + 55, 520, win_x + 55, 740), fill=(24, 28, 36), width=2)
    ld.line((280, 1120, 2120, 1120), fill=(18, 20, 24), width=6)
    ld.text((360, 1150), "EAST ELEVATION  1:100   |   ALL DIMENSIONS IN MM   |   HATCH SPACING: 32px / 28px", font=f_lbl, fill=(24, 28, 36))
    ld.text((240, 210), "PORTFOLIO SPREAD 02 — FINE ELEVATION LINEWORK & HATCHING", font=_load_font(44, bold=True), fill=(22, 26, 34))
    ld.text((240, 272), "Aggressive downsampling aliases thin parallel lines into moire patterns and muddy gray bars.", font=f_sm, fill=(80, 88, 102))
    p2.insert_image(pymupdf.Rect(0, 0, LAND_W, LAND_H), stream=_png_bytes(plan))

    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic PDF visual-quality fixtures.")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "pdfs")
    args = parser.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    builders = [
        ("01_passport_mrz.pdf", _build_passport_mrz),
        ("02_mixed_academic.pdf", _build_mixed_academic),
        ("03_flat_ui_scan.pdf", _build_flat_ui_scan),
        ("04_portfolio_gradients.pdf", _build_portfolio_gradients),
    ]
    for name, fn in builders:
        path = out_dir / name
        fn(path, rng)
        print(f"generated {path} ({path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
