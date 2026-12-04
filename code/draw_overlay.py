"""Vẽ nhãn từ XML CVAT for video 1.1 lên ảnh frame để rà bằng mắt.

Ví dụ:
  python3 code/draw_overlay.py cvat_export/teamA_c01_ann1.xml youtube_downloads/frames/c01 15 out.png
  python3 code/draw_overlay.py a.xml youtube_downloads/frames/c01 15 out.png --crop 500,350,900,500 --scale 3
Số frame là số JPG (1–20). Frame XML = số JPG - 1.
"""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

COLORS = {"lane": (255, 215, 0), "drivable": (0, 200, 255), "traffic_light": (255, 60, 60),
          "traffic_sign": (190, 90, 255), "crosswalk": (255, 255, 255)}


def shapes_at(xml_path, xml_frame):
    root = ET.parse(xml_path).getroot()
    for track in root.findall("track"):
        for node in track:
            if node.tag not in {"box", "polyline", "polygon"} or int(node.get("frame")) != xml_frame:
                continue
            if node.get("outside", "0") == "1":
                continue
            if node.tag == "box":
                pts = [(float(node.get("xtl")), float(node.get("ytl"))), (float(node.get("xbr")), float(node.get("ybr")))]
            else:
                pts = [tuple(map(float, p.split(","))) for p in node.get("points").split(";")]
            attrs = {a.get("name"): (a.text or "") for a in node.findall("attribute")}
            yield track.get("id"), track.get("label"), node.tag, pts, node.get("occluded") == "1", attrs


def render(xml_path, frames_dir, jpg_no, out, crop=None, scale=1.0):
    clip = Path(frames_dir).name
    candidates = sorted(Path(frames_dir).glob(f"*_{jpg_no:03d}.jpg"))
    if not candidates:
        raise SystemExit(f"Không thấy ảnh {jpg_no:03d} trong {frames_dir}")
    img = Image.open(candidates[0]).convert("RGB")
    draw = ImageDraw.Draw(img)
    for tid, label, kind, pts, occ, attrs in shapes_at(xml_path, jpg_no - 1):
        color = COLORS.get(label, (0, 255, 0))
        width = 2
        tag = f"{tid}:{label}{'*' if occ else ''}"
        if attrs.get("color"):
            tag += f" {attrs['color']}"
        if kind == "box":
            draw.rectangle([pts[0], pts[1]], outline=color, width=width)
            draw.text((pts[0][0], max(0, pts[0][1] - 11)), tag, fill=color)
        elif kind == "polygon":
            draw.line(pts + pts[:1], fill=color, width=width)
            draw.text(pts[0], tag, fill=color)
        else:
            draw.line(pts, fill=color, width=width)
            draw.text(pts[-1], tag, fill=color)
    if crop:
        img = img.crop(crop)
    if scale != 1.0:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    img.save(out)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("xml")
    p.add_argument("frames_dir")
    p.add_argument("jpg", type=int, help="Số JPG 1–20")
    p.add_argument("out")
    p.add_argument("--crop", help="x0,y0,x1,y1 theo pixel ảnh gốc")
    p.add_argument("--scale", type=float, default=1.0)
    a = p.parse_args()
    crop = tuple(int(v) for v in a.crop.split(",")) if a.crop else None
    print(render(a.xml, a.frames_dir, a.jpg, a.out, crop, a.scale))


if __name__ == "__main__":
    main()
