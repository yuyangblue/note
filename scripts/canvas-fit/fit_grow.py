# -*- coding: utf-8 -*-
"""最小侵入适配：只增高确实放不下的文本框，并把同列下方节点顺势下推。
不收缩、不重排 x、不动 group、不改边。用法 --apply。"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F

APPLY = "--apply" in sys.argv
THRESH = 6
GAP_MIN = 10

changed_files = []
tot_grow = tot_push = 0
for p in glob.glob(os.path.join(F.ROOT, "**", "*.canvas"), recursive=True):
    if any(s in p for s in ("\\docs\\", "\\.trash\\", "site_check_release", "\\.workbuddy\\", "\\.git\\")):
        continue
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print("BAD", p, e); continue
    nodes = d.get("nodes", [])
    movable = [n for n in nodes if n.get("type") != "group"]
    grew = {}
    ng = 0
    for n in movable:
        if n.get("type") == "text" and n.get("text"):
            need, _ = F.node_height(n["text"], n["width"])
            old = n.get("height", 100)
            if need > old + THRESH:
                n["height"] = need
                grew[n["id"]] = need - old
                ng += 1
    if not ng:
        continue
    # 同 x 列碰撞下推（保留原 gap，钳制 10~44）
    for n in movable:
        n["_y0"] = n.get("y", 0)
        n["_h0"] = n.get("height", 100)
    order = sorted(movable, key=lambda n: (n["_y0"], n.get("x", 0)))
    pushed = 0
    for i, n in enumerate(order):
        y = n["_y0"]
        for q in order[:i]:
            ox = min(n["x"]+n["width"], q["x"]+q["width"]) - max(n["x"], q["x"])
            if ox <= 24:
                continue
            qb = q["y"] + q["height"]
            if q["_y0"] + q["_h0"] <= n["_y0"]:
                gap0 = n["_y0"] - (q["_y0"] + q["_h0"])
                gap = min(max(gap0, GAP_MIN), 44)
            else:
                gap = GAP_MIN
            if qb + gap > y:
                y = qb + gap
        if y > n["_y0"] + 1:
            n["y"] = y
            pushed += 1
    for n in movable:
        n.pop("_y0", None); n.pop("_h0", None)
    changed_files.append((p, ng, pushed, max(grew.values())))
    tot_grow += ng; tot_push += pushed
    if APPLY:
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
            f.write("\n")

print("需增高框:", tot_grow, " 下推节点:", tot_push, " 文件:", len(changed_files))
for p, g, pu, mx in sorted(changed_files, key=lambda c:-c[3])[:15]:
    print("  +%-3d 推%-3d 最大+%-3d %s" % (g, pu, mx, os.path.relpath(p, F.ROOT)))
print("APPLIED" if APPLY else "DRY-RUN")
