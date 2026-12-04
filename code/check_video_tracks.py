"""Sàng lọc dấu hiệu QCV-21 đến QCV-24 trong XML CVAT for video 1.1."""

import argparse
import csv
from pathlib import Path
import sys

from measure_agreement import line_distance, match_shapes, read_export


def boundary(shape):
    return shape.points + shape.points[:1] if shape.kind == "polygon" else shape.points


def inspect(path):
    frames = read_export(path)
    for frame in sorted(frames):
        current = {shape.track: shape for shape in frames[frame]}
        following = {shape.track: shape for shape in frames.get(frame + 1, ())}
        after = {shape.track: shape for shape in frames.get(frame + 2, ())}
        if frame + 1 in frames:
            exiting = [shape for track, shape in current.items() if track not in following]
            entering = [shape for track, shape in following.items() if track not in current]
            for left, right, _ in match_shapes(exiting, entering, 0.5):
                yield "QCV-21", frame, frame + 1, f"{left.track}/{right.track}", left.label, "Hai track khác ID khớp hình ở hai frame kề."
        for track, left in current.items():
            middle = following.get(track)
            right = after.get(track)
            if middle is None:
                if right is not None:
                    yield "QCV-24", frame, frame + 2, track, left.label, "Track vắng đúng một frame rồi hiện lại."
                continue
            if left.kind in {"polyline", "polygon"} and left.kind == middle.kind:
                distance = line_distance(boundary(left), boundary(middle))
                if distance > 10:
                    yield "QCV-23", frame, frame + 1, track, left.label, f"Độ lệch biên trung bình hai chiều {distance:.2f} px. Cần đối chiếu chuyển động trong ảnh."
            if right is not None:
                for key, first in sorted(left.attrs.items()):
                    second, third = middle.attrs.get(key), right.attrs.get(key)
                    if first and second and first == third and first != second:
                        yield "QCV-22", frame, frame + 2, track, left.label, f"{key}: {first} → {second} → {third}."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Thư mục chứa các XML xuất theo clip.")
    args = parser.parse_args()
    exports = sorted(args.folder.glob("*.xml"))
    if not exports:
        parser.error("Không có XML trong thư mục đã chọn.")

    writer = csv.writer(sys.stdout)
    writer.writerow(("file", "qc_code", "xml_start", "xml_end", "track_id", "label", "evidence"))
    for path in exports:
        for row in inspect(path):
            writer.writerow((path.name, *row))


if __name__ == "__main__":
    main()

