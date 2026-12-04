"""Đo đồng thuận hai bản CVAT for video 1.1 của cùng một clip."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import itertools
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw


@dataclass(frozen=True)
class Shape:
    track: str
    label: str
    kind: str
    points: tuple
    attrs: dict


def normalize_attribute(name, value):
    value = (value or "").strip()
    if name == "edge_zone":
        return {"no": "false", "yes": "true"}.get(value.lower(), value.lower())
    return value



def read_export(path):
    root = ET.parse(path).getroot()
    if root.tag != "annotations" or root.findtext("version") != "1.1" or root.find("image") is not None:
        raise ValueError(f"{path}: cần XML CVAT for video 1.1.")
    frames = defaultdict(list)
    for track in root.findall("track"):
        attrs = {}
        for node in sorted(track, key=lambda item: int(item.get("frame", "-1"))):
            if node.tag not in {"box", "polyline", "polygon"}:
                raise ValueError(f"{path}: shape chưa hỗ trợ: {node.tag}.")
            attrs.update((attr.attrib["name"], normalize_attribute(attr.attrib["name"], attr.text)) for attr in node.findall("attribute"))
            if node.get("outside", "0") == "1":
                continue
            if node.tag == "box":
                x1, y1, x2, y2 = (float(node.attrib[key]) for key in ("xtl", "ytl", "xbr", "ybr"))
                if float(node.get("rotation", "0")) != 0 or x2 <= x1 or y2 <= y1:
                    raise ValueError(f"{path}: box xoay hoặc có kích thước không dương.")
                points = ((x1, y1), (x2, y2))
            else:
                points = tuple(tuple(map(float, pair.split(","))) for pair in node.attrib["points"].split(";"))
                if len(points) < (3 if node.tag == "polygon" else 2):
                    raise ValueError(f"{path}: {node.tag} thiếu điểm.")
            frames[int(node.attrib["frame"])].append(
                Shape(track.attrib["id"], track.attrib["label"], node.tag, points, attrs.copy())
            )
    return frames


def box_iou(a, b):
    (ax1, ay1), (ax2, ay2) = a
    (bx1, by1), (bx2, by2) = b
    overlap = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
    area = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1)
    return overlap / (area - overlap)


def polygon_iou(a, b):
    left = math.floor(min(x for x, _ in a + b))
    top = math.floor(min(y for _, y in a + b))
    right = math.ceil(max(x for x, _ in a + b))
    bottom = math.ceil(max(y for _, y in a + b))
    size = (right - left + 1, bottom - top + 1)
    masks = []
    for polygon in (a, b):
        mask = Image.new("1", size)
        ImageDraw.Draw(mask).polygon([(round(x - left), round(y - top)) for x, y in polygon], fill=1)
        masks.append(mask)
    overlap = ImageChops.logical_and(*masks).histogram()[-1]
    union = ImageChops.logical_or(*masks).histogram()[-1]
    return overlap / union


def line_distance(a, b):
    def distance_to_line(point, line):
        distances = []
        for start, end in zip(line, line[1:]):
            dx, dy = end[0] - start[0], end[1] - start[1]
            dx2, dy2 = point[0] - start[0], point[1] - start[1]
            length_sq = dx * dx + dy * dy
            position = (dx * dx2 + dy * dy2) / length_sq if length_sq else 0
            position = min(1, max(0, position))
            distances.append(math.hypot(dx2 - position * dx, dy2 - position * dy))
        return min(distances)

    def mean_sample_distance(source, target):
        distances = []
        for (x1, y1), (x2, y2) in zip(source, source[1:]):
            steps = max(1, math.ceil(math.hypot(x2 - x1, y2 - y1) / 5))
            for step in range(steps):
                fraction = (step + 0.5) / steps
                point = (x1 + fraction * (x2 - x1), y1 + fraction * (y2 - y1))
                distances.append(distance_to_line(point, target))
        return sum(distances) / len(distances)

    return (mean_sample_distance(a, b) + mean_sample_distance(b, a)) / 2


def match_shapes(observed, reference, iou_min):
    candidates = []
    for i, a in enumerate(observed):
        for j, b in enumerate(reference):
            if (a.label, a.kind) != (b.label, b.kind):
                continue
            if a.kind == "polyline":
                distances = line_distance(a.points, b.points)
                # A 5 px centerline tolerance provides the matching gate for shapes without area.
                if distances <= 5:
                    candidates.append((-distances, i, j, distances))
                continue
            iou = (box_iou if a.kind == "box" else polygon_iou)(a.points, b.points)
            if iou >= iou_min:
                candidates.append((iou, i, j, None))
    taken_a, taken_b = set(), set()
    for _, i, j, distance in sorted(candidates, key=lambda candidate: -candidate[0]):
        if i in taken_a or j in taken_b:
            continue
        taken_a.add(i)
        taken_b.add(j)
        yield observed[i], reference[j], distance


def kappa(pairs):
    count = len(pairs)
    if not count:
        return None
    a, b = map(Counter, zip(*pairs))
    expected = sum(a[value] * b[value] for value in a) / count ** 2
    if expected == 1:
        return None
    observed = sum(left == right for left, right in pairs) / count
    return (observed - expected) / (1 - expected)


def compare(observed, reference, selected, iou, verified_reference):
    by_label = defaultdict(Counter)
    attrs = defaultdict(list)
    missed_attrs = Counter()
    deviations = []
    match_frames = {}
    switches = Counter()
    flicker = Counter()
    verified_transitions = 0
    for frame in selected:
        for side, source in (("a", observed), ("b", reference)):
            for shape in source[frame]:
                by_label[shape.label][side] += 1
        current = list(match_shapes(observed[frame], reference[frame], iou))
        previous = match_frames.get(frame - 1, [])
        previous_a = {(a.label, a.track): (a, b) for a, b, _ in previous}
        previous_b = {(b.label, b.track): (a, b) for a, b, _ in previous}
        for a, b, distance in current:
            label = a.label
            by_label[label]["matched"] += 1
            if distance is not None:
                deviations.append(distance)
            for key in a.attrs.keys() | b.attrs.keys():
                if a.attrs.get(key) and b.attrs.get(key):
                    attrs[label, key].append((a.attrs[key], b.attrs[key]))
                else:
                    missed_attrs[label, key] += 1
            if (label, b.track) in previous_b:
                old_a, old_b = previous_b[label, b.track]
                if a.track != old_a.track:
                    switches["a_relative_to_b"] += 1
                elif verified_reference:
                    for key in a.attrs.keys() & b.attrs.keys() & old_a.attrs.keys() & old_b.attrs.keys():
                        if not all(item.attrs[key] for item in (a, b, old_a, old_b)):
                            continue
                        if b.attrs[key] == old_b.attrs[key]:
                            verified_transitions += 1
                            if a.attrs[key] != old_a.attrs[key]:
                                flicker[label, key] += 1
            if (label, a.track) in previous_a and previous_a[label, a.track][1].track != b.track:
                switches["b_relative_to_a"] += 1
        match_frames[frame] = current
    classes = {}
    for label, totals in sorted(by_label.items()):
        a, b, matched = (totals[key] for key in ("a", "b", "matched"))
        classes[label] = {
            "a": a, "b": b, "matched": matched,
            "precision": matched / a if a else None,
            "recall": matched / b if b else None,
            "f1": 2 * matched / (a + b),
        }
    return {
        "frames": selected,
        "classes": classes,
        "attribute_kappa": {
            f"{label}.{key}": {"pairs": len(attrs[label, key]), "missing": missed_attrs[label, key],
                              "kappa": kappa(attrs[label, key])}
            for label, key in sorted(attrs.keys() | missed_attrs.keys())
        },
        "lane_deviation_px": {"matched_pairs": len(deviations),
                              "mean": sum(deviations) / len(deviations) if deviations else None},
        "id_switch": {"a_relative_to_b": switches["a_relative_to_b"],
                      "b_relative_to_a": switches["b_relative_to_a"]},
        "flicker_a": {
            "confirmed_count": sum(flicker.values()) if verified_transitions else None,
            "stable_reference_transitions_checked": verified_transitions,
            "by_attribute": {f"{label}.{key}": count for (label, key), count in sorted(flicker.items())},
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotation_a", type=Path)
    parser.add_argument("annotation_b", type=Path)
    parser.add_argument("--frames", type=int, nargs="+", help="Chỉ số frame CVAT, mặc định 0–19.")
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--team-gold", action="store_true", help="B đã kiểm bằng video và là bản team-gold.")
    args = parser.parse_args()
    if not 0 < args.iou <= 1:
        parser.error("--iou phải lớn hơn 0 và không quá 1.")
    selected = sorted(set(args.frames or range(20)))
    if selected[0] < 0:
        parser.error("Chỉ số frame phải không âm.")
    try:
        observed = read_export(args.annotation_a)
        reference = read_export(args.annotation_b)
    except (OSError, ET.ParseError, ValueError, KeyError) as error:
        parser.error(str(error))
    result = compare(observed, reference, selected, args.iou, args.team_gold)
    result["method"] = {
        "area_iou_min": args.iou,
        "polyline_match_max_px": 5,
        "temporal_metrics_require_consecutive_frames": True,
        "flicker_requires_verified_team_gold": True,
        "geometry_observations": "explicit visible XML shapes",
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
