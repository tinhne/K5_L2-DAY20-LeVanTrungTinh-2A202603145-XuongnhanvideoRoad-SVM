"""Báo cáo đồng thuận v0 -> v1 cho hai overlap clip (c01, c05) trên 40 frame.

Dùng lại read_export / match_shapes / compare / kappa / line_distance của measure_agreement.py.
Chạy từ thư mục gốc lab (D):
  python3 code/measure_report.py --csv iaa_metrics.csv --json iaa_metrics.json
  python3 code/measure_report.py --selftest 0 15 36     (kiểm tay: số 0-19 = c01, 20-39 = c05)
"""

import argparse
import csv
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_agreement import compare, kappa, line_distance, match_shapes, read_export  # noqa: E402

EXPORT = Path("cvat_export")
CLIPS = ("c01", "c05")
OFFSET = 100  # c05 được dời 100 frame để gộp 40 frame mà không nối track giữa hai clip
IOU = 0.5
LANE_PX = 5


def paths(clip):
    return {
        ("v0", "ann1"): EXPORT / f"teamA_{clip}_ann1.xml",
        ("v0", "ann2"): EXPORT / f"teamA_{clip}_ann2.xml",
        ("v1", "ann1"): EXPORT / "round2" / f"teamA_{clip}_ann1_r2.xml",
        ("v1", "ann2"): EXPORT / "round2" / f"teamA_{clip}_ann2_r2.xml",
        ("gold", "gold"): EXPORT / f"teamA_{clip}_gold.xml",
    }


def read_occ(path):
    """read_export + cờ occluded coi như thuộc tính 'occluded' (read_export chỉ đọc <attribute>)."""
    frames = read_export(path)
    root = ET.parse(path).getroot()
    occ = defaultdict(list)
    for track in root.findall("track"):
        for node in sorted(track, key=lambda n: int(n.get("frame", "-1"))):
            if node.get("outside", "0") != "1":
                occ[int(node.get("frame"))].append(node.get("occluded", "0"))
    for f, shapes in frames.items():
        assert len(shapes) == len(occ[f]), (path, f)
        for s, o in zip(shapes, occ[f]):
            s.attrs["occluded"] = o
    return frames


def raw_changes(path):
    """Số lần thuộc tính (kể cả occluded) của một track đổi giữa hai frame liền nhau, đếm thô trong XML."""
    root = ET.parse(path).getroot()
    total, by = 0, Counter()
    for track in root.findall("track"):
        prev = None
        for node in sorted(track, key=lambda n: int(n.get("frame", "-1"))):
            if node.get("outside", "0") == "1":
                prev = None
                continue
            cur = {a.get("name"): (a.text or "").strip() for a in node.findall("attribute")}
            cur["occluded"] = node.get("occluded", "0")
            f = int(node.get("frame"))
            if prev is not None and prev[0] == f - 1:
                for k in cur.keys() & prev[1].keys():
                    if cur[k] != prev[1][k]:
                        total += 1
                        by[f"{track.get('label')}.{k}"] += 1
            prev = (f, cur)
    return total, dict(by)


def merge(d1, d2):
    out = defaultdict(list)
    for f, s in d1.items():
        out[f] = list(s)
    for f, s in d2.items():
        out[f + OFFSET] = list(s)
    return out


FR = {"c01": list(range(20)), "c05": list(range(20)), "40 frame": list(range(20)) + [f + OFFSET for f in range(20)]}


def load_all():
    data = {}
    for clip in CLIPS:
        for key, p in paths(clip).items():
            data[(clip,) + key] = read_occ(p)
    for key in paths("c01"):
        data[("40 frame",) + key] = merge(data[("c01",) + key], data[("c05",) + key])
    return data


def attr_pairs(a, b, sel):
    pairs, miss = defaultdict(list), Counter()
    for f in sel:
        for x, y, _ in match_shapes(a[f], b[f], IOU):
            for k in x.attrs.keys() | y.attrs.keys():
                if x.attrs.get(k) and y.attrs.get(k):
                    pairs[x.label, k].append((x.attrs[k], y.attrs[k]))
                else:
                    miss[x.label, k] += 1
    return pairs, miss


def lane_by_position(a, b, sel):
    dev = []
    for f in sel:
        la = {s.attrs.get("position"): s for s in a[f] if s.label == "lane"}
        lb = {s.attrs.get("position"): s for s in b[f] if s.label == "lane"}
        for pos in la.keys() & lb.keys():
            dev.append((pos, f, line_distance(la[pos].points, lb[pos].points)))
    return dev


def micro(classes):
    a = sum(c["a"] for c in classes.values())
    b = sum(c["b"] for c in classes.values())
    m = sum(c["matched"] for c in classes.values())
    return {"a": a, "b": b, "matched": m, "precision": m / a if a else None,
            "recall": m / b if b else None, "f1": 2 * m / (a + b) if a + b else None}


