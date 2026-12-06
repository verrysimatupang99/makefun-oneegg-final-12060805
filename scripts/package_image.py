#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SIZE = 1024
MAX_BYTES = 1_048_576


def font(path: str, size: int):
    if Path(path).exists():
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def cover_square(image: Image.Image, zoom: float, center_x: float, center_y: float) -> Image.Image:
    image = image.convert("RGB")
    width, height = image.size
    side = min(width, height) / max(1.0, zoom)
    side = min(side, width, height)
    cx = width * center_x
    cy = height * center_y
    left = max(0, min(width - side, cx - side / 2))
    top = max(0, min(height - side, cy - side / 2))
    box = tuple(round(v) for v in (left, top, left + side, top + side))
    return image.crop(box).resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def scale_channels(image: Image.Image, red: float, green: float, blue: float) -> Image.Image:
    channels = []
    for channel, factor in zip(image.split(), (red, green, blue)):
        channels.append(channel.point(lambda value, f=factor: max(0, min(255, round(value * f)))))
    return Image.merge("RGB", channels)


def culinary_grade(image: Image.Image, warmth: float, saturation: float, contrast: float, brightness: float) -> Image.Image:
    image = ImageEnhance.Color(image).enhance(saturation)
    image = ImageEnhance.Contrast(image).enhance(contrast)
    image = ImageEnhance.Brightness(image).enhance(brightness)
    return scale_channels(image, 1.0 + warmth, 1.0 + warmth * 0.28, 1.0 - warmth * 0.72)


def add_grain(image: Image.Image, amount: float, seed: int) -> Image.Image:
    if amount <= 0:
        return image
    rng = random.Random(seed)
    noise = Image.effect_noise(image.size, 11).convert("L")
    noise = noise.point(lambda p: max(0, min(255, round((p - 128) * 0.72 + 128 + rng.uniform(-1, 1)))))
    return Image.blend(image, Image.merge("RGB", (noise, noise, noise)), amount)


def add_vignette(image: Image.Image, strength: float) -> Image.Image:
    if strength <= 0:
        return image
    small_size = 256
    mask = Image.new("L", (small_size, small_size), 0)
    pixels = mask.load()
    center = (small_size - 1) / 2
    maximum = math.sqrt(2 * center * center)
    for y in range(small_size):
        for x in range(small_size):
            distance = math.sqrt((x - center) ** 2 + (y - center) ** 2) / maximum
            pixels[x, y] = round(255 * strength * max(0, distance - 0.34) ** 1.7)
    mask = mask.resize(image.size, Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(18))
    dark = Image.new("RGB", image.size, (20, 10, 5))
    return Image.composite(dark, image, mask)


def draw_text_block(image: Image.Image, spec: dict) -> Image.Image:
    if not spec.get("title"):
        return image
    scale = 3
    width = int(spec["width"] * scale)
    height = int(spec["height"] * scale)
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    lines = [line for line in spec.get("lines", []) if line][:3]
    ink = (56, 39, 25, 236)
    accent = (117, 49, 25, 242)
    margin_x = int(width * 0.07)
    available_width = width - margin_x * 2

    def fonts_at(factor: float):
        return (
            font("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", max(8, int(spec.get("title_size", 28) * scale * factor))),
            font("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf", max(7, int(spec.get("body_size", 19) * scale * factor))),
            font("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", max(7, int(spec.get("small_size", 17) * scale * factor))),
        )

    def text_height(chosen_font, text: str) -> int:
        box = chosen_font.getbbox(text or "Ag")
        return max(1, box[3] - box[1])

    def body_font_for(index: int, fonts) -> object:
        return fonts[2] if index == len(lines) - 1 and len(lines) > 2 else fonts[1]

    def measure(fonts) -> tuple[int, int]:
        widest = draw.textlength(spec["title"], font=fonts[0])
        total = text_height(fonts[0], spec["title"]) + int(10 * scale)
        for index, line in enumerate(lines):
            chosen = body_font_for(index, fonts)
            widest = max(widest, draw.textlength(line, font=chosen))
            total += text_height(chosen, line) + int(5 * scale)
        return int(widest), total

    factor = 0.5
    fonts = fonts_at(factor)
    content_height = 0
    for candidate in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52):
        trial_fonts = fonts_at(candidate)
        widest, content_height = measure(trial_fonts)
        if widest <= available_width and content_height <= height * 0.78:
            factor = candidate
            fonts = trial_fonts
            break

    y = max(int(height * 0.09), round((height - content_height) / 2))
    draw.text((margin_x, y), spec["title"], font=fonts[0], fill=accent)
    y += text_height(fonts[0], spec["title"]) + int(5 * scale)
    draw.line((margin_x, y, width - margin_x, y), fill=(128, 82, 43, 94), width=max(1, scale))
    y += int(5 * scale)

    for index, line in enumerate(lines):
        chosen = body_font_for(index, fonts)
        draw.text((margin_x + (index % 2) * 2 * scale, y), line, font=chosen, fill=ink)
        y += text_height(chosen, line) + int(5 * scale)

    layer = layer.resize((int(spec["width"]), int(spec["height"])), Image.Resampling.LANCZOS)
    angle = float(spec.get("angle", 0))
    if angle:
        layer = layer.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    base = image.convert("RGBA")
    x = round(spec["x"] - layer.width / 2)
    y = round(spec["y"] - layer.height / 2)
    base.alpha_composite(layer, (x, y))
    return base.convert("RGB")


