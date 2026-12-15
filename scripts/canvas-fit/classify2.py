# -*- coding: utf-8 -*-
"""按拓扑与几何给画布分类：chain 链式 / star 星型 / tree 分层树 / grid 网格。"""
import os, json, glob, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F

buckets = {"chain": [], "star": [], "tree": [], "grid": []}

for p in sorted(glob.glob(F.ROOT + r"\**\*.canvas", recursive=True)):
    if any(s in p for s in F.SKIP_DIRS):
        continue
    d = json.load(open(p, encoding="utf-8"))
    nodes = [n for n in d["nodes"] if n.get("type") != "group"]
    edges = d.get("edges", [])
    if not nodes:
        continue
    children = {}
    indeg = {}
    for e in edges:
        children.setdefault(e["fromNode"], []).append(e["toNode"])
        indeg[e["toNode"]] = indeg.get(e["toNode"], 0) + 1
    outdeg = [len(v) for v in children.values()]
    xs = sorted(n["x"] + n["width"] / 2 for n in nodes)
    cols = 1
    for a, b in zip(xs, xs[1:]):
        if b - a > 120:
            cols += 1
    ys = sorted(n["y"] for n in nodes)
    rows = 1
    for a, b in zip(ys, ys[1:]):
        if b - a > 28:
            rows += 1

    if edges and max(outdeg, default=0) <= 1:
        kind = "chain"
    elif len(children) == 1:
        kind = "star"
    elif cols >= 2 and rows >= 2:
        kind = "grid"
    else:
        kind = "tree"
    buckets[kind].append((os.path.relpath(p, F.ROOT), len(nodes), len(edges), cols, rows))

for k, v in buckets.items():
    print("=== %s: %d" % (k, len(v)))
    for r in v[:8]:
        print("   n=%2d e=%2d cols=%d rows=%d %s" % (r[1], r[2], r[3], r[4], r[0]))
