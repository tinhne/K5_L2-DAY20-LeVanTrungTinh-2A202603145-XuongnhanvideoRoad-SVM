"""Tạo contact sheet nội bộ cho các clip Day 20."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps


def make_contact_sheet(frames, output):
    folders = [frames / f"c{number:02d}" for number in range(1, 11)]
    width, height = 194, 109
    gutter, header, pad = 4, 25, 12
    tile_w = 5 * width + 4 * gutter + 2 * pad
    tile_h = 4 * height + 3 * gutter + header + 2 * pad
    board = Image.new("RGB", (2 * tile_w, 5 * tile_h), "#e9eef3")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=16)

    for index, folder in enumerate(folders):
        images = sorted(folder.glob("*.jpg"))
        if len(images) != 20:
            raise ValueError(f"{folder.name}: cần 20 JPG, hiện có {len(images)}.")
        col, row = index % 2, index // 2
        x0, y0 = col * tile_w + pad, row * tile_h + pad
        draw.text((x0, y0), f"{folder.name} / 20 frames", font=font, fill="#172839")
        for number, path in enumerate(images):
            x = x0 + (number % 5) * (width + gutter)
            y = y0 + header + (number // 5) * (height + gutter)
            with Image.open(path) as source:
                thumbnail = ImageOps.pad(
                    source.convert("RGB"), (width, height), Image.Resampling.LANCZOS, color="#152332"
                )
            board.paste(thumbnail, (x, y))
            draw.rectangle((x, y + height - 17, x + 35, y + height - 1), fill="#172839")
            draw.text((x + 3, y + height - 19), f"{number + 1:03d}", font=font, fill="#ffffff")

    with TemporaryDirectory(dir=output.parent) as staging:
        candidate = Path(staging) / output.name
        board.save(candidate, format="JPEG", quality=90, optimize=True)
        candidate.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(__file__).resolve().parent.parent / "youtube_downloads"
    parser.add_argument("--dataset", type=Path, default=default, help="Thư mục chứa frames/.")
    parser.add_argument("--output", type=Path, help="Mặc định contact_sheet.jpg trong bộ dữ liệu.")
    args = parser.parse_args()
    output = args.output or args.dataset / "contact_sheet.jpg"
    try:
        make_contact_sheet(args.dataset / "frames", output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(output)


if __name__ == "__main__":
    main()

