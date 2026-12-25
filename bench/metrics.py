"""Zero-extra-dependency visual quality & PDF integrity metrics (NumPy + PyMuPDF)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pymupdf


@dataclass(frozen=True)
class ImageQuality:
    psnr_db: float
    ssim: float
    edge_ratio: float


def _to_float_rgb(arr: np.ndarray) -> np.ndarray:
    return arr.astype(np.float64)


def _to_luma(arr: np.ndarray) -> np.ndarray:
    rgb = _to_float_rgb(arr)
    return 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]


def compute_psnr(ref: np.ndarray, test: np.ndarray) -> float:
    diff = _to_float_rgb(ref) - _to_float_rgb(test)
    mse = float(np.mean(diff * diff))
    if mse <= 1e-12:
        return 99.99
    return round(10.0 * math.log10((255.0 * 255.0) / mse), 2)


def _box_blur_2d(img: np.ndarray, win: int = 11) -> np.ndarray:
    """Fast separable box filter via cumulative sums (valid-mode output)."""
    pad = win // 2
    p = np.pad(img, ((pad, pad), (pad, pad)), mode="reflect")
    # Horizontal cumulative sum
    ch = np.pad(p, ((0, 0), (1, 0)), mode="constant").cumsum(axis=1)
    hsum = (ch[:, win:] - ch[:, :-win]) / win
    # Vertical cumulative sum
    cv = np.pad(hsum, ((1, 0), (0, 0)), mode="constant").cumsum(axis=0)
    return (cv[win:, :] - cv[:-win, :]) / win


def compute_ssim(ref: np.ndarray, test: np.ndarray, win: int = 11) -> float:
    """Windowed luminance SSIM (Wang et al. 2004, uniform 11x11 window)."""
    x = _to_luma(ref)
    y = _to_luma(test)
    h, w = x.shape
    eff_win = min(win, h if h % 2 == 1 else h - 1, w if w % 2 == 1 else w - 1)
    if eff_win < 3:
        return 1.0 if float(np.mean((x - y) ** 2)) < 1e-6 else 0.0

    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2

    mu_x = _box_blur_2d(x, eff_win)
    mu_y = _box_blur_2d(y, eff_win)

    mu_x2 = mu_x * mu_x
    mu_y2 = mu_y * mu_y
    mu_xy = mu_x * mu_y

    sig_x2 = np.maximum(0.0, _box_blur_2d(x * x, eff_win) - mu_x2)
    sig_y2 = np.maximum(0.0, _box_blur_2d(y * y, eff_win) - mu_y2)
    sig_xy = _box_blur_2d(x * y, eff_win) - mu_xy

    num = (2.0 * mu_xy + c1) * (2.0 * sig_xy + c2)
    den = (mu_x2 + mu_y2 + c1) * (sig_x2 + sig_y2 + c2)
    return round(float(np.mean(num / den)), 4)


def _laplacian_var(luma: np.ndarray) -> float:
    if luma.shape[0] < 3 or luma.shape[1] < 3:
        return 0.0
    lap = (
        -4.0 * luma[1:-1, 1:-1]
        + luma[:-2, 1:-1]
        + luma[2:, 1:-1]
        + luma[1:-1, :-2]
        + luma[1:-1, 2:]
    )
    return float(np.var(lap))


def compute_edge_ratio(ref: np.ndarray, test: np.ndarray) -> float:
    """Ratio of high-frequency Laplacian variance (test / ref).

    Values well below 1.0 indicate softening/blurring of text strokes or fine lines.
    Values well above 1.0 can indicate ringing/oversharpening artifacts.
    """
    ref_var = _laplacian_var(_to_luma(ref))
    if ref_var < 1e-6:
        return 1.0
    return round(_laplacian_var(_to_luma(test)) / ref_var, 3)


def measure_image_quality(ref: np.ndarray, test: np.ndarray) -> ImageQuality:
    if ref.shape != test.shape:
        raise ValueError(f"Shape mismatch: {ref.shape} vs {test.shape}")
    return ImageQuality(
        psnr_db=compute_psnr(ref, test),
        ssim=compute_ssim(ref, test),
        edge_ratio=compute_edge_ratio(ref, test),
    )


def render_page_rgb(doc: pymupdf.Document, page_index: int, dpi: int) -> np.ndarray:
    scale = dpi / 72.0
    page = doc.load_page(page_index)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False)
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).copy()


def crop_normalized_roi(arr: np.ndarray, box: list[float]) -> np.ndarray:
    h, w, _ = arr.shape
    x0 = max(0, min(w - 1, int(round(box[0] * w))))
    y0 = max(0, min(h - 1, int(round(box[1] * h))))
    x1 = max(x0 + 1, min(w, int(round(box[2] * w))))
    y1 = max(y0 + 1, min(h, int(round(box[3] * h))))
    return arr[y0:y1, x0:x1, :]


def inspect_pdf_integrity(ref_path: str, test_path: str) -> dict:
    with pymupdf.open(ref_path) as ref_doc:
        ref_pages = len(ref_doc)
        ref_rects = [(float(p.rect.width), float(p.rect.height)) for p in ref_doc]
        ref_chars = sum(len(p.get_text("text").strip()) for p in ref_doc)

    with pymupdf.open(test_path) as test_doc:
        encrypted = bool(test_doc.needs_pass)
        test_pages = len(test_doc)
        if encrypted:
            return {
                "valid": False,
                "error": "encrypted",
                "page_count_match": False,
                "max_rect_drift_pt": None,
                "text_ratio": None,
                "ref_chars": ref_chars,
                "test_chars": 0,
            }
        test_rects = [(float(p.rect.width), float(p.rect.height)) for p in test_doc]
        test_chars = sum(len(p.get_text("text").strip()) for p in test_doc)

    page_match = ref_pages == test_pages
    max_drift = None
    if page_match and ref_pages > 0:
        max_drift = round(
            max(
                max(abs(rw - tw), abs(rh - th))
                for (rw, rh), (tw, th) in zip(ref_rects, test_rects)
            ),
            2,
        )
    text_ratio = round(test_chars / ref_chars, 4) if ref_chars > 0 else None
    return {
        "valid": page_match and (max_drift is None or max_drift <= 1.5),
        "error": None if page_match else f"page_mismatch:{ref_pages}->{test_pages}",
        "page_count_match": page_match,
        "max_rect_drift_pt": max_drift,
        "text_ratio": text_ratio,
        "ref_chars": ref_chars,
        "test_chars": test_chars,
    }
