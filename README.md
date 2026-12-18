# render-postproc

`render-postproc` is a **video quality optimization component** for offline rendering pipelines. It reads multi-camera render outputs and reference footage, runs per-camera post-processing and quality assessment, and produces lossless RGB final videos, per-phase evaluation records, and an HTML diagnostic report to help locate rendering defects and keep output quality consistent. It can also export side-by-side "original render | final output" comparison videos for manual review.

## Repository Layout

```
render-postproc/          Component source tree (Python 3.12 package; core implementation shipped as precompiled binaries)
requirements.txt          Runtime dependency list
CHECKSUMS.sha256          Checksums for delivered files
```

The prebuilt wheel (`render_postproc-0.1.0-cp312-cp312-linux_x86_64.whl`, cp312 / Linux x86_64, including the core `.so` modules, model weights, and templates) is published as an attachment of the [v0.1.0 Release](https://github.com/Jackbai360/render-postproc/releases/tag/v0.1.0) and is not tracked in git history.

## Requirements

- Linux x86_64, CPython 3.12
- CUDA build of PyTorch and the dependencies listed in `requirements.txt` (numpy / opencv / torch / torchvision / transformers, etc.)
- FFmpeg with `libx264rgb` support (point to it via `VIDEO_FFMPEG`, or use `ffmpeg` from `PATH`)
- GPU with ≥ 16 GiB VRAM recommended (set `POOL_LOW_VRAM=1` if VRAM is limited)

## Installation

```bash
pip install -r requirements.txt                     # or use dependencies preinstalled in your offline environment
pip install --no-deps render_postproc-0.1.0-cp312-cp312-linux_x86_64.whl
```

Three commands are installed: `render-postproc` (joint multi-camera processing), `render-postproc-front` (single front-view processing), and `render-postproc-compare` (comparison video export).

## Quick Start

```bash
# Front view only: produce the lossless final video and result.json
render-postproc-front fit --scene <ID> --out <output_dir> --cache-parent /dev/shm

# Joint multi-camera: process, export, and re-check
render-postproc fit --scene <ID> --count 4 --out <output_dir> \
    --front-dir <front_result_dir> --gt-root <reference_assets_dir> --cache-parent /dev/shm

# Asset check / re-evaluate existing results
render-postproc check --scene <ID> --for fit --count 4 --front-dir <front_result_dir> --gt-root <reference_assets_dir>
render-postproc score --scene <ID> --count 4 --from-dir <result_dir> --out <output_dir> \
    --front-dir <front_result_dir> --gt-root <reference_assets_dir>

# Export comparison videos (left: cropped original render, right: final output; H.264 viewing copies, for presentation only)
render-postproc-compare --scene <ID> --from-dir <result_dir> --out <output_dir>
```

You can also run it as a module: `python -m renderpostproc ...`. The data root can be overridden with `--root <dir>` or the `A_ROOT` environment variable, and the reference asset cache with `--gt-root` or `MULTI_GT`. See `render-postproc/README.md` for full option details.

## Verification

After downloading the wheel (place it in the repository root), verify it against `CHECKSUMS.sha256`:

```bash
sha256sum -c CHECKSUMS.sha256
```
