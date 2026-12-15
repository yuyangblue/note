# -*- coding: utf-8 -*-
"""把单栏链式画布重画为左→右树状导图。
- 根节点（章节标题）在左，垂直居中；分组横幅在中列；细节卡右列。
- 重建连线：根→横幅→细节；去掉原来的线性串接边。
- 卡片宽度按列统一，高度按新宽度重算；文件图片节点保留原几何，置底部。
用法: python redraw.py [--apply] 关键词...
"""
import os, sys, json, glob, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F

ROOT_W = 360
BAN_W = 400
DET_W = 430
COL_GAP = 60
GROUP_GAP = 28
DET_GAP = 18
APPLY = "--apply" in sys.argv[1:]
KW = [a for a in sys.argv[1:] if not a.startswith("--")]


def measure(n, w):
    if n.get("type") == "text" and n.get("text"):
        need, _ = F.node_height(n["text"], w)
        return max(need + 12, 70)
    return n.get("height", 100)


def redraw(path):
    d = json.load(open(path, encoding="utf-8"))
    nodes = d["nodes"]
    text = [n for n in nodes if n.get("type") == "text"]
    files = [n for n in nodes if n.get("type") == "file"]
    groups = [n for n in nodes if n.get("type") == "group"]
    if not text:
        return d, []

    # 含分组背景框的画布保留原结构，不重画
    if any(n.get("type") == "group" for n in nodes):
        return d, []

    minx = min(n["x"] for n in text)
    maxr = max(n["x"] + n["width"] for n in text)
    total_w = max(maxr - minx, 1)

    # 非单栏（已有多列网格）保持原样，不重画
    centers = sorted(n["x"] + n["width"] / 2 for n in text)
    cols = 1 + sum(1 for a, b in zip(centers, centers[1:]) if b - a > 120)
    if cols >= 2:
        return d, []

    order = sorted(text, key=lambda n: (n["y"], n["x"]))
    root = order[0]
    banners = [n for n in order[1:] if n["width"] >= total_w * 0.8 and n["height"] <= 84]
    banner_set = set(id(b) for b in banners)

    # 分组：横幅与其后的细节卡
    groups = []
    cur = None
    for n in order:
        if n is root:
            continue
        if id(n) in banner_set:
            cur = {"banner": n, "details": []}
            groups.append(cur)
        else:
            if cur is None:
                cur = {"banner": None, "details": []}
                groups.append(cur)
            cur["details"].append(n)

    # 计算各组高度
    layout = []
    total_h = 0
    for g in groups:
        det_h = sum(measure(x, DET_W) for x in g["details"]) + DET_GAP * max(0, len(g["details"]) - 1)
        ban_h = measure(g["banner"], BAN_W) if g["banner"] else 0
        gh = max(ban_h, det_h)
        layout.append((g, gh))
        total_h += gh + GROUP_GAP
    total_h -= GROUP_GAP

    root_h = measure(root, ROOT_W)
    total_h = max(total_h, root_h)

    # 摆放
    x_root = 0
    x_ban = ROOT_W + COL_GAP
    x_det = x_ban + BAN_W + COL_GAP
    cursor = 0
    new_edges = []
    for g, gh in layout:
        if g["banner"]:
            g["banner"]["x"] = x_ban
            g["banner"]["y"] = cursor
            g["banner"]["width"] = BAN_W
            g["banner"]["height"] = measure(g["banner"], BAN_W)
            new_edges.append((root["id"], g["banner"]["id"], "right", "left"))
        dc = cursor
        for x in g["details"]:
            x["x"] = x_det
            x["y"] = dc
            x["width"] = DET_W
            x["height"] = measure(x, DET_W)
            parent = g["banner"] if g["banner"] else root
            new_edges.append((parent["id"], x["id"], "right", "left"))
            dc += x["height"] + DET_GAP
        cursor += gh + GROUP_GAP

    root["x"] = x_root
    root["y"] = (total_h - root_h) / 2
    root["width"] = ROOT_W
    root["height"] = root_h

    # 文件节点置底部，保留几何
    fy = total_h + GROUP_GAP
    for f in files:
        f["y"] = fy
        fy += f["height"] + GROUP_GAP

    # 配色：根/横幅蓝，细节中性
    root["color"] = "5"
    for g, _ in layout:
        if g["banner"]:
            g["banner"]["color"] = "5"
        for x in g["details"]:
            x["color"] = "1"

    # 重建边
    d["edges"] = [
        {"id": "e%012d" % i, "fromNode": a, "fromSide": fs, "toNode": b, "toSide": ts, "toEnd": "none"}
        for i, (a, b, fs, ts) in enumerate(new_edges)
    ]
    return d, layout


def main():
    files = []
    for dp, dns, fns in os.walk(F.ROOT):
        dns[:] = [x for x in dns if x not in F.SKIP_DIRS]
        for fn in fns:
            if fn.endswith(".canvas"):
                files.append(os.path.join(dp, fn))
    targets = []
    for p in files:
        if not KW or any(k in os.path.basename(p) for k in KW):
            targets.append(p)
    changed = 0
    for p in sorted(targets):
        try:
            d, layout = redraw(p)
        except Exception as e:
            print("ERROR", os.path.relpath(p, F.ROOT), e)
            continue
        changed += 1
        if APPLY:
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
                f.write("\n")
    print("处理:", changed, "APPLIED" if APPLY else "DRY-RUN")


if __name__ == "__main__":
    main()
