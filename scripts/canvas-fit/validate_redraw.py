# -*- coding: utf-8 -*-
"""全库 dry-run 重画：统计重画/跳过，校验重叠与裁切。"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F
import redraw as R

redrawn, skipped, problems = 0, 0, []
for p in sorted(glob.glob(F.ROOT + r"\**\*.canvas", recursive=True)):
    if any(s in p for s in F.SKIP_DIRS):
        continue
    d0 = json.load(open(p, encoding="utf-8"))
    d1, layout = R.redraw(p)
    if not layout:
        skipped += 1
        continue
    redrawn += 1
    cont = [n for n in d1["nodes"] if n.get("type") != "group"]
    for n in cont:
        if n.get("type") == "text" and n.get("text"):
            need, _ = F.node_height(n["text"], n["width"])
            if n["height"] < need - 2:
                problems.append((os.path.relpath(p, F.ROOT), "CLIP", need, n["height"]))
    for i, a in enumerate(cont):
        for b in cont[i + 1:]:
            ox = min(a["x"]+a["width"], b["x"]+b["width"]) - max(a["x"], b["x"])
            oy = min(a["y"]+a["height"], b["y"]+b["height"]) - max(a["y"], b["y"])
            if ox > 12 and oy > 12:
                problems.append((os.path.relpath(p, F.ROOT), "OVERLAP", ox, oy))

print("重画:", redrawn, " 跳过:", skipped, " 问题:", len(problems))
for x in problems[:30]:
    print(" ", x)
