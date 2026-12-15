#!/usr/bin/env python3
"""Render the Google Play developer page assets from src/*.html.

Needs Chromium (headless) and Pillow.  Run from anywhere:
    python3 play-store-assets/build.py

Outputs, next to this script:
    developer-icon-512.png            512 x 512, 32-bit PNG   (Play: developer icon)
    developer-header-4096x2304.jpg    4096 x 2304, JPEG < 1 MB (Play: header image)
    developer-header-notext-4096x2304.jpg   same, without the tagline
"""
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
MAX_BYTES = 1024 * 1024


def chromium():
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        path = shutil.which(name)
        if path:
            return path
    sys.exit("Chromium or Chrome is needed to render the assets.")


def render(html, width, height, scale, out_png, query=""):
    # Snap Chromium cannot see /tmp, so the temporary file lives next to the script.
    subprocess.run(
        [
            chromium(), "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
            f"--force-device-scale-factor={scale}",
            f"--window-size={width},{height}",
            "--virtual-time-budget=3000",
            f"--screenshot={out_png}",
            f"file://{os.path.join(SRC, html)}{query}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def save_jpeg_under_limit(img, path):
    for quality in range(92, 59, -2):
        img.save(path, "JPEG", quality=quality, optimize=True, progressive=True, subsampling=0)
        if os.path.getsize(path) <= MAX_BYTES:
            return quality
    sys.exit(f"{path} is still over 1 MB at quality 60.")


def main():
    tmp = tempfile.mkdtemp(prefix=".render-", dir=HERE)
    try:
        # Icon: render at 4x and downsample for clean anti-aliasing.
        raw = os.path.join(tmp, "icon.png")
        render("icon.html", 512, 512, 4, raw)
        icon = Image.open(raw).convert("RGBA").resize((512, 512), Image.LANCZOS)
        icon_path = os.path.join(HERE, "developer-icon-512.png")
        icon.save(icon_path, optimize=True)
        print(f"{icon_path}  {icon.size}  {os.path.getsize(icon_path) // 1024} KB")

        for name, query in (("developer-header-4096x2304.jpg", ""),
                            ("developer-header-notext-4096x2304.jpg", "?notext")):
            raw = os.path.join(tmp, "header.png")
            render("header.html", 2048, 1152, 2, raw, query)
            img = Image.open(raw).convert("RGB")
            if img.size != (4096, 2304):
                img = img.resize((4096, 2304), Image.LANCZOS)
            path = os.path.join(HERE, name)
            q = save_jpeg_under_limit(img, path)
            print(f"{path}  {img.size}  {os.path.getsize(path) // 1024} KB  (JPEG q{q})")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
