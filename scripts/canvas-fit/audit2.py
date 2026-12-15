# -*- coding: utf-8 -*-
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit_canvas as F

files = []
for p in glob.glob(os.path.join(F.ROOT, "**", "*.canvas"), recursive=True):
    if any(s in p for s in ("\\docs\\", "\\.trash\\", "site_check_release", "\\.workbuddy\\", "\\.git\\")):
        continue
    files.append(p)

report = []
clip_total = loose_total = vloose_total = 0
for p in files:
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        continue
    clip = loose = vloose = 0
    blank = 0
    worst = 0
    for n in d.get("nodes", []):
        if n.get("type") != "text" or not n.get("text"):
            continue
        need, _ = F.node_height(n["text"], n["width"])
        old = n.get("height", 100)
        b = old - need
        worst = max(worst, b)
        if need > old + 8:
            clip += 1
        elif b > 120:
            vloose += 1; loose += 1; blank += b
        elif b > 55:
            loose += 1; blank += b
    clip_total += clip; loose_total += loose; vloose_total += vloose
    if clip or loose:
        report.append((vloose, loose, clip, worst, blank, os.path.relpath(p, F.ROOT)))

report.sort(key=lambda r: (-r[0], -r[4]))
print("画布:", len(files), " 裁切:", clip_total, " 偏松(>55):", loose_total, " 很空(>120):", vloose_total)
print("需处理文件:", len(report))
for vl, lo, cl, worst, blank, p in report[:40]:
    print(" 很空%-2d 偏松%-2d 裁切%-2d 空白px%-5d 最大空%-4d %s" % (vl, lo, cl, blank, worst, p))
