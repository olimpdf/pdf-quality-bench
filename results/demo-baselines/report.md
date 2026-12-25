# PDF Visual Quality Comparison Report

- Generated: `2026-12-25T10:39:18Z`
- Full-page metric DPI: `150` (tracks **worst page**, not just average)
- ROI crop DPI: `250` (raw pixel crops, zero retouching/sharpening)
- Engines compared: `demo_pymupdf_150dpi_q75`, `demo_raster_96dpi_q28`

> **How to read the numbers:**
> - **Worst SSIM / PSNR**: lowest-scoring page in the document (catches late-page degradation).
> - **ROI SSIM / Edge %**: measured strictly inside high-risk zones (MRZ, red stamp, table lines, text-on-tint, gradients). `Edge %` near `100%` means sharp strokes; much lower means blurry/mushy.
> - **Text OK**: fraction of selectable characters preserved (only shown for digital-text samples).

## 01_passport_mrz — Simulated Passport / ID Scan (MRZ + Red Seal)

Original size: **10.91 MB**

| Engine | Size | Saved | Worst SSIM | Worst PSNR | Text Kept | Valid |
| --- | --: | --: | --: | --: | --: | :---: |
| `demo_pymupdf_150dpi_q75` | 536.9 KB | 95.1% | 0.9947 | 46.09 dB | — | PASS |
| `demo_raster_96dpi_q28` | 41.7 KB | 99.6% | 0.9220 | 26.16 dB | — | PASS |

### High-Risk ROI Breakdown

**MRZ Machine-Readable Zone (`mrz_code`)**  
![01_passport_mrz mrz_code](crops/01_passport_mrz__mrz_code.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 536.9 KB | 0.9987 | 43.94 dB | 100.5% |
| `demo_raster_96dpi_q28` | 41.7 KB | 0.8812 | 21.63 dB | 96.3% |

**Red Stamp & Fine Serial Text (`seal_and_serial`)**  
![01_passport_mrz seal_and_serial](crops/01_passport_mrz__seal_and_serial.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 536.9 KB | 0.9820 | 37.93 dB | 101.4% |
| `demo_raster_96dpi_q28` | 41.7 KB | 0.8093 | 21.30 dB | 37.9% |

## 02_mixed_academic — Mixed Academic Report (Selectable Text + Table + Photo)

Original size: **21.23 MB**

| Engine | Size | Saved | Worst SSIM | Worst PSNR | Text Kept | Valid |
| --- | --: | --: | --: | --: | --: | :---: |
| `demo_pymupdf_150dpi_q75` | 1.10 MB | 94.8% | 0.9918 | 43.03 dB | 100.0% | PASS |
| `demo_raster_96dpi_q28` | 142.4 KB | 99.3% | 0.8655 | 22.01 dB | 0.0% | PASS |

### High-Risk ROI Breakdown

**Tiny Text & Thin Table Lines (`table_lines`)**  
![02_mixed_academic table_lines](crops/02_mixed_academic__table_lines.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 1.10 MB | 1.0000 | 99.99 dB | 100.0% |
| `demo_raster_96dpi_q28` | 142.4 KB | 0.7520 | 20.22 dB | 58.4% |

**Embedded Color Photo Figure (`photo_figure`)**  
![02_mixed_academic photo_figure](crops/02_mixed_academic__photo_figure.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 1.10 MB | 0.9492 | 36.08 dB | 92.8% |
| `demo_raster_96dpi_q28` | 142.4 KB | 0.7595 | 21.57 dB | 54.8% |

## 03_flat_ui_scan — Flat-Color Screenshot / Invoice Scan (Halo Test)

Original size: **424.0 KB**

| Engine | Size | Saved | Worst SSIM | Worst PSNR | Text Kept | Valid |
| --- | --: | --: | --: | --: | --: | :---: |
| `demo_pymupdf_150dpi_q75` | 423.9 KB | 0.0% | 1.0000 | 99.99 dB | — | PASS |
| `demo_raster_96dpi_q28` | 80.7 KB | 81.0% | 0.9420 | 27.07 dB | — | PASS |

### High-Risk ROI Breakdown

**Crisp Text on Soft Tint (Halo Check) (`text_on_tint`)**  
![03_flat_ui_scan text_on_tint](crops/03_flat_ui_scan__text_on_tint.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 423.9 KB | 1.0000 | 99.99 dB | 100.0% |
| `demo_raster_96dpi_q28` | 80.7 KB | 0.8122 | 20.31 dB | 75.1% |

**Red Badge & Micro Numbers (`red_badge`)**  
![03_flat_ui_scan red_badge](crops/03_flat_ui_scan__red_badge.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 423.9 KB | 1.0000 | 99.99 dB | 100.0% |
| `demo_raster_96dpi_q28` | 80.7 KB | 0.8707 | 22.11 dB | 60.0% |

## 04_portfolio_gradients — Portfolio Spread (Smooth Gradients + Line Art)

Original size: **3.17 MB**

| Engine | Size | Saved | Worst SSIM | Worst PSNR | Text Kept | Valid |
| --- | --: | --: | --: | --: | --: | :---: |
| `demo_pymupdf_150dpi_q75` | 159.4 KB | 95.0% | 0.9970 | 48.99 dB | 100.0% | PASS |
| `demo_raster_96dpi_q28` | 55.5 KB | 98.2% | 0.9374 | 26.24 dB | 0.0% | PASS |

### High-Risk ROI Breakdown

**Smooth Color Gradient (Banding Check) (`smooth_gradient`)**  
![04_portfolio_gradients smooth_gradient](crops/04_portfolio_gradients__smooth_gradient.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 159.4 KB | 0.9960 | 48.16 dB | 26.8% |
| `demo_raster_96dpi_q28` | 55.5 KB | 0.9914 | 41.39 dB | 49.2% |

**Fine Architectural Lines & Caption (`line_art`)**  
![04_portfolio_gradients line_art](crops/04_portfolio_gradients__line_art.png)

| Engine | Output Size | ROI SSIM | ROI PSNR | Edge % |
| --- | --: | --: | --: | --: |
| `demo_pymupdf_150dpi_q75` | 159.4 KB | 1.0000 | 99.99 dB | 100.0% |
| `demo_raster_96dpi_q28` | 55.5 KB | 0.8175 | 21.55 dB | 144.4% |
