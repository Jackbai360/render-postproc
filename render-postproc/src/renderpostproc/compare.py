"""Export side-by-side comparison videos (original render crop | processed output).

Pure presentation helper: reads a finished run directory, decodes RGB frames with
FFmpeg, writes H.264 viewing copies. Not used for acceptance scoring.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

FRAMES = 599
H, W = 464, 824


def ffmpeg_bin():
    return os.environ.get("VIDEO_FFMPEG", "ffmpeg")


def dec(path, h, w):
    cmd = [ffmpeg_bin(), "-v", "error", "-xerror", "-nostdin", "-threads", "3",
           "-i", str(path), "-map", "0:v:0", "-c:v", "rawvideo", "-threads:v", "1",
           "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE)


def enc(path, h, w, fps, crf):
    cmd = [ffmpeg_bin(), "-v", "error", "-nostdin", "-n", "-f", "rawvideo",
           "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "pipe:0",
           "-an", "-c:v", "libx264", "-crf", str(crf), "-preset", "veryfast",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def read_frame(pipe, nbytes, label):
    raw = pipe.stdout.read(nbytes)
    if len(raw) != nbytes:
        raise ValueError(f"{label}: unexpected end of video")
    return raw


def close_dec(pipe):
    if pipe.stdout.read(1):
        raise ValueError("extra frame data in input video")
    pipe.stdout.close()
    if pipe.wait():
        raise RuntimeError("decoder failed")


def close_enc(pipe):
    pipe.stdin.close()
    if pipe.wait():
        raise RuntimeError("encoder failed")


def find_files(scene, from_dir, count, c2_override):
    d = Path(from_dir) / scene
    inputs = json.loads((d / "inputs.json").read_text(encoding="utf-8"))
    render = Path(inputs["render"])
    if count:
        name = f"score{count}.json"
    else:
        name = "score7.json" if (d / "score7.json").exists() else "score4.json"
    rec = json.loads((d / name).read_text(encoding="utf-8"))
    files = {}
    for row in rec["files"]:
        cam = int(row["camera"])
        p = (d / row["file"]).resolve()
        if cam == 2 and c2_override:
            p = Path(c2_override).resolve()
        files[cam] = p
    return render, files, name


def crop_grid(frame, cam):
    r, c = divmod(cam - 1, 4)
    return frame[r * H:(r + 1) * H, c * W:(c + 1) * W]


def compare_camera(scene, cam, render, video, out_dir, fps, crf):
    rpipe = dec(render, 1392, 3296)
    opipe = dec(video, H, W)
    out = out_dir / f"Camera{cam}-compare.mp4"
    pipe = enc(out, H, 2 * W, fps, crf)
    poster = None
    try:
        for t in range(FRAMES):
            rb = read_frame(rpipe, 1392 * 3296 * 3, render)
            ob = read_frame(opipe, H * W * 3, video)
            fr = crop_grid(np.frombuffer(rb, np.uint8).reshape(1392, 3296, 3), cam)
            fo = np.frombuffer(ob, np.uint8).reshape(H, W, 3)
            row = np.concatenate([fr, fo], axis=1)
            pipe.stdin.write(row.tobytes())
            if t == 300:
                poster = row.copy()
        close_dec(rpipe)
        close_dec(opipe)
        close_enc(pipe)
    except Exception:
        try:
            pipe.kill()
        finally:
            pass
        raise
    if poster is not None:
        cv2.imwrite(str(out_dir / f"Camera{cam}-frame300.png"),
                    cv2.cvtColor(poster, cv2.COLOR_RGB2BGR))
    return out


def overview(scene, videos, out_dir, fps, crf):
    cams = sorted(videos)
    pipes = {c: dec(videos[c], H, W) for c in cams}
    oh, ow = 2 * 232, 4 * 412
    out = out_dir / "overview.mp4"
    pipe = enc(out, oh, ow, fps, crf)
    try:
        for t in range(FRAMES):
            canvas = np.zeros((oh, ow, 3), dtype=np.uint8)
            for c in cams:
                buf = read_frame(pipes[c], H * W * 3, videos[c])
                img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
                small = cv2.resize(img, (412, 232), interpolation=cv2.INTER_AREA)
                r, k = divmod(c - 1, 4)
                canvas[r * 232:(r + 1) * 232, k * 412:(k + 1) * 412] = small
                cv2.putText(canvas, f"C{c}", (k * 412 + 6, r * 232 + 22),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            pipe.stdin.write(canvas.tobytes())
        for c in cams:
            close_dec(pipes[c])
        close_enc(pipe)
    except Exception:
        try:
            pipe.kill()
        finally:
            pass
        raise
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scene", required=True)
    ap.add_argument("--from-dir", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--count", type=int, choices=[4, 7])
    ap.add_argument("--cams", default="")
    ap.add_argument("--render", type=Path)
    ap.add_argument("--c2", type=Path, help="override front view file if path moved")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", type=int, default=15)
    ap.add_argument("--no-overview", action="store_true")
    a = ap.parse_args(argv)

    out_dir = a.out.expanduser().resolve()
    if out_dir.exists() and (not out_dir.is_dir() or any(out_dir.iterdir())):
        raise FileExistsError(f"Output must be new or empty: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    render, files, score_name = find_files(a.scene, a.from_dir, a.count, a.c2)
    if a.render:
        render = a.render.expanduser().resolve()
    if not render.is_file():
        raise FileNotFoundError(f"render not found: {render} (use --render)")
    cams = [int(x) for x in a.cams.split(",") if x] if a.cams else sorted(files)
    for c in cams:
        if c not in files:
            raise KeyError(f"camera {c} not in {score_name}")
        if not files[c].is_file():
            raise FileNotFoundError(files[c])

    results = {}
    for c in cams:
        t0 = np.datetime64("now")
        v = compare_camera(a.scene, c, render, files[c], out_dir, a.fps, a.crf)
        results[c] = str(v)
        print("WROTE", v, flush=True)
    if not a.no_overview and set(cams) == set(files):
        v = overview(a.scene, {c: files[c] for c in cams}, out_dir, a.fps, a.crf)
        results["overview"] = str(v)
        print("WROTE", v, flush=True)
    print("DONE", out_dir)


if __name__ == "__main__":
    main()
