# -*- coding: utf-8 -*-
"""收紧画布：文本框高度按内容需求收缩，按原始行结构自上而下重排。
用法: python compact.py [--apply]
策略:
- 保留原始行归属；整行标题/配图节点作为分隔行，文件图片节点保持原几何。
- 组内按行打包；同带分组左右并排；组框自适应收缩。
- 仅自由导图（无整行节点、左右两列且不成对成行）按列打包并居中短列。
- x/width/边不变；文件节点几何不变。
"""
import json, os, sys, glob, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F

CUSHION = 12
MIN_H = 70
ROW_GAP = 20
COL_GAP = 20
GROUP_GAP = 28
PAD_TOP = 30
PAD_X = 22
PAD_BOT = 16
APPLY = "--apply" in sys.argv


def is_span(n, total_w):
    if n.get("type") == "file":
        return True
    return n["width"] >= total_w * 0.8


def cluster_x(nodes, tol=120):
    nodes = [n for n in nodes if not n.get("_span")]
    if not nodes:
        return []
    ns = sorted(nodes, key=lambda n: n["x"] + n["width"] / 2)
    cols = [[ns[0]]]
    for n in ns[1:]:
        c = n["x"] + n["width"] / 2
        if c - (cols[-1][-1]["x"] + cols[-1][-1]["width"] / 2) <= tol:
            cols[-1].append(n)
        else:
            cols.append([n])
    return cols


def cluster_rows(nodes, tol=28):
    if not nodes:
        return []
    ns = sorted(nodes, key=lambda n: n["y"])
    rows = [[ns[0]]]
    for n in ns[1:]:
        if n["y"] - rows[-1][0]["y"] <= tol:
            rows[-1].append(n)
        else:
            rows.append([n])
    for r in rows:
        r.sort(key=lambda n: n["x"])
    return rows


def target_height(n):
    if n.get("type") == "text" and n.get("text"):
        need, _ = F.node_height(n["text"], n["width"])
        return max(need + CUSHION, MIN_H)
    return n.get("height", 100)


def pack_mixed(nodes, top):
    """按原始行序自上而下打包；文件图片节点保持原高，文本整行节点收紧高度。"""
    rows = cluster_rows(nodes)
    cursor = top
    for r in rows:
        h = 0
        for n in r:
            h = max(h, target_height(n))
        for n in r:
            n["y"] = cursor
            if not (n.get("_span") and n.get("type") == "file"):
                n["height"] = target_height(n)
        cursor += h + ROW_GAP
    return cursor - ROW_GAP


def pack_columns(nodes, top):
    cols = cluster_x(nodes)
    if len(cols) <= 1:
        return pack_mixed(nodes, top)
    col_bottom = []
    for c in cols:
        cur = top
        for n in sorted(c, key=lambda x: x["y"]):
            h = target_height(n)
            n["height"] = h
            n["y"] = cur
            cur += h + COL_GAP
        col_bottom.append(cur - COL_GAP)
    bottom = max(col_bottom)
    for c, b in zip(cols, col_bottom):
        if b < bottom - 20:
            shift = (bottom - b) / 2
            for n in c:
                n["y"] += shift
    return bottom


def assign_groups(content, groups):
    inside = {g["id"]: [] for g in groups}
    outside = []
    for n in content:
        cx = n["x"] + n["width"] / 2
        cy = n["y"] + n["height"] / 2
        hit = None
        for g in groups:
            if g["x"] - 2 <= cx <= g["x"] + g["width"] + 2 and g["y"] - 2 <= cy <= g["y"] + g["height"] + 2:
                hit = g["id"]
                break
        if hit:
            inside[hit].append(n)
        else:
            outside.append(n)
    return inside, outside


def compact(path, stats):
    d = json.load(open(path, encoding="utf-8"))
    raw = d.get("nodes", [])
    groups = [dict(n) for n in raw if n.get("type") == "group"]
    content = [n for n in raw if n.get("type") != "group"]
    max_w = max((n["width"] for n in content), default=800)
    minx = min((n["x"] for n in content), default=0)
    maxr = max((n["x"] + n["width"] for n in content), default=800)
    total_w = max(maxr - minx, max_w)
    for n in content:
        n["_span"] = is_span(n, total_w)
    inside, outside = assign_groups(content, groups)

    # ---- 分组区域：按原始 y 分带，同带并排，逐带向下打包 ----
    groups.sort(key=lambda g: g["y"])
    bands = []
    for g in groups:
        if bands and abs(g["y"] - bands[-1][0]["y"]) <= 40:
            bands[-1].append(g)
        else:
            bands.append([g])
    gy = min((g["y"] for g in groups), default=0)
    for band in bands:
        band_bottom = gy
        for g in band:
            kids = inside[g["id"]]
            if not kids:
                continue
            pack_mixed(kids, gy + PAD_TOP)
            minx = min(n["x"] for n in kids)
            maxr = max(n["x"] + n["width"] for n in kids)
            maxbot = max(n["y"] + n["height"] for n in kids)
            g["x"] = minx - PAD_X
            g["width"] = maxr - g["x"] + PAD_X
            g["y"] = gy
            g["height"] = maxbot - gy + PAD_BOT
            band_bottom = max(band_bottom, g["y"] + g["height"])
        gy = band_bottom + GROUP_GAP

    # ---- 组外区域 ----
    if outside:
        if groups:
            header = [n for n in outside if n["y"] < min(g["y"] for g in groups) - 40]
            body = [n for n in outside if n not in header]
        else:
            header, body = outside, []
        if header:
            pack_mixed(header, min(n["y"] for n in header))
        if body:
            free = (not any(n.get("_span") for n in body) and
                    len(cluster_x(body)) == 2 and
                    not any(len(r) >= 2 for r in cluster_rows(body)))
            btop = gy if groups else min(n["y"] for n in body)
            if free:
                pack_columns(body, btop)
            else:
                pack_mixed(body, btop)

    # 校验溢出
    for n in content:
        if n.get("type") != "text":
            continue
        need, _ = F.node_height(n["text"], n["width"])
        if n["height"] < need - 2:
            stats["clip"].append((os.path.relpath(path, F.ROOT), n["id"], need, n["height"]))

    byid = {n["id"]: n for n in raw}
    for n in content:
        n.pop("_span", None)
        byid[n["id"]].update({"y": n["y"], "height": n["height"]})
    for g in groups:
        byid[g["id"]].update({"x": g["x"], "y": g["y"], "width": g["width"], "height": g["height"]})
    return d, stats


def main():
    files = []
    for dp, dns, fns in os.walk(F.ROOT):
        dns[:] = [x for x in dns if x not in F.SKIP_DIRS]
        for fn in fns:
            if fn.endswith(".canvas"):
                files.append(os.path.join(dp, fn))
    files.sort()
    stats = {"clip": []}
    for p in files:
        try:
            d, stats = compact(p, stats)
        except Exception as e:
            print("ERROR", os.path.relpath(p, F.ROOT), e)
            continue
        if APPLY:
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
                f.write("\n")
    print("处理画布:", len(files), " 疑似裁切:", len(stats["clip"]))
    for c in stats["clip"][:20]:
        print("  CLIP", c)
    print("APPLIED" if APPLY else "DRY-RUN")


if __name__ == "__main__":
    main()