def add_steam(image: Image.Image, x: int, y: int, height: int, opacity: float, seed: int) -> Image.Image:
    if opacity <= 0 or height <= 0:
        return image
    rng = random.Random(seed)
    base = image.convert("RGBA")
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    for wisp, offset in enumerate((-34, 0, 34)):
        phase = rng.uniform(0, math.tau)
        points = []
        for step in range(72):
            t = step / 71
            px = x + offset + math.sin(t * math.pi * 3.3 + phase) * (5 + 15 * t) + (t * 10 * (wisp - 1))
            py = y - height * t
            points.append((px, py))
        alpha = int(24 * opacity)
        draw.line(points, fill=(255, 255, 255, alpha), width=3, joint="curve")
    layer = layer.filter(ImageFilter.GaussianBlur(2.2))
    base.alpha_composite(layer)
    return base.convert("RGB")


def save_within_gate(image: Image.Image, target: Path, quality: int) -> tuple[int, int]:
    target.parent.mkdir(parents=True, exist_ok=True)
    chosen = quality
    while chosen >= 72:
        image.save(target, "JPEG", quality=chosen, optimize=True, progressive=True)
        size = target.stat().st_size
        if size <= MAX_BYTES:
            return chosen, size
        chosen -= 3
    image.save(target, "JPEG", quality=71, optimize=True, progressive=True)
    return 71, target.stat().st_size


def package(args: argparse.Namespace) -> dict:
    source = Image.open(args.source)
    image = cover_square(source, args.zoom, args.center_x, args.center_y)
    image = culinary_grade(image, args.warmth, args.saturation, args.contrast, args.brightness)

    if args.steam_opacity > 0:
        image = add_steam(image, args.steam_x, args.steam_y, args.steam_height, args.steam_opacity, args.seed + 31)

    card_spec = {
        "title": args.card_title,
        "lines": args.card_line,
        "x": args.card_x,
        "y": args.card_y,
        "width": args.card_width,
        "height": args.card_height,
        "angle": args.card_angle,
        "title_size": args.card_title_size,
        "body_size": args.card_body_size,
        "small_size": args.card_small_size,
    }
    image = draw_text_block(image, card_spec)
    image = add_vignette(image, args.vignette)
    image = add_grain(image, args.grain, args.seed)
    image = image.filter(ImageFilter.UnsharpMask(radius=1.15, percent=args.sharpen, threshold=3))

    chosen_quality, byte_count = save_within_gate(image, args.target, args.quality)
    with Image.open(target := args.target) as check:
        width, height = check.size
        check.verify()
    result = {
        "ok": (width, height) == (SIZE, SIZE) and byte_count <= MAX_BYTES,
        "width": width,
        "height": height,
        "bytes": byte_count,
        "quality": chosen_quality,
        "target": str(target),
    }
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--quality", type=int, default=94)
    parser.add_argument("--zoom", type=float, default=1.0)
    parser.add_argument("--center-x", type=float, default=0.5)
    parser.add_argument("--center-y", type=float, default=0.5)
    parser.add_argument("--warmth", type=float, default=0.012)
    parser.add_argument("--saturation", type=float, default=1.055)
    parser.add_argument("--contrast", type=float, default=1.035)
    parser.add_argument("--brightness", type=float, default=1.004)
    parser.add_argument("--grain", type=float, default=0.010)
    parser.add_argument("--vignette", type=float, default=0.10)
    parser.add_argument("--sharpen", type=int, default=34)
    parser.add_argument("--seed", type=int, default=12060805)
    parser.add_argument("--steam-opacity", type=float, default=0.0)
    parser.add_argument("--steam-x", type=int, default=520)
    parser.add_argument("--steam-y", type=int, default=430)
    parser.add_argument("--steam-height", type=int, default=300)
    parser.add_argument("--card-title", default="")
    parser.add_argument("--card-line", action="append", default=[])
    parser.add_argument("--card-x", type=float, default=260)
    parser.add_argument("--card-y", type=float, default=852)
    parser.add_argument("--card-width", type=float, default=400)
    parser.add_argument("--card-height", type=float, default=150)
    parser.add_argument("--card-angle", type=float, default=0.0)
    parser.add_argument("--card-title-size", type=int, default=28)
    parser.add_argument("--card-body-size", type=int, default=19)
    parser.add_argument("--card-small-size", type=int, default=17)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = package(args)
    print(json.dumps(result, sort_keys=True))
    if not result["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
