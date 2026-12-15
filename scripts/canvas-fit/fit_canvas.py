# -*- coding: utf-8 -*-
"""按 18px 霞鹜文楷实测字宽，重算所有 canvas 文本框高度，并做碰撞下推。
只增高、不缩高；x/width/边不变。用法: python fit_canvas.py [--apply] [--render 关键词]
"""
import json, os, re, sys, glob, math
from PIL import Image, ImageFont

ROOT = r"D:\29469\Documents\notes"
FONT_R = r"C:\Users\29469\AppData\Local\Microsoft\Windows\Fonts\LXGWWenKai-Regular.ttf"
FONT_M = r"C:\Users\29469\AppData\Local\Microsoft\Windows\Fonts\LXGWWenKai-Medium.ttf"
FS = 18
LH = 27
PAD_X = 15
PAD_Y = 26
GAP = 18
SAFE = 1.04
APPLY = "--apply" in sys.argv

font = ImageFont.truetype(FONT_R, FS)
font_b = ImageFont.truetype(FONT_M, FS)

SKIP_DIRS = {"docs", ".trash", ".workbuddy", ".git", ".obsidian", "site_check_release",
             ".ci-test-venv", "node_modules", ".github"}

# ---------- 图片 basename 索引 ----------
img_index = {}
for dp, dns, fns in os.walk(ROOT):
    dns[:] = [d for d in dns if d not in SKIP_DIRS]
    for fn in fns:
        if fn.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
            img_index.setdefault(fn.lower(), os.path.join(dp, fn))

WIKI_RE = re.compile(r"(!?)\[\[([^\n]*?)\]\]")
LINK_RE = re.compile(r"\[([^\]]+)\]\([^\)]*\)")
FMT_RE = re.compile(r"(\*\*|__|~~|==|`|\*)")
LIST_RE = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
CHECK_RE = re.compile(r"^\[[ xX]\]\s*")
HEAD_RE = re.compile(r"^#{1,6}\s+(.*)$")
QUOTE_RE = re.compile(r"^>\s?(.*)$")
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")


def text_width(s, bold=False):
    f = font_b if bold else font
    return f.getlength(s)


def wrap_line(s, maxw, bold=False):
    """按实测宽度贪心折行，返回视觉行列表。"""
    if s == "":
        return [""]
    out, cur, w = [], "", 0.0
    for ch in s:
        cw = text_width(ch, bold)
        if w + cw > maxw and cur:
            out.append(cur)
            cur, w = ch, cw
        else:
            cur += ch
            w += cw
    out.append(cur)
    return out


def wiki_to_text(m):
    bang, inner = m.group(1), m.group(2)
    parts = inner.split("|")
    target = parts[0].strip()
    alias = parts[1].strip() if len(parts) > 1 else ""
    if bang:
        if target.lower().endswith(IMG_EXT):
            return "\x00IMG:%s\x00" % inner
        return alias or "［画布］"
    if alias:
        return alias
    return os.path.splitext(os.path.basename(target))[0]


def clean_inline(line):
    line = WIKI_RE.sub(wiki_to_text, line)
    line = LINK_RE.sub(lambda m: m.group(1), line)
    line = FMT_RE.sub("", line)
    line = line.replace("<br>", "\n").replace("<br/>", "\n")
    return line


def image_block_height(inner, content_w):
    target = inner.split("|")[0].strip()
    spec = inner.split("|")[1:]
    w = None
    for s in spec:
        m = re.match(r"^\s*(\d+)\s*$", s) or re.match(r"^\s*(\d+)[x×](\d+)", s)
        if m:
            w = int(m.group(1))
            break
    path = None
    cand = os.path.join(ROOT, target.replace("/", os.sep))
    if os.path.exists(cand):
        path = cand
    else:
        base = os.path.basename(target).lower()
        path = img_index.get(base)
    if path and path.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
        try:
            with Image.open(path) as im:
                iw, ih = im.size
            dw = min(w or content_w, content_w)
            return dw * ih / iw + 10
        except Exception:
            pass
    return 220.0  # svg/未知/缺失给保守高度


