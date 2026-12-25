# PDF Quality Bench

[![License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/Results-CC%20BY%204.0-brightgreen.svg)](LICENSE)

**A visual-quality-first benchmark for PDF compression engines.**

Most PDF compression benchmarks report **average file-size reduction** or **whole-page average SSIM**. In real life, a 70% white-background page can score `0.95+` SSIM globally while turning **MRZ passport lines, red stamps, tiny table numerals, and crisp text on tinted panels into mush**.

`pdf-quality-bench` skips vanity averages and focuses on what human eyes (and document reviewers) actually reject:
1. **Side-by-side raw pixel ROI strips (`crops/*.png`)** at **250 DPI** — zero sharpening, zero retouching.
2. **Worst-page SSIM & PSNR** — catches degradation hiding on page 2 or page 3.
3. **ROI-only SSIM, PSNR, and Laplacian edge-sharpness ratio (`Edge %`)** — drops sharply when strokes turn blurry, spikes above `100%` when aggressive JPEG introduces ringing/halos.
4. **One-line integrity guardrails** — selectable text preservation ratio, page count, page dimensions, and encryption check (catches compressors that silently rasterize vector text).

> **Disclosure:** Maintained by [OlimPDF](https://olimpdf.com/?utm_source=oss_quality_bench). No proprietary compression engine code is included here — this repository contains only synthetic public-domain test fixtures and neutral evaluation tooling. PRs adding outputs or scripts for iLovePDF, Smallpdf, PDF24, Ghostscript, BentoPDF (`hyper-compress`), Stirling-PDF, or any other compressor are welcome.

---

## Preview (Raw 250 DPI ROI Crops)

Below are outputs from the two built-in **synthetic demo baselines** (`demo_pymupdf_150dpi_q75` vs. an aggressive full-page JPEG baseline `demo_raster_96dpi_q28`). *These are reference demo baselines only — not commercial products.*

![MRZ Machine-Readable Zone comparison](results/demo-baselines/crops/01_passport_mrz__mrz_code.png)

![Text on soft tinted background halo comparison](results/demo-baselines/crops/03_flat_ui_scan__text_on_tint.png)

Full demo report: [`results/demo-baselines/report.md`](results/demo-baselines/report.md)

---

## The 4 Synthetic Visual-Stress Fixtures (`samples/`)

Every fixture is generated deterministically (`SEED = 20261225`) with **zero real user data**:

| Sample | Pages | Stress Targets (High-Risk ROIs) |
| :--- | :---: | :--- |
| `01_passport_mrz.pdf` | 1 | `mrz_code` (bottom MRZ + confusable glyphs `0O1lI 8B3D`), `seal_and_serial` (red circular seal + blue signature + fine serial text) |
| `02_mixed_academic.pdf` | 3 | `table_lines` (native vector text + thin horizontal table rules), `photo_figure` (colorful high-frequency plot on page 2) |
| `03_flat_ui_scan.pdf` | 2 | `text_on_tint` (crisp dark text on light blue tint — JPEG halo detector), `red_badge` (bright red badge + micro text — 4:2:0 smear check) |
| `04_portfolio_gradients.pdf` | 2 | `smooth_gradient` (twilight sky gradient — banding check), `line_art` (fine architectural elevation hatching) |

Normalized `[x0, y0, x1, y1]` ROI coordinates live in [`samples/rois.json`](samples/rois.json), so crops stay pixel-aligned regardless of internal downsampling.

---

## Quick Start

Requires Python 3.10+ and only 3 packages (`pymupdf`, `pillow`, `numpy`):

```bash
pip install -r requirements.txt

# 1. Generate the 4 deterministic synthetic PDFs (~2 seconds)
python samples/generate_samples.py

# 2. (Optional) Generate two demo reference baselines to see the harness in action
python bench/run_demo_baselines.py

# 3. Compare everything inside outputs/<engine>/<sample>.pdf
python bench/compare.py --outputs-dir outputs --out-dir results/demo-baselines
```

### Comparing Your Own Engine or Online Tools

Drop outputs into one folder per engine using the exact sample filenames:

```text
outputs/
├── ilovepdf/
│   ├── 01_passport_mrz.pdf
│   ├── 02_mixed_academic.pdf
│   ├── 03_flat_ui_scan.pdf
│   └── 04_portfolio_gradients.pdf
├── smallpdf/
├── bentopdf-hyper/
├── ghostscript/
└── olimpdf/
```

Then run:

```bash
python bench/compare.py --outputs-dir outputs --out-dir results/2026-12-compare
```

Outputs generated in `results/2026-12-compare/`:
- `crops/<sample>__<roi>.png` — side-by-side raw 250 DPI comparison strips
- `report.md` — clean Markdown summary tables (ready to share)
- `results.json` — structured machine-readable scores

> **Tip for fair comparisons:** Compare compressors near the **same output byte size** (iso-size comparison) — any engine can hit a smaller size by turning images into unreadable JPEG mush.

---

## Demo Baseline Results (`2026-12-25`)

Measured with `page_dpi=150`, `roi_dpi=250`:

| Sample | Original | Engine | Output Size | Worst SSIM | Worst PSNR | Text Kept |
| :--- | --: | :--- | --: | --: | --: | --: |
| `01_passport_mrz` | 10.91 MB | `demo_pymupdf_150dpi_q75` | 536.9 KB | 0.9947 | 46.09 dB | — |
| `01_passport_mrz` | 10.91 MB | `demo_raster_96dpi_q28` | 41.7 KB | 0.9220 | 26.16 dB | — |
| `02_mixed_academic` | 21.23 MB | `demo_pymupdf_150dpi_q75` | 1.10 MB | 0.9918 | 43.03 dB | 100.0% |
| `02_mixed_academic` | 21.23 MB | `demo_raster_96dpi_q28` | 142.4 KB | 0.8655 | 22.01 dB | **0.0%** |
| `03_flat_ui_scan` | 424.0 KB | `demo_pymupdf_150dpi_q75` | 423.9 KB | 1.0000 | 99.99 dB | — |
| `03_flat_ui_scan` | 424.0 KB | `demo_raster_96dpi_q28` | 80.7 KB | 0.9420 | 27.07 dB | — |
| `04_portfolio_gradients` | 3.17 MB | `demo_pymupdf_150dpi_q75` | 159.4 KB | 0.9970 | 48.99 dB | 100.0% |
| `04_portfolio_gradients` | 3.17 MB | `demo_raster_96dpi_q28` | 55.5 KB | 0.9374 | 26.24 dB | **0.0%** |

Notice how `demo_raster_96dpi_q28` still posts `0.92–0.94` whole-page SSIM on scans — yet its ROI `seal_and_serial` edge retention collapses to **37.9%** and `04_portfolio_gradients` `line_art` spikes to **144.4%** due to visible JPEG ringing!

---

## How This Differs from Existing Benchmarks

- **BentoPDF (`bentopdf-hyper-compress`)** maintains an excellent large-scale corpus benchmark (1,000–2,104 real PDFs) focused on aggregate preset compression ratios, throughput, and average SSIMULACRA2.
- **`pdf-quality-bench`** is intentionally lightweight and **visual-inspection-first**: 4 deterministic synthetic PDFs, zero downloads, raw 250 DPI zoomed ROI strips for human eyes, worst-page scoring, edge-sharpness/ringing detection, and text-layer checks.

---

## 中文简介

这是一个**聚焦真实画质与细节清晰度**的开源 PDF 压缩验收套件（零真实用户数据、仅依赖 `pymupdf`、`pillow`、`numpy`）。

很多工具靠暴力降画质把 PDF 压得很小，全局平均分看着也不低，但放大一看**护照 MRZ 码、红章、小字、浅底色文字已经糊成一团**。本仓库一键生成 4 份合成压力样张，并对多工具输出自动产出一眼分高下的 **250 DPI 原始像素并排放大对比图（`crops/*.png`）**、最差页 SSIM/PSNR、局部边缘锐度（Edge %）与文字层留存检查。

- 在线精准目标体积压缩（保留原生可选中文字层）：[OlimPDF](https://olimpdf.com/zh/compress-pdf?utm_source=oss_quality_bench)
- 本地门户预检 CLI（配套 GitHub 仓）：[olimpdf-portal-checker](https://github.com/Raysen987/olimpdf-portal-checker)

## License

- Source code: **MIT**
- Benchmark results & generated reports under `results/`: **CC BY 4.0**
