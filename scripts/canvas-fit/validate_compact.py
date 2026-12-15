# -*- coding: utf-8 -*-
"""dry-run 全库收紧后校验：JSON 合法、文本不溢出、非分组节点不重叠、子节点留在组内。"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F
import compact as C

problems = []
files = []
for dp, dns, fns in os.walk(F.ROOT):
    dns[:] = [x for x in dns if x not in F.SKIP_DIRS]
    for fn in fns:
        if fn.endswith(".canvas"):
            files.append(os.path.join(dp, fn))

for p in files:
    try:
        d, stats = C.compact(p, {"clip": []})
    except Exception as e:
        problems.append((os.path.relpath(p, F.ROOT), "EXC %s" % e))
        continue
    nodes = d["nodes"]
    groups = [n for n in nodes if n.get("type") == "group"]
    cont = [n for n in nodes if n.get("type") != "group"]
    # 文本溢出
    for n in cont:
        if n.get("type") == "text" and n.get("text"):
            need, _ = F.node_height(n["text"], n["width"])
            if n["height"] < need - 2:
                problems.append((os.path.relpath(p, F.ROOT), "CLIP %s need=%d h=%d" % (n["id"], need, n["height"])))
    # 两两重叠（非分组）
    for i, a in enumerate(cont):
        for b in cont[i + 1:]:
            ox = min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"])
            if ox > 12 and oy > 12:
                problems.append((os.path.relpath(p, F.ROOT), "OVERLAP %s/%s ox=%d oy=%d" % (a["id"], b["id"], ox, oy)))
    # 子节点应留在所属组内（按原始归属已由 compact 处理，这里检查收紧后）
    for g in groups:
        for n in cont:
            cx = n["x"] + n["width"] / 2; cy = n["y"] + n["height"] / 2
            if g["x"] - 2 <= cx <= g["x"] + g["width"] + 2 and g["y"] - 2 <= cy <= g["y"] + g["height"] + 2:
                if n["x"] < g["x"] - 4 or n["x"] + n["width"] > g["x"] + g["width"] + 4:
                    problems.append((os.path.relpath(p, F.ROOT), "GROUP-EDGE %s outside %s" % (n["id"], g["id"])))

print("画布:", len(files), " 问题:", len(problems))
for x in problems[:40]:
    print(" ", x)
