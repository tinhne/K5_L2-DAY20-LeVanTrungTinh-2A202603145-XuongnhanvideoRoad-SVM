"""Xuất 20 ảnh JPG mỗi clip theo quy cách Day 20."""

import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from download_youtube_clips import locate_ffmpeg


def extract_clip(ffmpeg, dataset, output, row, team, full):
    clip = row["clip_id"]
    filename = row["video_file"]
    if not re.fullmatch(r"c\d{2}", clip) or not filename or Path(filename).name != filename:
        raise ValueError(f"Mã clip hoặc tên video không hợp lệ cho {clip!r}.")
    source = dataset / "raw" / filename
    if not source.is_file():
        raise ValueError(f"Thiếu video {source}.")
    start = row["start_time"].strip() if full else "0"
    if not start:
        raise ValueError(f"Thiếu start_time cho {clip}.")

    target = output / clip
    names = [f"{team}_{clip}_{number:03d}.jpg" for number in range(1, 21)]
    if target.exists() and set(path.name for path in target.iterdir()) - set(names):
        raise ValueError(f"{target} có tệp khác mẫu. Dùng --output để xuất vào thư mục riêng.")

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        staging = Path(temporary)
        subprocess.run([
            ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
            "-ss", start, "-i", str(source), "-map", "0:v:0",
            "-vf", "fps=5,scale=1280:-2", "-frames:v", "20",
            "-q:v", "2", "-start_number", "1", str(staging / f"{team}_{clip}_%03d.jpg"),
        ], check=True)
        images = sorted(staging.glob("*.jpg"))
        if [image.name for image in images] != names:
            raise ValueError(f"{clip} chỉ xuất được {len(images)}/20 ảnh. Kiểm tra video và mốc cắt.")
        digests = {hashlib.sha256(image.read_bytes()).digest() for image in images}
        if len(digests) != len(names):
            raise ValueError(f"{clip} có {len(names) - len(digests)} ảnh JPG trùng. Kiểm tra đoạn nguồn.")
        target.mkdir(exist_ok=True)
        for image in images:
            image.replace(target / image.name)
    print(f"{clip} OK · 20 ảnh · {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, help="Thư mục chứa raw/ và sources.csv.")
    parser.add_argument("--output", type=Path, help="Thư mục ảnh. Mặc định là frames/ trong bộ dữ liệu.")
    parser.add_argument("--team", default="teamA", help="Tên nhóm dùng trong tên ảnh.")
    parser.add_argument("--clip", action="append", help="Mã clip, ví dụ c01. Có thể lặp cờ này.")
    parser.add_argument("--full", action="store_true", help="Video gốc đầy đủ, cắt theo start_time trong CSV.")
    parser.add_argument("--ffmpeg-dir", type=Path, help="Thư mục bin chứa FFmpeg nếu chưa có trên PATH.")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.team):
        parser.error("--team chỉ nhận chữ ASCII, số, gạch nối và gạch dưới.")

    dataset = args.dataset or Path(__file__).resolve().parent.parent / (
        "youtube_full" if args.full else "youtube_downloads"
    )
    output = args.output or dataset / "frames"
    try:
        ffmpeg, _ = locate_ffmpeg(args.ffmpeg_dir)
        with (dataset / "sources.csv").open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            required = {"clip_id", "video_file"}
            if args.full:
                required.add("start_time")
            if not required.issubset(reader.fieldnames or ()):
                raise ValueError("sources.csv thiếu cột: " + ", ".join(sorted(required - set(reader.fieldnames or ()))))
            rows = {}
            for row in reader:
                clip = row["clip_id"]
                if clip in rows:
                    raise ValueError(f"Mã clip lặp trong sources.csv: {clip}.")
                rows[clip] = row
        selected = list(dict.fromkeys(args.clip or sorted(rows)))
        if not selected:
            raise ValueError("sources.csv chưa có clip.")
        unknown = set(selected) - rows.keys()
        if unknown:
            raise ValueError("Không có trong sources.csv: " + ", ".join(sorted(unknown)))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    successful = 0
    for clip in selected:
        try:
            extract_clip(ffmpeg, dataset, output, rows[clip], args.team, args.full)
            successful += 1
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            print(f"{clip} LỖI: {error}", file=sys.stderr)
    print(f"Hoàn tất {successful}/{len(selected)} clip, {successful * 20} ảnh.")
    return int(successful != len(selected))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