def agreement(data, scope, version):
    a, b = data[(scope, version, "ann1")], data[(scope, version, "ann2")]
    sel = FR[scope]
    res = compare(a, b, sel, IOU, False)
    pairs, miss = attr_pairs(a, b, sel)
    kap = {}
    for (label, k), pl in sorted(pairs.items()):
        n = len(pl)
        raw = sum(x == y for x, y in pl) / n
        kv = kappa(pl)
        kap[f"{label}.{k}"] = {"pairs": n, "missing": miss[label, k], "raw_agreement": raw, "kappa": kv,
                                "values": sorted({v for pr in pl for v in pr}),
                                "kappa_note": None if kv is not None else "không xác định vì chỉ một giá trị"}
    dev = lane_by_position(a, b, sel)
    per_frame = {}
    for f in sel:
        c = compare(a, b, [f], IOU, False)["classes"]
        per_frame[f] = micro(c)["f1"]
    lane = {"pairs_by_position": len(dev),
            "mean_px": sum(d for _, _, d in dev) / len(dev) if dev else None,
            "mean_px_by_position": {p: sum(d for q, _, d in dev if q == p) / sum(1 for q, _, _ in dev if q == p)
                                     for p in sorted({q for q, _, _ in dev})},
            "within_5px": sum(d <= LANE_PX for _, _, d in dev), "threshold_px": LANE_PX,
            "mean_px_gate_matched_pairs": res["lane_deviation_px"]["mean"],
            "gate_matched_pairs": res["lane_deviation_px"]["matched_pairs"]}
    return {"classes": res["classes"], "micro": micro(res["classes"]), "kappa": kap, "lane": lane,
            "id_switch": res["id_switch"], "per_frame_micro_f1": per_frame}


def quality(data, scope, version, who):
    obs, gold = data[(scope, version, who)], data[(scope, "gold", "gold")]
    sel = FR[scope]
    res = compare(obs, gold, sel, IOU, True)
    return {"classes": res["classes"], "micro": micro(res["classes"]), "id_switch": res["id_switch"],
            "flicker_vs_gold": res["flicker_a"]}


def raw_flicker(scope, version, who):
    if scope == "40 frame":
        t = [raw_changes(paths(c)[(version, who)]) for c in CLIPS]
        by = Counter()
        for _, d in t:
            by.update(d)
        return {"total": sum(x for x, _ in t), "by_attribute": dict(by)}
    t, by = raw_changes(paths(scope)[(version, who)])
    return {"total": t, "by_attribute": by}


def build():
    data = load_all()
    out = {"method": {"iou_min": IOU, "lane_gate_px": LANE_PX, "frames": "c01 0-19, c05 0-19",
                      "occluded": "tính như một thuộc tính (kappa, flicker, đổi thô)",
                      "flicker": "annotator (a) đổi thuộc tính giữa hai frame liền nhau, hai shape khớp gold ở cả hai frame, gold không đổi"},
           "agreement": {}, "quality_vs_gold": {}, "raw_attr_changes": {}}
    for scope in FR:
        for v in ("v0", "v1"):
            out["agreement"][f"{scope}|{v}"] = agreement(data, scope, v)
            for who in ("ann1", "ann2"):
                out["quality_vs_gold"][f"{scope}|{v}|{who}"] = quality(data, scope, v, who)
                out["raw_attr_changes"][f"{scope}|{v}|{who}"] = raw_flicker(scope, v, who)
        out["raw_attr_changes"][f"{scope}|gold"] = raw_flicker(scope, "gold", "gold")
    return out


def fmt(x, nd=3):
    return "" if x is None else f"{x:.{nd}f}"


def rows(out):
    r = []
    for key, v in out["agreement"].items():
        scope, ver = key.split("|")
        for c, d in v["classes"].items():
            for m in ("a", "b", "matched", "precision", "recall", "f1"):
                r.append(("agreement", scope, ver, "ann1-vs-ann2", c, m, d[m]))
        for m, val in v["micro"].items():
            r.append(("agreement", scope, ver, "ann1-vs-ann2", "micro", m, val))
        for a, d in v["kappa"].items():
            for m in ("pairs", "missing", "raw_agreement", "kappa", "kappa_note"):
                r.append(("agreement", scope, ver, "ann1-vs-ann2", a, m, d[m]))
        for m, val in v["lane"].items():
            if not isinstance(val, dict):
                r.append(("agreement", scope, ver, "ann1-vs-ann2", "lane", m, val))
        r.append(("agreement", scope, ver, "ann1-vs-ann2", "id_switch", "ann1_rel_ann2", v["id_switch"]["a_relative_to_b"]))
        r.append(("agreement", scope, ver, "ann1-vs-ann2", "id_switch", "ann2_rel_ann1", v["id_switch"]["b_relative_to_a"]))
    for key, v in out["quality_vs_gold"].items():
        scope, ver, who = key.split("|")
        for c, d in v["classes"].items():
            for m in ("a", "b", "matched", "precision", "recall", "f1"):
                r.append(("quality_vs_gold", scope, ver, who, c, m, d[m]))
        for m, val in v["micro"].items():
            r.append(("quality_vs_gold", scope, ver, who, "micro", m, val))
        fl = v["flicker_vs_gold"]
        r.append(("flicker", scope, ver, who, "vs_gold", "confirmed", fl["confirmed_count"]))
        r.append(("flicker", scope, ver, who, "vs_gold", "transitions_checked", fl["stable_reference_transitions_checked"]))
        r.append(("flicker", scope, ver, who, "raw_xml_changes", "total", out["raw_attr_changes"][key]["total"]))
    return r


