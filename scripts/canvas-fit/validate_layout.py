# -*- coding: utf-8 -*-
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F

bad_json = overflow = overlaps = 0
examples = []
for p in glob.glob(os.path.join(F.ROOT, "**", "*.canvas"), recursive=True):
    if any(s in p for s in ("\\docs\\", "\\.trash\\", "site_check_release", "\\.workbuddy\\", "\\.git\\")):
        continue
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        bad_json += 1; print("JSON BAD", p, e); continue
    ns = [n for n in d.get("nodes", []) if n.get("type") != "group"]
    for n in ns:
        if n.get("type") == "text" and n.get("text"):
            need, _ = F.node_height(n["text"], n["width"])
            if need > n["height"] + 8:
                overflow += 1
                if len(examples) < 8:
                    examples.append(("overflow", os.path.relpath(p, F.ROOT), n["height"], need,
                                     n["text"][:30].replace("\n", " ")))
    for i, a in enumerate(ns):
        for b in ns[i+1:]:
            ox = min(a["x"]+a["width"], b["x"]+b["width"]) - max(a["x"], b["x"])
            oy = min(a["y"]+a["height"], b["y"]+b["height"]) - max(a["y"], b["y"])
            if ox > 30 and oy > 12:
                overlaps += 1
                if len([e for e in examples if e[0]=="overlap"]) < 8:
                    examples.append(("overlap", os.path.relpath(p, F.ROOT), int(ox), int(oy),
                                     (a.get("text") or "")[:18].replace("\n"," "),
                                     (b.get("text") or "")[:18].replace("\n"," ")))
print("JSON错误:", bad_json, " 仍可能溢出:", overflow, " 明显重叠:", overlaps)
for e in examples:
    print(" ", e)
