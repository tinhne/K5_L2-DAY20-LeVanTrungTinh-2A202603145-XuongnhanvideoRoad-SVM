"""Chạy YOLOv5n COCO (ONNX) trên một clip Day 20, xuất kết quả rà soát JSON."""

import argparse
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image


LABELS = {9: "traffic_light", 11: "traffic_sign"}


def iou(first, second):
    left, top = np.maximum(first[:2], second[:2])
    right, bottom = np.minimum(first[2:], second[2:])
    intersection = max(0, right - left) * max(0, bottom - top)
    area_first = np.prod(first[2:] - first[:2])
    area_second = np.prod(second[2:] - second[:2])
    return intersection / max(1e-9, area_first + area_second - intersection)


def predict(session, path, confidence):
    with Image.open(path) as original:
        width, height = original.size
        ratio = min(640 / width, 640 / height)
        resized = original.convert("RGB").resize(
            (round(width * ratio), round(height * ratio)), Image.Resampling.BILINEAR
        )
        offset = ((640 - resized.width) // 2, (640 - resized.height) // 2)
        padded = Image.new("RGB", (640, 640), (114, 114, 114))
        padded.paste(resized, offset)

    tensor = np.ascontiguousarray(np.asarray(padded, dtype=np.float32).transpose(2, 0, 1)[None] / 255)
    model_input = session.get_inputs()[0]
    if model_input.type == "tensor(float16)":
        tensor = tensor.astype(np.float16)
    predictions = session.run(None, {model_input.name: tensor})[0][0].astype(np.float32)
    if predictions.shape[1] != 85:
        raise ValueError("Cần model YOLOv5n COCO ONNX với đầu ra 85 giá trị mỗi hộp.")
    classes = np.argmax(predictions[:, 5:], axis=1)
    scores = predictions[:, 4] * predictions[np.arange(len(predictions)), classes + 5]
    candidate_indices = np.flatnonzero((scores >= confidence) & np.isin(classes, list(LABELS)))
    selected = []
    for index in sorted(candidate_indices, key=lambda candidate: scores[candidate], reverse=True):
        center_x, center_y, box_width, box_height = predictions[index, :4]
        corners = np.array([
            center_x - box_width / 2, center_y - box_height / 2,
            center_x + box_width / 2, center_y + box_height / 2,
        ])
        corners = (corners - np.tile(offset, 2)) / ratio
        corners = np.clip(corners, 0, [width, height, width, height])
        label = LABELS[classes[index]]
        if np.any(corners[2:] <= corners[:2]):
            continue
        if any(label == kept_label and iou(corners, kept_box) >= 0.45
               for kept_label, kept_box, _ in selected):
            continue
        selected.append((label, corners, float(scores[index])))
    return selected


def run(weights, frames, confidence):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(weights), sess_options=options, providers=["CPUExecutionProvider"])
    images = sorted(frames.glob("*.jpg"))
    if len(images) != 20:
        raise ValueError(f"Cần đúng 20 ảnh JPG, tìm thấy {len(images)}.")
    tracks = []
    results = []
    for frame_number, path in enumerate(images, start=1):
        detections = []
        used = set()
        for label, box, score in predict(session, path, confidence):
            matches = [
                (iou(box, last_box), track_id)
                for track_id, (last_label, last_box, last_frame) in enumerate(tracks)
                if last_label == label and last_frame == frame_number - 1 and track_id not in used
            ]
            overlap, track_id = max(matches, default=(0, -1))
            if overlap < 0.30:
                track_id = len(tracks)
                tracks.append((label, box, frame_number))
            else:
                tracks[track_id] = (label, box, frame_number)
            used.add(track_id)
            detections.append({
                "track": track_id + 1,
                "label": label,
                "xyxy": [round(float(value), 2) for value in box],
                "score": round(score, 4),
            })
        results.append({"frame": frame_number, "file": path.name, "detections": detections})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("frames", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--confidence", type=float, default=0.25)
    args = parser.parse_args()
    if not 0 < args.confidence <= 1:
        parser.error("--confidence phải lớn hơn 0 và không quá 1.")
    results = run(args.weights, args.frames, args.confidence)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
