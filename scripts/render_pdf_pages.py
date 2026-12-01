from __future__ import annotations

import argparse
from pathlib import Path

import fitz
from PIL import Image, ImageDraw


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input_pdf")
    parser.add_argument("output_dir")
    parser.add_argument("--scale", type=float, default=2.0)
    args = parser.parse_args()
    pdf = Path(args.input_pdf).resolve()
    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf)
    paths: list[Path] = []
    for index, page in enumerate(doc):
        pix = page.get_pixmap(matrix=fitz.Matrix(args.scale, args.scale), alpha=False)
        path = out / f"page-{index + 1:02d}.png"
        pix.save(path)
        paths.append(path)

    for start in range(0, len(paths), 9):
        subset = paths[start : start + 9]
        sheet = Image.new("RGB", (1350, 1740), "#d8d8d8")
        draw = ImageDraw.Draw(sheet)
        for offset, path in enumerate(subset):
            image = Image.open(path).convert("RGB")
            image.thumbnail((420, 520))
            x = (offset % 3) * 450 + 15
            y = (offset // 3) * 580 + 30
            sheet.paste(image, (x, y))
            draw.text((x, y - 22), path.stem, fill="black")
        sheet.save(out / f"contact-{start + 1:02d}-{start + len(subset):02d}.png")
    print(f"pages={len(paths)} contacts={(len(paths) + 8) // 9}")


if __name__ == "__main__":
    main()
