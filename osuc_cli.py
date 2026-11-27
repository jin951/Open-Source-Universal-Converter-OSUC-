#!/usr/bin/env python3
"""
Open Source Universal Converter (OSUC) - CLI
Offline, privacy-first file converter and background remover.
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

IMAGE_FORMATS = {"png", "jpg", "jpeg", "webp", "bmp", "tiff", "tif", "gif", "ico", "pdf"}
AUDIO_FORMATS = {"mp3", "wav", "flac", "ogg", "aac", "m4a"}
VIDEO_FORMATS = {"mp4", "mkv", "avi", "mov", "webm"}
DATA_FORMATS = {"json", "csv", "txt", "md", "html"}


def get_category(ext: str) -> str:
    ext = ext.lower().lstrip(".")
    if ext in IMAGE_FORMATS:
        return "image"
    if ext in AUDIO_FORMATS:
        return "audio"
    if ext in VIDEO_FORMATS:
        return "video"
    if ext in DATA_FORMATS:
        return "data"
    return "unknown"


def remove_background(input_path: Path, output_path: Optional[Path] = None) -> Path:
    """Remove background from an image locally using rembg."""
    try:
        from rembg import remove
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "rembg and Pillow are required for background removal. "
            "Install them with: pip install rembg pillow"
        ) from exc

    if output_path is None:
        output_path = input_path.with_name(f"{input_path.stem}_nobg.png")

    with Image.open(input_path) as img:
        result = remove(img)
        result.save(output_path)

    return output_path


def convert_image(
    input_path: Path,
    output_path: Path,
    quality: int = 90,
    remove_bg: bool = False,
) -> Path:
    """Convert an image to another format locally using Pillow (and optionally rembg)."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Pillow is required for image conversion. Install it with: pip install pillow"
        ) from exc

    target_ext = output_path.suffix.lower().lstrip(".")

    with Image.open(input_path) as img:
        if remove_bg:
            try:
                from rembg import remove
            except ImportError as exc:
                raise RuntimeError(
                    "rembg is required for --remove-bg. Install it with: pip install rembg"
                ) from exc
            img = remove(img)

        # Handle transparency when saving to formats that don't support alpha
        if target_ext in {"jpg", "jpeg", "bmp", "pdf"} and img.mode in {"RGBA", "LA", "P"}:
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if img.mode in {"RGBA", "LA"} else None)
            img = background
        elif target_ext == "ico":
            img = img.convert("RGBA")

        save_kwargs = {}
        if target_ext in {"jpg", "jpeg", "webp"}:
            save_kwargs["quality"] = quality

        img.save(output_path, **save_kwargs)

    return output_path


def convert_media(input_path: Path, output_path: Path) -> Path:
    """Convert audio/video files locally using ffmpeg."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError(
            "ffmpeg is required for audio/video conversion but was not found on PATH. "
            "Install it (e.g. `brew install ffmpeg` on macOS)."
        )

    cmd = [ffmpeg_bin, "-y", "-i", str(input_path), str(output_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{proc.stderr.strip()}")
    return output_path


def convert_data(input_path: Path, output_path: Path) -> Path:
    """Convert between JSON, CSV, TXT, Markdown, and HTML locally."""
    src_ext = input_path.suffix.lower().lstrip(".")
    dst_ext = output_path.suffix.lower().lstrip(".")

    if src_ext == "json" and dst_ext == "csv":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            raise ValueError("JSON to CSV requires a non-empty list of JSON objects.")
        fieldnames = list(data[0].keys())
        with output_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        return output_path

    if src_ext == "csv" and dst_ext == "json":
        with input_path.open("r", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        output_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        return output_path

    if src_ext in {"md", "txt"} and dst_ext == "html":
        text = input_path.read_text(encoding="utf-8")
        try:
            import markdown
            body = markdown.markdown(text)
        except ImportError:
            import html
            body = f"<pre>{html.escape(text)}</pre>"
        html_doc = f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>{body}</body></html>"
        output_path.write_text(html_doc, encoding="utf-8")
        return output_path

    if dst_ext == "txt":
        output_path.write_text(input_path.read_text(encoding="utf-8"), encoding="utf-8")
        return output_path

    raise ValueError(f"Unsupported data conversion: .{src_ext} -> .{dst_ext}")


def convert_file(
    input_path: Path,
    target_format: Optional[str] = None,
    output_path: Optional[Path] = None,
    quality: int = 90,
    remove_bg: bool = False,
) -> Path:
    """Universal offline file converter dispatcher."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if remove_bg and not target_format and not output_path:
        return remove_background(input_path)

    if output_path is None:
        if not target_format:
            raise ValueError("Either target_format or output_path must be provided.")
        ext = target_format.lower().lstrip(".")
        suffix = "_nobg" if remove_bg else ""
        output_path = input_path.with_name(f"{input_path.stem}{suffix}.{ext}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    src_cat = get_category(input_path.suffix)
    dst_cat = get_category(output_path.suffix)

    if src_cat == "image" and dst_cat == "image":
        return convert_image(input_path, output_path, quality=quality, remove_bg=remove_bg)
    if src_cat in {"audio", "video"} and dst_cat in {"audio", "video"}:
        return convert_media(input_path, output_path)
    if src_cat == "data" and dst_cat == "data":
        return convert_data(input_path, output_path)

    raise ValueError(
        f"Cannot convert {input_path.suffix} ({src_cat}) to {output_path.suffix} ({dst_cat})."
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="osuc",
        description="Open Source Universal Converter (OSUC) - Offline file converter & background remover.",
    )
    parser.add_argument("inputs", nargs="+", help="Input file(s) to convert.")
    parser.add_argument("-t", "--to", dest="target_format", help="Target format (e.g. png, jpg, webp, mp3, mp4, csv).")
    parser.add_argument("-o", "--output", help="Explicit output file path (for single input).")
    parser.add_argument("-q", "--quality", type=int, default=90, help="Quality for lossy image formats (1-100, default: 90).")
    parser.add_argument("--remove-bg", action="store_true", help="Remove image background locally using rembg.")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.output and len(args.inputs) > 1:
        print("Error: --output can only be used with a single input file.", file=sys.stderr)
        return 1

    if not args.target_format and not args.output and not args.remove_bg:
        parser.error("Specify --to <format>, --output <path>, or --remove-bg.")

    exit_code = 0
    for item in args.inputs:
        in_path = Path(item)
        out_path = Path(args.output) if args.output else None
        try:
            result = convert_file(
                in_path,
                target_format=args.target_format,
                output_path=out_path,
                quality=args.quality,
                remove_bg=args.remove_bg,
            )
            print(f"[OK] {in_path} -> {result}")
        except Exception as exc:
            print(f"[ERROR] {in_path}: {exc}", file=sys.stderr)
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