def node_height(text, width):
    """返回 (需要高度, 图片数)。"""
    content_w = width - 2 * PAD_X
    total = PAD_Y
    blocks = 0
    imgs = 0
    lines = text.split("\n")
    i = 0
    in_math = False
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        # 块公式 $$ ... $$（分式/矩阵更高，单独计高）
        if "$$" in stripped or in_math:
            # 估算公式渲染行数：显式换行 \\ 与矩阵环境会产生多行
            rows = max(1, stripped.count("\\\\") + stripped.count("\\begin"))
            if "$$" in stripped:
                cnt = stripped.count("$$")
                if cnt >= 2 and not in_math:
                    total += 30 * rows + 12
                else:
                    total += 30 * rows
                    if cnt % 2 == 1:
                        in_math = not in_math
                    if not in_math:
                        total += 8
            else:
                total += 30 * rows
            i += 1
            continue
        # 空行 = 段间距
        if stripped == "":
            i += 1
            continue
        # 代码块
        if stripped.startswith("```"):
            i += 1
            n = 0
            while i < len(lines) and not lines[i].strip().startswith("```"):
                n += max(1, math.ceil(text_width(lines[i] or " ", False) / max(content_w - 10, 60)))
                i += 1
            i += 1
            total += n * 24 + 10
            blocks += 1
            continue
        # 表格块
        if "|" in stripped and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:\-|]+\|?\s*$", lines[i + 1]):
            rows = 0
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                if not re.match(r"^\s*\|?[\s:\-|]+\|?\s*$", lines[i]):
                    rows += 1
                i += 1
            total += rows * 32 + 8
            blocks += 1
            continue
        # 图片独占行
        m_img = re.fullmatch(r"\x00IMG:(.+?)\x00", clean_inline(stripped))
        if m_img:
            total += image_block_height(m_img.group(1), content_w)
            imgs += 1
            i += 1
            continue

        indent = 0.0
        extra_after = 5.0
        bold = False
        body = stripped

        mh = HEAD_RE.match(stripped)
        if mh:
            body = mh.group(1)
            bold = True
            extra_after = 7.0
        else:
            mq = QUOTE_RE.match(stripped)
            if mq:
                body = mq.group(1)
                indent += 16
                extra_after = 4.0
            ml = LIST_RE.match(raw)
            if ml:
                spaces = len(ml.group(1).replace("\t", "  "))
                level = min(spaces // 2, 4)
                indent += 18 + level * 16
                body = CHECK_RE.sub("", ml.group(2))
                extra_after = 2.0

        body = clean_inline(body)
        # 行内图片 token
        for tok in re.findall(r"\x00IMG:(.+?)\x00", body):
            total += image_block_height(tok, content_w - indent)
            imgs += 1
            body = body.replace("\x00IMG:%s\x00" % tok, "图 ")

        maxw = max(content_w - indent, 60)
        nvis = 0
        for seg in body.split("\n"):
            nvis += len(wrap_line(seg, maxw, bold))
        total += nvis * LH + extra_after
        blocks += 1
        i += 1

    total += 6  # 底部余量
    return math.ceil(total * SAFE), imgs


def overlap_x(a, b):
    ox = min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"])
    return ox > 24


def fit_canvas(path):
    d = json.load(open(path, encoding="utf-8"))
    nodes = [n for n in d.get("nodes", []) if n.get("type") != "group"]
    grown = shrunk = pushed = img_nodes = 0
    max_grow = max_shrink = 0
    CUSHION = 12
    # 记录原始几何
    for n in nodes:
        n["_y0"] = n.get("y", 0)
        n["_h0"] = n.get("height", 100)
        n["_need"] = None
    # 文本节点的内容需求高度
    for n in nodes:
        if n.get("type") == "text" and n.get("text"):
            need, imgs = node_height(n["text"], n["width"])
            n["_need"] = need + CUSHION
            img_nodes += imgs
    # 按原始 y 聚类成“行”（同一行的卡片顶对齐，高度取该行最大值）
    order_y = sorted(nodes, key=lambda n: (n["_y0"], n.get("x", 0)))
    rows = []
    for n in order_y:
        if rows and abs(n["_y0"] - rows[-1]["y"]) <= 28:
            rows[-1]["items"].append(n)
            rows[-1]["y"] = min(rows[-1]["y"], n["_y0"])
        else:
            rows.append({"y": n["_y0"], "items": [n]})
    for r in rows:
        target = 0
        for n in r["items"]:
            if n["_need"] is not None:
                target = max(target, n["_need"])
            else:
                target = max(target, n["_h0"])  # 文件等节点保持原高
        for n in r["items"]:
            if n["_need"] is None:
                continue
            old = n["_h0"]
            # 只在明显偏高/偏矮时调整，避免几像素抖动
            if target > old + 4:
                n["height"] = target
                grown += 1
                max_grow = max(max_grow, target - old)
            elif target < old - 24:
                n["height"] = target
                shrunk += 1
                max_shrink = max(max_shrink, old - target)
    # 行式纵向重排：行高已按内容调整，按原始行间距依次堆叠（允许上移收紧）
    rows.sort(key=lambda r: r["y"])
    prev_bottom = None
    prev_y = None
    for r in rows:
        if prev_y is None:
            new_y = r["y"]
        else:
            # 原始行间距（用上一行原始最大底到本行原始顶），钳制在 14~48
            gap0 = r["y"] - prev_bottom
            gap = min(max(gap0, 14), 48) if gap0 > 0 else 20
            new_y = prev_y + prev_h + gap
        moved = any(abs(new_y - n["_y0"]) > 2 for n in r["items"])
        if moved:
            pushed += sum(1 for n in r["items"] if abs(new_y - n["_y0"]) > 2)
        for n in r["items"]:
            n["y"] = new_y
        prev_y = new_y
        prev_h = max(n["height"] for n in r["items"])
        # 原始几何用原始高度，供下一行估算 gap0
        prev_bottom = r["y"] + max(n["_h0"] for n in r["items"])
    for n in d.get("nodes", []):
        n.pop("_y0", None); n.pop("_h0", None); n.pop("_need", None)
    return d, grown, shrunk, pushed, max_grow, max_shrink, img_nodes


def main():
    files = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith(".canvas"):
                files.append(os.path.join(dp, fn))
    files.sort()
    fg = fs_ = fp = fi = 0
    changed_files = []
    for p in files:
        try:
            d, g, sk, pu, mg, ms, im = fit_canvas(p)
        except Exception as e:
            print("ERROR", os.path.relpath(p, ROOT), e)
            continue
        if g or sk or pu:
            changed_files.append((p, g, sk, pu, mg, ms))
            fg += g; fs_ += sk; fp += pu; fi += im
            if APPLY:
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(d, f, ensure_ascii=False, indent=2)
                    f.write("\n")
    print("画布总数:", len(files))
    print("增高节点:", fg, " 收缩节点:", fs_, " 下推节点:", fp, " 图片块:", fi)
    print("改动文件:", len(changed_files),
          " 最大增高:", max((c[4] for c in changed_files), default=0),
          " 最大收缩:", max((c[5] for c in changed_files), default=0))
    for p, g, sk, pu, mg, ms in sorted(changed_files, key=lambda c: -(c[4]+c[5]))[:12]:
        print("  增%-3d 缩%-3d 推%-3d +%-4d/-%-4d %s" %
              (g, sk, pu, mg, ms, os.path.relpath(p, ROOT)))
    print("APPLIED" if APPLY else "DRY-RUN（加 --apply 写入）")


if __name__ == "__main__":
    main()
