"""Compare PDF compressors with a visual-quality-first lens.

Produces:
  - Side-by-side zoomed ROI strips (`<out>/crops/<sample>__<roi>.png`)
    with NO sharpening or retouching — raw rendered pixels only.
  - Machine-readable `results.json` (per-sample, worst-page, and per-ROI metrics).
  - Clean Markdown summary `report.md` ready for GitLab / blog posts.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont

from metrics import (
    crop_normalized_roi,
    inspect_pdf_integrity,
    measure_image_quality,
    render_page_rgb,
)


def _label_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _fmt_size(n_bytes: int) -> str:
    if n_bytes >= 1_000_000:
        return f"{n_bytes / 1_000_000:.2f} MB"
    return f"{n_bytes / 1000:.1f} KB"


def _save_roi_strip(
    out_path: Path,
    title: str,
    panels: list[tuple[str, str, np.ndarray]],
    *,
    max_panel_width: int = 760,
) -> None:
    """Save side-by-side (or 2-column grid for >3 panels) raw crop comparison strip."""
    font_title = _label_font(22, bold=True)
    font_head = _label_font(17, bold=True)
    font_sub = _label_font(14)

    resized: list[tuple[str, str, Image.Image]] = []
    for name, subtitle, arr in panels:
        im = Image.fromarray(arr, mode="RGB")
        if im.width > max_panel_width:
            scale = max_panel_width / im.width
            im = im.resize((max_panel_width, max(1, round(im.height * scale))), Image.Resampling.LANCZOS)
        resized.append((name, subtitle, im))

    pw = max(im.width for _, _, im in resized)
    ph = max(im.height for _, _, im in resized)
    cols = 2 if len(resized) >= 4 else len(resized)
    rows = (len(resized) + cols - 1) // cols

    pad = 16
    top_bar = 54
    label_h = 52
    cell_w = pw
    cell_h = ph + label_h

    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = top_bar + pad + rows * (cell_h + pad)
    canvas = Image.new("RGB", (canvas_w, canvas_h), (245, 247, 250))
    draw = ImageDraw.Draw(canvas)

    draw.rectangle((0, 0, canvas_w, top_bar), fill=(22, 30, 44))
    draw.text((pad, 15), title, font=font_title, fill=(246, 248, 252))

    for i, (name, subtitle, im) in enumerate(resized):
        r, c = divmod(i, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = top_bar + pad + r * (cell_h + pad)
        draw.rectangle((x0, y0, x0 + cell_w, y0 + label_h), fill=(232, 236, 243) if i == 0 else (255, 255, 255))
        draw.text((x0 + 10, y0 + 7), name, font=font_head, fill=(18, 24, 34))
        draw.text((x0 + 10, y0 + 29), subtitle, font=font_sub, fill=(72, 82, 98))
        # Center image inside cell if slightly smaller
        ix = x0 + (cell_w - im.width) // 2
        iy = y0 + label_h + (ph - im.height) // 2
        canvas.paste(im, (ix, iy))
        draw.rectangle((x0, y0, x0 + cell_w, y0 + cell_h), outline=(186, 194, 206), width=1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)


def _match_shape(ref: np.ndarray, test: np.ndarray) -> np.ndarray:
    if ref.shape == test.shape:
        return test
    im = Image.fromarray(test, mode="RGB").resize((ref.shape[1], ref.shape[0]), Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.uint8)


def _build_report_md(data: dict[str, Any]) -> str:
    lines = [
        "# PDF Visual Quality Comparison Report",
        "",
        f"- Generated: `{data['generated_at']}`",
        f"- Full-page metric DPI: `{data['page_dpi']}` (tracks **worst page**, not just average)",
        f"- ROI crop DPI: `{data['roi_dpi']}` (raw pixel crops, zero retouching/sharpening)",
        f"- Engines compared: {', '.join(f'`{e}`' for e in data['engines'])}",
        "",
        "> **How to read the numbers:**",
        "> - **Worst SSIM / PSNR**: lowest-scoring page in the document (catches late-page degradation).",
        "> - **ROI SSIM / Edge %**: measured strictly inside high-risk zones (MRZ, red stamp, table lines, text-on-tint, gradients). `Edge %` near `100%` means sharp strokes; much lower means blurry/mushy.",
        "> - **Text OK**: fraction of selectable characters preserved (only shown for digital-text samples).",
        "",
    ]

    for sample in data["samples"]:
        lines += [
            f"## {sample['id']} — {sample['title']}",
            "",
            f"Original size: **{_fmt_size(sample['original_bytes'])}**",
            "",
            "| Engine | Size | Saved | Worst SSIM | Worst PSNR | Text Kept | Valid |",
            "| --- | --: | --: | --: | --: | --: | :---: |",
        ]
        for eng, res in sample["engines"].items():
            if res.get("missing"):
                lines.append(f"| `{eng}` | — | — | — | — | — | missing |")
                continue
            saved = f"{res['reduction_pct']:.1f}%"
            txt = "—" if res["integrity"]["text_ratio"] is None else f"{res['integrity']['text_ratio'] * 100:.1f}%"
            ok = "PASS" if res["integrity"]["valid"] else "FAIL"
            lines.append(
                f"| `{eng}` | {_fmt_size(res['bytes'])} | {saved} | "
                f"{res['worst_page_ssim']:.4f} | {res['worst_page_psnr']:.2f} dB | {txt} | {ok} |"
            )

        lines += ["", "### High-Risk ROI Breakdown", ""]
        for roi in sample["rois"]:
            lines += [
                f"**{roi['label']} (`{roi['id']}`)**  ",
                f"![{sample['id']} {roi['id']}](crops/{sample['id']}__{roi['id']}.png)",
                "",
                "| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |",
                "| --- | --: | --: | --: | --: |",
            ]
            for eng, score in roi["scores"].items():
                eng_bytes = sample["engines"][eng]["bytes"]
                lines.append(
                    f"| `{eng}` | {_fmt_size(eng_bytes)} | {score['ssim']:.4f} | "
                    f"{score['psnr_db']:.2f} dB | {score['edge_ratio'] * 100:.1f}% |"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Visual-quality-first PDF compression benchmark.")
    parser.add_argument("--spec", type=Path, default=Path(__file__).resolve().parent.parent / "samples" / "rois.json")
    parser.add_argument("--samples-dir", type=Path, default=Path(__file__).resolve().parent.parent / "samples" / "pdfs")
    parser.add_argument("--outputs-dir", type=Path, default=Path(__file__).resolve().parent.parent / "outputs")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent.parent / "results" / "latest")
    parser.add_argument("--page-dpi", type=int, default=150)
    parser.add_argument("--roi-dpi", type=int, default=250)
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    engine_dirs = sorted(p for p in args.outputs_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not engine_dirs:
        raise SystemExit(f"No engine folders found in {args.outputs_dir}. Example: outputs/ilovepdf/01_passport_mrz.pdf")

    engines = [d.name for d in engine_dirs]
    out_dir: Path = args.out_dir
    crops_dir = out_dir / "crops"
    out_dir.mkdir(parents=True, exist_ok=True)
    crops_dir.mkdir(parents=True, exist_ok=True)

    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "page_dpi": args.page_dpi,
        "roi_dpi": args.roi_dpi,
        "engines": engines,
        "samples": [],
    }

    for sample_spec in spec["samples"]:
        ref_path = args.samples_dir / sample_spec["file"]
        if not ref_path.exists():
            print(f"[skip] missing sample {ref_path}")
            continue

        orig_bytes = ref_path.stat().st_size
        sample_result: dict[str, Any] = {
            "id": sample_spec["id"],
            "title": sample_spec["title"],
            "original_bytes": orig_bytes,
            "engines": {},
            "rois": [],
        }

        with pymupdf.open(ref_path) as ref_doc:
            ref_page_count = len(ref_doc)
            ref_pages_rgb = [render_page_rgb(ref_doc, i, args.page_dpi) for i in range(ref_page_count)]
            ref_roi_pages: dict[int, np.ndarray] = {}
            for roi in sample_spec["rois"]:
                pi = int(roi["page"])
                if pi not in ref_roi_pages:
                    ref_roi_pages[pi] = render_page_rgb(ref_doc, pi, args.roi_dpi)

        open_docs: dict[str, pymupdf.Document] = {}
        try:
            for eng in engines:
                cand_path = args.outputs_dir / eng / sample_spec["file"]
                if not cand_path.exists():
                    sample_result["engines"][eng] = {"missing": True}
                    continue
                cand_bytes = cand_path.stat().st_size
                integrity = inspect_pdf_integrity(str(ref_path), str(cand_path))
                reduction = (1.0 - cand_bytes / orig_bytes) * 100.0 if orig_bytes else 0.0

                page_scores = []
                if integrity["valid"]:
                    doc = pymupdf.open(cand_path)
                    open_docs[eng] = doc
                    for i, ref_rgb in enumerate(ref_pages_rgb):
                        cand_rgb = _match_shape(ref_rgb, render_page_rgb(doc, i, args.page_dpi))
                        q = measure_image_quality(ref_rgb, cand_rgb)
                        page_scores.append({"page": i, "ssim": q.ssim, "psnr_db": q.psnr_db, "edge_ratio": q.edge_ratio})

                worst_ssim = min((p["ssim"] for p in page_scores), default=0.0)
                worst_psnr = min((p["psnr_db"] for p in page_scores), default=0.0)
                sample_result["engines"][eng] = {
                    "bytes": cand_bytes,
                    "reduction_pct": round(reduction, 2),
                    "integrity": integrity,
                    "worst_page_ssim": worst_ssim,
                    "worst_page_psnr": worst_psnr,
                    "pages": page_scores,
                }
                print(
                    f"[{sample_spec['id']}] {eng}: {_fmt_size(cand_bytes)} "
                    f"({reduction:.1f}% saved) worst SSIM={worst_ssim:.4f} PSNR={worst_psnr:.2f} dB"
                )

            for roi in sample_spec["rois"]:
                pi = int(roi["page"])
                ref_crop = crop_normalized_roi(ref_roi_pages[pi], roi["box"])
                panels: list[tuple[str, str, np.ndarray]] = [
                    ("Original", f"{_fmt_size(orig_bytes)}  |  100% reference", ref_crop)
                ]
                roi_scores: dict[str, dict[str, float]] = {}
                for eng in engines:
                    if eng not in open_docs:
                        continue
                    eng_bytes = sample_result["engines"][eng]["bytes"]
                    eng_page = render_page_rgb(open_docs[eng], pi, args.roi_dpi)
                    eng_page = _match_shape(ref_roi_pages[pi], eng_page)
                    eng_crop = crop_normalized_roi(eng_page, roi["box"])
                    q = measure_image_quality(ref_crop, eng_crop)
                    roi_scores[eng] = {
                        "ssim": q.ssim,
                        "psnr_db": q.psnr_db,
                        "edge_ratio": q.edge_ratio,
                    }
                    subtitle = f"{_fmt_size(eng_bytes)}  |  SSIM {q.ssim:.3f}  |  PSNR {q.psnr_db:.1f} dB  |  Edge {q.edge_ratio * 100:.0f}%"
                    panels.append((eng, subtitle, eng_crop))

                strip_path = crops_dir / f"{sample_spec['id']}__{roi['id']}.png"
                _save_roi_strip(
                    strip_path,
                    f"{sample_spec['id']} — {roi['label']} ({args.roi_dpi} DPI raw crop)",
                    panels,
                )
                sample_result["rois"].append(
                    {
                        "id": roi["id"],
                        "label": roi["label"],
                        "page": pi,
                        "box": roi["box"],
                        "scores": roi_scores,
                    }
                )
        finally:
            for doc in open_docs.values():
                doc.close()

        summary["samples"].append(sample_result)

    (out_dir / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out_dir / "report.md").write_text(_build_report_md(summary), encoding="utf-8")
    print(f"\nWrote {out_dir / 'report.md'}, {out_dir / 'results.json'}, and strips in {crops_dir}")


if __name__ == "__main__":
    main()
