"""Kiểm dữ liệu Day 20 theo QCD-25 và QCD-27, xuất dòng cho Phiếu QC 2."""

import argparse
import csv
import hashlib
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from PIL import Image


def check_source(source):
    if not source:
        return "THIẾU", "Không có dòng nguồn cho clip."
    required = ("video_file", "source_type", "url_or_owner", "licence_or_consent", "start_time")
    missing = [field for field in required if not (source.get(field) or "").strip()]
    if source.get("source_type") == "creative_commons":
        url = urlsplit(source.get("url_or_owner") or "")
        if (url.scheme not in {"https", "http"} or not url.hostname) and "url_or_owner" not in missing:
            missing.append("url_or_owner")
    if missing:
        return "THIẾU", "Thông tin nguồn chưa hợp lệ: " + ", ".join(missing)
    return "ĐỦ HỒ SƠ", "Đủ trường nguồn và giấy phép; đối chiếu quyền dùng trên trang nguồn."


def check_frames(folder, clip):
    if not folder.is_dir():
        return "LỖI", "Thiếu thư mục ảnh."
    photos = sorted(folder.glob("*.jpg"))
    if len(photos) != 20:
        return "LỖI", f"Có {len(photos)}/20 ảnh JPG."
    prefixes, indexes, hashes = set(), [], set()
    pattern = re.compile(rf"([A-Za-z0-9_-]+)_{clip}_(\d{{3}})\.jpg")
    for photo in photos:
        match = pattern.fullmatch(photo.name)
        if not match:
            return "LỖI", f"Sai mẫu tên: {photo.name}."
        team, index = match.groups()
        prefixes.add(team)
        indexes.append(int(index))
        try:
            with Image.open(photo) as image:
                if image.format != "JPEG" or image.width != 1280:
                    return "LỖI", f"Sai định dạng hoặc chiều rộng: {photo.name}."
                image.verify()
            hashes.add(hashlib.sha256(photo.read_bytes()).digest())
        except (OSError, SyntaxError) as error:
            return "LỖI", f"{photo.name}: {error}"
    if len(prefixes) != 1 or indexes != list(range(1, 21)):
        return "LỖI", "Tên nhóm hoặc thứ tự 001–020 không nhất quán."
    if len(hashes) != 20:
        return "LỖI", f"Có {20 - len(hashes)} ảnh trùng theo SHA-256."
    return "ĐẠT", "20 JPEG rộng 1280 px, đúng mẫu tên và thứ tự, 20 mã băm khác nhau."


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=root / "youtube_downloads")
    parser.add_argument("--output", type=Path, help="Tệp mới cho các dòng QC dữ liệu. Mặc định in CSV ra stdout.")
    args = parser.parse_args()

    with (args.dataset / "sources.csv").open(encoding="utf-8-sig", newline="") as table:
        sources = {}
        for row in csv.DictReader(table):
            clip = row["clip_id"]
            if clip in sources:
                parser.error(f"sources.csv lặp mã {clip}.")
            sources[clip] = row

    results = []
    for number in range(1, 11):
        clip = f"c{number:02d}"
        results.append((clip, "QCD-25", *check_source(sources.get(clip))))
        results.append((clip, "QCD-27", *check_frames(args.dataset / "frames" / clip, clip)))
    results.append(("toan_nhom", "QCD-26", "CHƯA KIỂM", "Kiểm ảnh đã che biển số, khuôn mặt và GPS trước khi đưa ra ngoài thư mục nhóm."))
    header = ("clip_id", "qc_code", "status", "evidence")
    if args.output is None:
        writer = csv.writer(sys.stdout)
        writer.writerow(header)
        writer.writerows(results)
    else:
        try:
            with args.output.open("x", encoding="utf-8-sig", newline="") as table:
                writer = csv.writer(table)
                writer.writerow(header)
                writer.writerows(results)
        except FileExistsError:
            parser.error("Tệp đầu ra đã tồn tại. Chọn tên mới để giữ kết quả QC trước đó.")
    return int(any(status in {"LỖI", "THIẾU"} for _, _, status, _ in results))


if __name__ == "__main__":
    raise SystemExit(main())