def md_tables(out):
    A, Q = out["agreement"], out["quality_vs_gold"]
    L = []
    L.append("### Bảng 1. Đồng thuận ann1 so với ann2 (micro F1 và các chỉ số, 40 frame)\n")
    L.append("| Phạm vi | Chỉ số | v0 | v1 |\n| --- | --- | --- | --- |")
    for s in FR:
        a0, a1 = A[f"{s}|v0"], A[f"{s}|v1"]
        L.append(f"| {s} | micro F1 | {fmt(a0['micro']['f1'])} | {fmt(a1['micro']['f1'])} |")
        L.append(f"| {s} | cặp khớp / nhãn ann1 / nhãn ann2 | {a0['micro']['matched']} / {a0['micro']['a']} / {a0['micro']['b']} | {a1['micro']['matched']} / {a1['micro']['a']} / {a1['micro']['b']} |")
        L.append(f"| {s} | precision / recall (ann1 làm quan sát) | {fmt(a0['micro']['precision'])} / {fmt(a0['micro']['recall'])} | {fmt(a1['micro']['precision'])} / {fmt(a1['micro']['recall'])} |")
        L.append(f"| {s} | ID switch (ann1 theo ann2 / ann2 theo ann1) | {a0['id_switch']['a_relative_to_b']} / {a0['id_switch']['b_relative_to_a']} | {a1['id_switch']['a_relative_to_b']} / {a1['id_switch']['b_relative_to_a']} |")
        L.append(f"| {s} | lệch vạch theo position, trung bình px (số cặp; ≤5 px) | {fmt(a0['lane']['mean_px'],2)} ({a0['lane']['pairs_by_position']}; {a0['lane']['within_5px']}) | {fmt(a1['lane']['mean_px'],2)} ({a1['lane']['pairs_by_position']}; {a1['lane']['within_5px']}) |")
    L.append("\n### Bảng 2. F1 theo lớp, ann1 so với ann2 (cặp khớp / ann1 / ann2)\n")
    L.append("| Phạm vi | Lớp | v0 | v1 |\n| --- | --- | --- | --- |")
    for s in FR:
        for c in sorted(set(A[f"{s}|v0"]["classes"]) | set(A[f"{s}|v1"]["classes"])):
            x = [A[f"{s}|{v}"]["classes"].get(c) for v in ("v0", "v1")]
            L.append(f"| {s} | {c} | " + " | ".join("" if d is None else f"{fmt(d['f1'])} ({d['matched']}/{d['a']}/{d['b']})" for d in x) + " |")
    L.append("\n### Bảng 3. Cohen's kappa theo thuộc tính, ann1 so với ann2 (40 frame; % khớp thô; số cặp)\n")
    L.append("| Thuộc tính | v0 kappa | v0 khớp thô | v0 cặp | v1 kappa | v1 khớp thô | v1 cặp |\n| --- | --- | --- | --- | --- | --- | --- |")
    keys = sorted(set(A["40 frame|v0"]["kappa"]) | set(A["40 frame|v1"]["kappa"]))
    for k in keys:
        cells = []
        for v in ("v0", "v1"):
            d = A[f"40 frame|{v}"]["kappa"].get(k)
            if d is None:
                cells += ["", "", ""]
            else:
                kv = fmt(d["kappa"]) if d["kappa"] is not None else "không xác định vì chỉ một giá trị"
                cells += [kv, f"{100*d['raw_agreement']:.1f}%", str(d["pairs"])]
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    L.append("\n### Bảng 4. F1 từng người so với team-gold (micro, 40 frame) và theo lớp\n")
    L.append("| Người | Lớp | v0 F1 (khớp/nhãn/gold) | v1 F1 (khớp/nhãn/gold) |\n| --- | --- | --- | --- |")
    for who in ("ann1", "ann2"):
        classes = sorted(set(Q[f"40 frame|v0|{who}"]["classes"]) | set(Q[f"40 frame|v1|{who}"]["classes"]))
        for c in classes + ["micro"]:
            cells = []
            for v in ("v0", "v1"):
                q = Q[f"40 frame|{v}|{who}"]
                d = q["micro"] if c == "micro" else q["classes"].get(c)
                cells.append("" if d is None else f"{fmt(d['f1'])} ({d['matched']}/{d['a']}/{d['b']})")
            L.append(f"| {who} | {c} | {cells[0]} | {cells[1]} |")
    L.append("\n### Bảng 5. Flicker so với team-gold, và số lần đổi thuộc tính thô trong XML (40 frame)\n")
    L.append("| Bản | v0 flicker (chuyển tiếp kiểm) | v0 đổi thô | v1 flicker (chuyển tiếp kiểm) | v1 đổi thô |\n| --- | --- | --- | --- | --- |")
    for who in ("ann1", "ann2"):
        cells = []
        for v in ("v0", "v1"):
            fl = Q[f"40 frame|{v}|{who}"]["flicker_vs_gold"]
            cells += [f"{fl['confirmed_count']} ({fl['stable_reference_transitions_checked']})", str(out["raw_attr_changes"][f"40 frame|{v}|{who}"]["total"])]
        L.append(f"| {who} | " + " | ".join(cells) + " |")
    L.append(f"| gold | | {out['raw_attr_changes']['40 frame|gold']['total']} | | |")
    return "\n".join(L) + "\n"


