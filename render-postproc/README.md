# render-postproc

Offline video rendering post-processing toolkit (internal component).

Takes multi-camera render outputs and reference footage, and produces per-camera lossless RGB final videos, per-phase evaluation records, and an HTML report. Supports two processing entry points: front-view single stream and joint multi-camera.

## Requirements

- Linux x86_64
- CPython 3.12
- CUDA build of PyTorch and the dependencies in `requirements.txt`
- FFmpeg with `libx264rgb` support (point to it via `VIDEO_FFMPEG`, or use `ffmpeg` from `PATH`)
- GPU with ≥ 16 GiB VRAM recommended (set `POOL_LOW_VRAM=1` if VRAM is limited)

## Installation

```bash
pip install --no-deps render_postproc-0.1.0-cp312-cp312-linux_x86_64.whl
# Dependencies (numpy / opencv / torch / torchvision / transformers, etc.) are installed separately per requirements.txt
```

For offline environments, install the prebuilt wheel (cp312, linux_x86_64) shipped in the repository's `dist/` or in the offline bundle.

## Quick Start

Three commands are installed: `render-postproc` (joint multi-camera processing), `render-postproc-front` (front-view single stream), and `render-postproc-compare` (comparison video export).

```bash
# Front view only: produce the front-view lossless final video and result.json
render-postproc-front fit --scene <ID> --out <new_dir> --cache-parent /dev/shm

# Joint multi-camera: 4-way / 7-way processing, export, and re-check
render-postproc fit --scene <ID> --count 4 --out <new_dir> \
    --front-dir <front_result_dir> --gt-root <reference_assets_dir> --cache-parent /dev/shm

# Check assets
render-postproc check --scene <ID> --for fit --count 4 \
    --front-dir <front_result_dir> --gt-root <reference_assets_dir>

# Re-evaluate existing results (without reprocessing)
render-postproc score --scene <ID> --count 4 --from-dir <result_dir> --out <new_dir> \
    --front-dir <front_result_dir> --gt-root <reference_assets_dir>

# Front-view re-check
render-postproc-front score --scene <ID> --from-dir <result_dir> --out <new_dir>
render-postproc-front verify --scene <ID> --out <new_dir>

# Export comparison videos (left: cropped original render, right: final output; H.264 for easy viewing, presentation only)
render-postproc-compare --scene <ID> --from-dir <result_dir> --out <new_dir>
# Optional: --count 4|7, --cams 2,3,4,7, --render <render.mp4>, --c2 <front_final_video>, --no-overview
```

You can also run the module directly: `python -m renderpostproc ...`.

## Configuration

- Asset index: `assets.json` in the install directory (main pipeline) and `front/assets.json` (front view), containing relative paths, sizes, and SHA-256 of scene files.
  - Base data root: `root` in both index files defaults to the neutral placeholder `/data/render-postproc`; set your actual data directory with `--root <data_root_dir>` or the `A_ROOT` environment variable (required unless your data lives at the placeholder path);
  - Specify the reference asset cache directory with `--gt-root <dir>` or the `MULTI_GT` environment variable;
  - Paths starting with `@` are resolved relative to the package directory (model weights).
- Show the install directory: `python -c "import renderpostproc, pathlib; print(pathlib.Path(renderpostproc.__file__).parent)"`
- Keep the weights directory `models/` (`w0.bin`, `w1.bin`, `s0/`) complete; do not rename its files.

## Output

- Result directory: `summary.csv` / `summary.json` (per-phase summary), `recheck*.json` (re-check records), `index.html`, per-camera diagnostic tables (`.csv`), and the per-camera lossless-RGB final videos `Camera<N>-A-*.mp4` under `<ID>/` (`*` stands for the tool's literal lossless-RGB filename suffix).
- Front-view result directory: the front-view lossless-RGB video `A-*.mp4` under `<ID>/`, plus `result.json`, `recheck.json`, `phases.csv`.
- In output JSON/CSV files, the two distance metric fields are `m0` and `m1`; the pass criteria are below 30 and 300 respectively.
- `render-postproc-compare` writes `<out>/<scene>/Camera<N>-compare.mp4` (1648x464, original render on the left and final output on the right, 599 frames at 30 fps), `Camera<N>-frame300.png`, and `overview.mp4` (7-way grid); these are H.264 viewing copies and are not acceptance files.

## Notes

- Final videos are encoded as lossless RGB; if a downstream consumer needs a compressed format, re-validate using the actual delivered files.
- Model weights are public pretrained weights; the algorithm implementation is distributed with the package as precompiled binaries.
