"""Generate 2 transparent synthetic baseline outputs so anyone can test compare.py immediately.

NOTE: These are plain PyMuPDF/Pillow baselines demonstrating the harness —
NOT commercial products (iLovePDF, Smallpdf, PDF24, etc.).
"""

from __future__ import annotations

import argparse
from io import BytesIO
from pathlib import Path

import pymupdf
from PIL import Image


def _rewrite_images(src: Path, dst: Path, *, dpi_target: int, quality: int) -> None:
    with pymupdf.open(src) as doc:
        doc.rewrite_images(
            dpi_threshold=dpi_target + 10,
            dpi_target=dpi_target,
            quality=quality,
            bitonal=False,
        )
        doc.save(dst, garbage=4, deflate=True)


def _naive_raster_jpeg(src: Path, dst: Path, *, dpi: int, quality: int) -> None:
    """Deliberately aggressive full-page JPEG baseline to illustrate halo/text loss."""
    scale = dpi / 72.0
    out = pymupdf.open()
    with pymupdf.open(src) as doc:
        for page in doc:
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            buf = BytesIO()
            im.save(buf, format="JPEG", quality=quality, optimize=True)
            np_page = out.new_page(width=page.rect.width, height=page.rect.height)
            np_page.insert_image(np_page.rect, stream=buf.getvalue())
    out.save(dst, garbage=4, deflate=True)
    out.close()


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Create demo baseline outputs for pdf-quality-bench.")
    parser.add_argument("--samples-dir", type=Path, default=root / "samples" / "pdfs")
    parser.add_argument("--outputs-dir", type=Path, default=root / "outputs")
    args = parser.parse_args()

    pdfs = sorted(args.samples_dir.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"No PDFs found in {args.samples_dir}. Run samples/generate_samples.py first.")

    gentle_dir = args.outputs_dir / "demo_pymupdf_150dpi_q75"
    heavy_dir = args.outputs_dir / "demo_raster_96dpi_q28"
    gentle_dir.mkdir(parents=True, exist_ok=True)
    heavy_dir.mkdir(parents=True, exist_ok=True)

    for pdf in pdfs:
        _rewrite_images(pdf, gentle_dir / pdf.name, dpi_target=150, quality=75)
        _naive_raster_jpeg(pdf, heavy_dir / pdf.name, dpi=96, quality=28)
        print(f"baselines built for {pdf.name}")


if __name__ == "__main__":
    main()