def lowest(out, n=3):
    items = []
    for s in CLIPS:
        for v in ("v0", "v1"):
            a = out["agreement"][f"{s}|{v}"]
            for c, d in a["classes"].items():
                items.append((d["f1"], f"{s}|{v}|lớp {c}", f"{d['matched']}/{d['a']}/{d['b']}"))
            for k, d in a["kappa"].items():
                if d["kappa"] is not None:
                    items.append((d["kappa"], f"{s}|{v}|kappa {k}", f"{d['pairs']} cặp"))
            for f, x in a["per_frame_micro_f1"].items():
                items.append((x, f"{s}|{v}|frame XML {f}", "micro F1 một frame"))
    return sorted(items)[:n * 4]


def selftest(frames):
    """Kiểm tay độc lập cho lớp box (IoU tự viết, tham lam theo IoU giảm dần) và đếm shape; so với match_shapes."""
    data = load_all()

    def iou(a, b):
        (ax1, ay1), (ax2, ay2) = a
        (bx1, by1), (bx2, by2) = b
        w = max(0, min(ax2, bx2) - max(ax1, bx1)); h = max(0, min(ay2, by2) - max(ay1, by1))
        i = w * h
        return i / ((ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - i)

    for g in frames:
        scope, f = ("c01", g) if g < 20 else ("c05", g - 20)
        for ver in ("v0", "v1"):
            a, b = data[(scope, ver, "ann1")][f], data[(scope, ver, "ann2")][f]
            for label in sorted({s.label for s in a + b}):
                xa = [s for s in a if s.label == label]; xb = [s for s in b if s.label == label]
                line = f"frame {scope}/{f} {ver} {label}: ann1={len(xa)} ann2={len(xb)}"
                if label in ("traffic_light", "traffic_sign"):
                    cand = sorted(((iou(p.points, q.points), i, j) for i, p in enumerate(xa) for j, q in enumerate(xb)), reverse=True)
                    ta, tb, m = set(), set(), 0
                    for v, i, j in cand:
                        if v >= IOU and i not in ta and j not in tb:
                            ta.add(i); tb.add(j); m += 1
                    lib = sum(1 for _ in match_shapes(xa, xb, IOU))
                    line += f" | tay: khớp={m} F1={2*m/(len(xa)+len(xb)):.3f} | thư viện: khớp={lib}"
                else:
                    lib = sum(1 for _ in match_shapes(xa, xb, IOU))
                    line += f" | thư viện: khớp={lib}"
                print(line)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv"); p.add_argument("--json"); p.add_argument("--md")
    p.add_argument("--selftest", type=int, nargs="+", help="frame 0-39 (0-19 c01, 20-39 c05)")
    args = p.parse_args()
    if args.selftest:
        return selftest(args.selftest)
    out = build()
    r = rows(out)
    if args.json:
        Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if args.md:
        Path(args.md).write_text(md_tables(out), encoding="utf-8")
    w = csv.writer(open(args.csv, "w", newline="", encoding="utf-8") if args.csv else sys.stdout)
    w.writerow(["section", "scope", "version", "who", "item", "metric", "value"])
    for row in r:
        w.writerow([("%.4f" % x if isinstance(x, float) else x) for x in row])


if __name__ == "__main__":
    main()
