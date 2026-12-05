
import io
import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pymupdf
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser
from PIL import Image, ImageDraw, ImageFont

SCALE = 2
WIDTH = 764
OUTER = 20
COLUMN_GAP = 94
CARD_W = (WIDTH-2*OUTER-COLUMN_GAP)//2
ROW_GAP = 63
PADDING = 18
BODY_SIZE = 18
COLORS = {
    "hero": ("#EAF2FF", "#B6C9E5", "#183962", "5"),
    "concept": ("#FFFFFF", "#CDD8E5", "#16334F", None),
    "method": ("#EFF9F5", "#AAD6C5", "#184D42", "4"),
    "compare": ("#FFF6E9", "#E4CAA4", "#694923", "2"),
    "figure": ("#F5F6FB", "#CAD2E5", "#2D4260", "6"),
}
FONTROOT = Path(r"C:\Windows\Fonts")
PARSER = MathTextParser("agg")
MATH_FIXES = {
    r"\tfrac": r"\frac", r"\dfrac": r"\frac", r"\ne ": r"\neq ",
    r"\le ": r"\leq ", r"\ge ": r"\geq ", r"\implies": r"\Rightarrow",
    r"\lvert": "|", r"\rvert": "|", r"\lVert": r"\Vert", r"\rVert": r"\Vert",
    r"\bigl": r"\left", r"\bigr": r"\right", r"\Bigl": r"\left", r"\Bigr": r"\right",
}

@lru_cache(maxsize=80)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTROOT/("msyhbd.ttc" if bold else "msyh.ttc")), int(size*SCALE))

@lru_cache(maxsize=2000)
def latex(source, size):
    value = source.strip()
    for a,b in MATH_FIXES.items():
        value = value.replace(a,b)
    value = re.sub(r"\\frac([0-9])([0-9])", r"\\frac{\1}{\2}", value)
    value = re.sub(r"\\ne(?![a-zA-Z])",r"\\neq",value)
    value = re.sub(r"\\le(?![a-zA-Z])",r"\\leq",value)
    value = re.sub(r"\\ge(?![a-zA-Z])",r"\\geq",value)
    value = value.replace(r"\varepsilon",r"\epsilon")
    try:
        result = PARSER.parse("$"+value+"$", dpi=144,
                              prop=FontProperties(size=size * SCALE / 2, math_fontfamily="stix"))
    except ValueError as exc:
        raise ValueError(f"Cannot render formula {source!r}") from exc
    mask = Image.fromarray(np.array(result.image))
    width, height = mask.size
    return mask, width, height, int(math.ceil(result.depth))

def words(text):
    chunks = re.split(r"(\$[^$\n]+\$)",text)
    for chunk in chunks:
        if not chunk:
            continue
        if chunk.startswith("$") and chunk.endswith("$"):
            yield True,chunk[1:-1]
        else:
            for token in re.findall(r"[a-zA-Z0-9][a-zA-Z0-9.\-–]*|[^\S\n]+|.",chunk):
                yield False,token

def paragraphs(text, limit, size, bold=False):
    face = font(size,bold)
    asc, desc = face.getmetrics()
    built = []
    first_forbidden = set("，。；：？！、）》】」』.,;:?!)]")
    last_forbidden = set("（《【「『([")
    for para in text.split("\n"):
        line, width, above, below = [], 0, asc, desc
        def finish():
            nonlocal line,width,above,below
            if line:
                built.append((line,math.ceil(width),above,below))
            line,width,above,below = [],0,asc,desc
        for math_atom, token in words(para):
            if token.isspace() and not line:
                continue
            if math_atom:
                mask,w,h,d = latex(token,size)
                if w > limit*SCALE:
                    factor = (limit*SCALE-4)/w
                    if factor < .73:
                        raise ValueError(f"Formula cannot fit at readable size: {token}")
                    mask = mask.resize((int(w*factor),int(h*factor)),Image.Resampling.LANCZOS)
                    w,h = mask.size
                    d = int(d*factor)
                atom = (None,mask,w,h-d,d)
            else:
                w = face.getlength(token)
                atom = (token,None,w,asc,desc)
            if line and width+w>limit*SCALE:
                fits_padding = token in first_forbidden and width+w < (limit+5)*SCALE
                if not fits_padding:
                    tail = None
                    if len(line)>1 and (token in first_forbidden or line[-1][0] in last_forbidden):
                        if line[-1][2]+w <= (limit+5)*SCALE:
                            tail = line.pop()
                            width -= tail[2]
                    finish()
                    if tail is not None:
                        line.append(tail)
                        width,above,below = tail[2],max(asc,tail[3]),max(desc,tail[4])
                if token.isspace() and not line:
                    continue
            line.append(atom)
            width += w
            above = max(above,atom[3])
            below = max(below,atom[4])
        finish()
    return built

def layout_text(node):
    room = node["w"] - 2*PADDING
    pieces = [(node["title"],23 if node["style"]=="hero" else 19,True,"title")]
    if node["body"]:
        pieces.append((node["body"],BODY_SIZE,False,"body"))
    if node["links"]:
        pieces.append(("  ·  ".join(label for _,label in node["links"]),14,False,"links"))
    layouts = []
    y = PADDING*SCALE
    for label,size,bold,style in pieces:
        lines = paragraphs(label,room,size,bold)
        if not lines:
            continue
        layouts.append((lines,size,bold,style,y))
        for _,w,above,below in lines:
            assert w <= (room+5)*SCALE, (label,w,room)
            y += above+below+4*SCALE
        y += (7 if style=="title" else 4)*SCALE
    node["layout"] = layouts
    node["h"] = math.ceil(y/SCALE) + PADDING-4

def text_node(key,title,body,links,style="concept"):
    return dict(key=str(key),title=title,body=body,links=links,style=style,kind="text")

def curve_points(x1,y1,x2,y2,horizontal=False):
    if horizontal:
        control = ((x1+x2)/2,y1,(x1+x2)/2,y2)
    else:
        control = (x1,(y1+y2)/2,x2,(y1+y2)/2)
    x3,y3,x4,y4 = control
    return [((1-t)**3*x1+3*(1-t)**2*t*x3+3*(1-t)*t*t*x4+t**3*x2,
             (1-t)**3*y1+3*(1-t)**2*t*y3+3*(1-t)*t*t*y4+t**3*y2)
            for t in (n/32 for n in range(33))]

def place_edge(start,end,arrow,label):
    ax,ay,aw,ah = (start[k] for k in ("x","y","w","h"))
    bx,by,bw,bh = (end[k] for k in ("x","y","w","h"))
    if start["row"]==end["row"]:
        right = ax<bx
        a = (ax+aw if right else ax,ay+ah/2)
        b = (bx if right else bx+bw,by+bh/2)
        sides = ("right","left") if right else ("left","right")
        horizontal = True
    else:
        down = ay<by
        a = (ax+aw/2,ay+ah if down else ay)
        b = (bx+bw/2,by if down else by+bh)
        sides = ("bottom","top") if down else ("top","bottom")
        horizontal = False
    return dict(start=start["key"],end=end["key"],arrow=arrow,label=label,sides=sides,
                horizontal=horizontal,points=curve_points(*a,*b,horizontal))

def make_layout(hero,cards,pattern,relations,figures):
    by_key = {node["key"]:node for node in cards}
    all_nodes = [hero]
    hero.update(x=OUTER,y=OUTER,w=WIDTH-2*OUTER,row=-1)
    layout_text(hero)
    y = hero["y"]+hero["h"]+24
    rows = pattern.split("/")
    used = set()
    for r,row in enumerate(rows):
        placed = []
        for slot,key in enumerate(row):
            if key=="_":
                continue
            node = by_key[key]
            assert key not in used
            used.add(key)
            node["x"] = OUTER if len(row)==1 or slot==0 else OUTER+CARD_W+COLUMN_GAP
            node["w"] = WIDTH-2*OUTER if len(row)==1 else CARD_W
            node.update(y=y,row=r)
            layout_text(node)
            placed.append(node)
        height = max(node["h"] for node in placed)
        for node in placed:
            node["h"] = height
        all_nodes.extend(placed)
        y += height+ROW_GAP
    assert used == set(by_key), (used,set(by_key))
    edges = []
    adjacent_nodes = set()
    for start,end,arrow,label in relations:
        a,b = by_key[start],by_key[end]
        assert abs(a["row"]-b["row"])<=1,(start,end,pattern)
        adjacent_nodes.update((start,end))
        edges.append(place_edge(a,b,arrow,label))
    assert used == adjacent_nodes, (used-adjacent_nodes,pattern)
    y -= ROW_GAP-30
    for i,(caption,asset,ratio) in enumerate(figures):
        caption.update(x=OUTER,y=y,w=WIDTH-2*OUTER,row=len(rows)+i*2)
        layout_text(caption)
        y += caption["h"]+10
        iw = min(WIDTH-2*OUTER,math.floor(455*ratio))
        ih = round(iw/ratio)
        picture = dict(key=f"pic-{i}",kind="file",asset=asset,w=iw,h=ih,
                       x=(WIDTH-iw)//2,y=y,row=len(rows)+i*2+1)
        all_nodes.extend((caption,picture))
        y += ih+26
    return all_nodes,edges,y

@lru_cache(maxsize=80)
def load_figure(path):
    if path.suffix.lower()==".svg":
        with pymupdf.open(stream=path.read_bytes(),filetype="svg") as doc:
            pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=True)
            return Image.frombytes("RGBA",(pix.width,pix.height),pix.samples)
    with Image.open(path) as data:
        return data.convert("RGBA")

def assert_layout(nodes,edges,height):
    boxes = [(n["x"],n["y"],n["x"]+n["w"],n["y"]+n["h"],n["key"]) for n in nodes]
    def box_overlap(a,b):
        return max(a[0],b[0]) < min(a[2],b[2]) and max(a[1],b[1]) < min(a[3],b[3])
    for i,box in enumerate(boxes):
        assert 0<=box[0]<box[2]<=WIDTH and 0<=box[1]<box[3]<=height,box
        assert not any(box_overlap(box,other) for other in boxes[i+1:]),box
    for edge in edges:
        for x,y in edge["points"][1:-1]:
            assert not any(a<x<c and b<y<d for a,b,c,d,_ in boxes),edge["label"]
        if not edge["label"]:
            continue
        face = font(13,True)
        w = math.ceil(face.getlength(edge["label"])/SCALE)+10
        h = 26
        mx,my = edge["points"][16]
        if edge["horizontal"]:
            my -= 22
        edge["label_box"] = (mx-w/2,my-h/2,mx+w/2,my+h/2)
        assert not any(box_overlap(edge["label_box"],box) for box in boxes), (edge["label"],edge["label_box"])
    labels = [(e["label"],e["label_box"]) for e in edges if e.get("label_box")]
    for i,(label,rect) in enumerate(labels):
        assert not any(box_overlap(rect,other) for _,other in labels[i+1:]),label

def render(nodes,edges,height):
    assert_layout(nodes,edges,height)
    image = Image.new("RGB",(WIDTH*SCALE,height*SCALE),"#F6F8FC")
    draw = ImageDraw.Draw(image)
    def dims(values):
        return tuple(round(value*SCALE) for value in values)
    for edge in edges:
        points = edge["points"]
        draw.line([dims(x) for x in points],fill="#647991",width=2*SCALE,joint="curve")
        if edge["arrow"]:
            (ax,ay),(bx,by) = points[-3],points[-1]
            d = math.hypot(bx-ax,by-ay)
            ux,uy = (bx-ax)/d,(by-ay)/d
            left = bx-8*ux+4*uy,by-8*uy-4*ux
            right = bx-8*ux-4*uy,by-8*uy+4*ux
            draw.polygon([dims((bx,by)),dims(left),dims(right)],fill="#647991")
    for edge in edges:
        if edge.get("label_box"):
            l,t,r,b = edge["label_box"]
            draw.rounded_rectangle(dims((l,t,r,b)),radius=7*SCALE,fill="#E6EDF6")
            draw.text(dims(((l+r)/2,(t+b)/2)),edge["label"],font=font(13,True),fill="#344F6B",anchor="mm")
    for node in nodes:
        x,y,w,h = (node[k] for k in ("x","y","w","h"))
        if node["kind"]=="file":
            fig = load_figure(node["asset"])
            fitted = fig.resize(dims((w,h)),Image.Resampling.LANCZOS)
            image.paste(fitted,dims((x,y)),fitted.getchannel("A"))
            continue
        fill,stroke,ink,_ = COLORS[node["style"]]
        draw.rounded_rectangle(dims((x,y,x+w,y+h)),radius=11*SCALE,fill=fill,outline=stroke,width=SCALE)
        for lines,size,bold,style,offset in node["layout"]:
            v = y*SCALE+offset
            color = ink if style=="title" else "#315A88" if style=="links" else "#233C54"
            face = font(size,bold)
            for line,line_width,above,below in lines:
                u,vbase = (x+PADDING)*SCALE,v+above
                assert vbase+below < (y+h)*SCALE, node["title"]
                assert u+line_width <= (x+w-PADDING+5)*SCALE,node["title"]
                for plain,mask,width,ascent,_ in line:
                    if mask is None:
                        draw.text((round(u),round(vbase)),plain,font=face,fill=color,anchor="ls")
                    else:
                        image.paste(color,(round(u),round(vbase-ascent),round(u)+mask.width,round(vbase-ascent)+mask.height),mask)
                    u += width
                v += above+below+4*SCALE
    return image


import hashlib
import json
import os
import shutil
import tempfile
from collections import Counter
from pathlib import Path

MAPS = "\n1.1|0/12/3|0>1:衡量成本,0>2:常见子问题,2>3:应用扩展\n1.2|0/12/34|0>1:度量,0>2:传播,1>3:相对误差,2>4:举例\n1.3|0/12/3|0>1:编码,0>2:舍入,1>3:枚举,2>3:练习\n2.1|0/12/3|0>1:构造,0>2:误差,1>3:改进加点\n2.2|0/1/2/3|0>1:确定系数,1>2:代入,2>3:算例\n2.3|0/12/3/4/56|0>1:缩小步长,0>2:匹配斜率,1=2:光滑性,2>3:提高光滑性,3>4:导数接续,4>5:列式求解,4>6:方法比较\n3.1|0/12/_3|0>1:极值条件,0>2:正交路线,2=3:正交变换\n3.2|01/2/34|0=1:构造 Q,0>2:得到 QR,1>2:得到 QR,2>3:误差比较,2>4:秩亏时\n4.1|0/12/_3|0>1:精度判据,0>2:构造规则,2>3:等距特例\n4.3|0/1/2|0>1:梯形加密,1>2:外推\n4.5|0/1/2/3|0>1:局部估计,1>2:判断误差,2>3:实例\n4.6|0/12/3|0>1:为何最优,0>2:推广,1=2:上限与构造,2>3:换区间\n5.1|0/12|0>1:基本量,0>2:选解法\n5.2|0/12/3_|0>1:检查主元,0>2:写成分解,1>3:主元过小\n5.3|0/12|0>1:对称正定,0>2:三对角\n5.4|0/12|0>1:元素尺度,0>2:作用尺度,1=2:矩阵范数\n5.5|01/2/3|0>2:误差放大,1>2:扰动界,2>3:解释病态\n6.1|0/1/23|0>1:得到误差式,1>2:判收敛,1>3:估速度\n6.2.1|0/12|0>1:矩阵写法,0>2:实现\n6.2.2|0/12|0>1:三角系统,0>2:引入松弛\n6.2.3|0/12|0>1:占优判据,0>2:正定判据\n6.2.4|0/1/23|0>1:离散,1>2:求解,1>3:扩展\n6.3|0/12|0>1:求下降方向,0>2:误差界\n6.4|0/1/23|0>1:构造方向,1>2:算法,1>3:收敛分析\n7.1|02/13|0>1:误差界,2>3:判收敛,0=2:求根方法\n7.2|0/12/3_|0>1:加速迭代,0>2:分析阶数,2>3:替换导数\n7.3|01/2/3|0>2:线性化,1>2:局部分析,2>3:实例\n7.4|0/1/2|0>1:秩一实现,1>2:更新逆阵\n8.1|0/12|0>1:分离计数,0>2:扰动影响\n8.2|0/12|0>1:收敛条件,0>2:换成逆作用\n8.3|01/23|0>2:提供位移,1>2:用于迭代,2=3:求后续特征值\n8.4|0/1/2/3|0>1:保谱约化,1>2:结构保持,2>3:加速与分裂\n8.5|0/12/34|0>1:解最小二乘,0>2:稠密计算,2>3:二对角迭代,2>4:稀疏替代\n"
CHAPTERS = "\n1|01/2|0>1:误差分析,1>2:舍入来源\n2|01/2/3|0=1:同一多项式,0>2:高次振荡,2>3:提高连续阶\n3|0/1|0>1:正交求解\n4|0/13/2_|0>1:复用面板,0>3:优化节点,1>2:局部加密\n5|0/12/34|0>1:一般消元,0>2:结构分解,1=2:消元乘子,2>4:分析结果,3>4:度量扰动\n6|0/12/34/56|0>1:对角拆分,0>2:三角拆分,1>3:判敛,2>4:差分应用,3=4:验证,3>5:正定时,5>6:共轭加速\n7|01/23|0=1:标量求根,0>2:推广到向量,1>3:割线推广,2=3:精确与近似\n8|0/13/24|0>1:先定位谱,0>3:估计位置,1>2:迭代加速,3>4:约化与迭代\n"
EXTRA = "\n1.2~1~$\\Delta x=\\widetilde{x}-x$，$r=|\\Delta x|/|x|$（$x\\ne0$）。\n1.2~2~一阶近似为 $\\Delta f\\approx f'(x)\\Delta x$，输入扰动应足够小。\n1.3~2~就近舍入且无上溢、下溢时，$\\operatorname{fl}(x)=x(1+\\delta)$，$|\\delta|\\leq u$。\n2.1~1~$\\ell_i(x)=\\prod_{j\\ne i}(x-x_j)/(x_i-x_j)$，$P_n=\\sum_i y_i\\ell_i$。\n2.1~2~若 $f\\in C^{n+1}[a,b]$，误差为 $f^{(n+1)}(\\xi)\\omega_{n+1}(x)/(n+1)!$。\n2.2~2~余项为 $f[x_0,\\ldots,x_n,x]\\prod_{j=0}^n(x-x_j)$，待求点与节点互异时可直接用差商形式。\n3.1~2~取非零向量 $v$，反射矩阵为 $H=I-2vv^T/(v^Tv)$。\n3.2~2~薄 QR 下解 $Rx=Q_1^Tb$。这一上三角系统的唯一解要求 $A$ 满列秩。\n4.1~3~梯形权重为 $(b-a)/2$；Simpson 权重为 $(b-a)(1,4,1)/6$。\n4.3~2~若主误差为 $Ch^2$，首层外推为 $(4T_{h/2}-T_h)/3$。\n4.5~1~对足够光滑的子区间，取 $E\\approx |S_{\\mathrm{fine}}-S_{\\mathrm{coarse}}|/15$。\n4.6~0~在 $[-1,1]$ 上，节点为 $\\pm1/\\sqrt{3}$，两个权重均为 $1$。\n5.2~2~无行交换时可写 $A=LU$。如果选主元交换行，则记录为 $PA=LU$。\n5.3~1~条件为实对称正定，常用形式为 $A=LL^T$。\n5.4~2~$\\|A\\|_p=\\max_{\\|x\\|_p=1}\\|Ax\\|_p$。\n5.5~2~固定 $A$、$b\\ne0$ 时，$ \\|\\delta x\\|/\\|x\\| \\leq \\kappa(A)\\|\\delta b\\|/\\|b\\|$。\n6.1~1~$e^{(k)}=B^k e^{(0)}$。\n6.2.2~1~按 $A=D-L-U$ 的记号，$(D-L)x^{(k+1)}=Ux^{(k)}+b$。\n6.2.3~1~若为不可约弱对角占优，还需至少一行严格占优。\n6.2.4~1~对 $-u''=f$，内点用 $(-u_{i-1}+2u_i-u_{i+1})/h^2=f_i$。\n6.3~1~对 $A$ 对称正定且 $r\\ne0$，精确线搜索给出 $\\alpha=r^Tr/(r^TAr)$。\n6.4~1~在计算中常用 $\\alpha_k=r_k^Tr_k/(p_k^TAp_k)$。\n7.1~1~二分 $k$ 次后，区间长度为 $(b-a)/2^k$，再取中点时误差至多为该长度的一半。\n7.1~3~实用充分条件是 $g([a,b])\\subseteq[a,b]$ 且 $\\max|g'|\\leq q<1$。\n7.2~2~$x_{k+1}=x_k-f(x_k)/f'(x_k)$。初值需足够近，且根处 $f'(x^*)\\ne0$ 才能套用单根二次收敛结论。\n7.3~2~$J(x_k)s_k=-F(x_k)$，解出后取 $x_{k+1}=x_k+s_k$。\n7.4~1~$B_{k+1}=B_k+(y_k-B_ks_k)s_k^T/(s_k^Ts_k)$，要求 $s_k\\ne0$。\n8.1~0~半径 $r_i=\\sum_{j\\ne i}|a_{ij}|$，圆心为 $a_{ii}$。\n8.2~1~主特征值模须有严格优势，且初始向量在对应方向有非零分量。\n8.3~1~$R(x)=x^TAx/(x^Tx)$，这里针对实向量，误差二阶结论用于实对称矩阵。\n8.4~2~当矩阵已为上 Hessenberg 形时，一次追赶利用局部变换，可做到 $O(n^2)$。\n8.5~1~若 $A=U\\Sigma V^T$，则 $A^+=V\\Sigma^+U^T$。\n"
SPLINE = "\n3|三次样条怎样拼接|每段用三次式。共用节点高度 $y_j$ 和二阶导数 $M_j=S''(x_j)$，再令左右斜率相等，得到 $C^2$ 曲线。|5.1 5.3\n4|三弯矩方程|内部节点给出一条方程；再加两条端点条件，解所有 $M_j$。等距且端点二阶导数已知时，内部系数依次是 $1/2,2,1/2$。|5.4 5.5 5.6\n5|教材例 7：非等距节点|在 $x_1=28$ 处，左右段长为 $0.3$ 和 $1$。$M_1$ 为两段共用，所以其系数含 $2(0.3+1)$。解完后核对左右斜率。|5.7\n6|三种分段法怎么选|分段线性只用节点高度，得到 $C^0$；Hermite 还用每点斜率，得到 $C^1$；三次样条由节点高度和边界条件联立求得 $C^2$。|6.1 6.2\n"

def map_config(source):
    result = {}
    for line in source.strip().splitlines():
        key,rows,raw = line.split("|")
        relations = []
        for chunk in raw.split(","):
            topology,label = chunk.split(":",1)
            style = ">" if ">" in topology else "="
            a,b = topology.split(style)
            relations.append((a,b,style==">",label))
        result[key] = (rows,relations)
    return result

section_specs = map_config(MAPS)
chapter_specs = map_config(CHAPTERS)
supplement = {}
for line in EXTRA.strip().splitlines():
    key,index,formula = line.split("~",2)
    supplement[key,index] = formula
BODY_REFINEMENTS = {
    ("2.1", "1"): r"让 $\ell_i$ 在 $x_i$ 取 $1$，在其余节点取 $0$。构造 $\ell_i=\prod_{j\ne i}(x-x_j)/(x_i-x_j)$，再用 $P_n=\sum_i y_i\ell_i$ 合成。",
    ("2.2", "2"): r"第 $k$ 项系数为 $f[x_0,\ldots,x_k]$。待求点与节点互异时，余项为 $f[x_0,\ldots,x_n,x]\prod_{j=0}^n(x-x_j)$。",
    ("3.2", "2"): r"用正交变换保持 $\|Ax-b\|_2$。$A$ 满列秩时，薄 QR 给出三角系统 $Rx=Q_1^Tb$。",
    ("4.3", "2"): r"若梯形法的主误差为 $Ch^2$，步长减半后主项变为原来的四分之一，用 $(4T_{h/2}-T_h)/3$ 抵消它。",
    ("5.3", "1"): r"实对称正定矩阵可唯一写成 $A=LL^T$，其中 $L$ 是正对角的下三角矩阵。利用对称性避免重复计算。",
    ("5.5", "2"): r"$\kappa(A)=\|A\|\|A^{-1}\|$。若 $A$ 固定且可逆、$b\ne0$，则 $\|\delta x\|/\|x\| \leq \kappa(A)\|\delta b\|/\|b\|$。",
    ("6.1", "1"): r"连续迭代得到 $e^{(k)}=B^k e^{(0)}$。因此要判断任意初始误差是否趋于零，可以直接看矩阵幂。",
    ("7.1", "1"): r"二分 $k$ 次后区间长度为 $(b-a)/2^k$。从该区间取中点，误差至多为此长度的一半。",
    ("7.1", "3"): r"实用充分条件是 $g([a,b])\subseteq[a,b]$，且在区间上有 $\max|g'|\leq q<1$。前者保证迭代留在区间内，后者保证距离缩小。",
    ("7.3", "2"): r"在当前点用 Jacobian 线性化，求解 $J(x_k)s_k=-F(x_k)$，再更新 $x_{k+1}=x_k+s_k$。",
    ("8.1", "0"): r"第 $i$ 行给出一个圆盘，圆心是 $a_{ii}$、半径为 $r_i=\sum_{j\ne i}|a_{ij}|$。特征值全落在这些圆盘的并集。",
    ("8.2", "1"): r"主特征值的模须有严格优势，且初始向量含目标分量。典型收敛速度由 $|\lambda_2/\lambda_1|$ 控制。",
    ("8.3", "1"): r"用 $R(x)=x^TAx/(x^Tx)$ 从非零实向量估计特征值。对实对称矩阵，靠近特征向量时，特征值估计误差通常与方向误差的平方同阶。",
    ("8.4", "2"): r"在上 Hessenberg 形内做局部正交相似，将凸起逐步赶出矩阵。利用带状结构，每轮开销为 $O(n^2)$。",
}

project = Path.cwd().resolve()
vault = project.parent
assert (vault/".obsidian").is_dir(), "Obsidian 库根目录不匹配"
assert project.name == "计算方法与优化"
index_path = project / "00-索引.md"

def read(path):
    return path.read_text(encoding="utf-8-sig")

def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()

def ref(path):
    return path.relative_to(vault).as_posix()

def target_ref(path,heading=""):
    key=ref(path)
    return (key[:-3] if path.suffix.lower()==".md" else key)+("#"+heading if heading else "")

def wiki(target,label=None):
    return "[["+target+("|"+label if label else "")+"]]"

LINK_RE = re.compile(r"\[\[([^\r\n]+?)\]\]")
HEAD_RE = re.compile(r"(?m)^#{1,6}\s+([^\r\n]+)")
def links_in(text):
    pairs = []
    for match in LINK_RE.finditer(text):
        target,sep,label = match[1].partition("|")
        pairs.append((target,label if sep else target))
    return pairs

def first_header(path):
    return re.search(r"(?m)^# ([^\r\n]+)",read(path))[1].strip()

def unpack(node):
    parts = node["text"].strip().split("\n\n")
    title = parts.pop(0).strip("*# ")
    body = " ".join(item.replace("\n"," ").strip() for item in parts if not LINK_RE.search(item))
    return title,body,links_in(node["text"])

def chapter_no(folder):
    return re.match(r"^第(\d+)章-",folder.name)[1]

def note_no(path):
    return path.name.split("-",1)[0]

def resolve_anchor(path, identifier):
    titles = [m[1].strip() for m in HEAD_RE.finditer(read(path))]
    candidates = [t for t in titles if re.match(r"^"+re.escape(identifier)+r"(?:\.\s+|\s+)",t)]
    if len(candidates)!=1:
        raise ValueError(f"§{identifier} has {len(candidates)} headings in {path.name}")
    return candidates[0]

def existing_board(path):
    return json.loads(read(path))

def existing_figures(board, overview=False):
    captions = [unpack(node) for node in board["nodes"] if node["type"]=="text" and unpack(node)[0]=="原笔记配图"]
    figures = []
    for node in board["nodes"]:
        if node["type"]!="file":
            continue
        path = vault/node["file"]
        assert path.is_file(),f"Image not found: {path}"
        asset = load_figure(path)
        ratio = asset.width/asset.height
        if overview:
            if "runge" in path.stem:
                caption = "Runge 现象","全局高次插值在等距节点下可能在区间两端振荡。",[]
            else:
                caption = "三种分段插值的对照","同一组节点上比较折线、Hermite 曲线和三次样条的形状。",[]
        else:
            assert len(captions)>len(figures),path
            caption = captions[len(figures)]
            if path.name == "power-rotation.svg":
                caption = ("幂法的方向收敛",
                           r"从同一初值出发，比较不同 $|\lambda_2/\lambda_1|$ 下的趋近速度。",
                           caption[2])
        figures.append((text_node("figure-"+str(len(figures)),*caption,style="figure"),path,ratio))
    assert overview or len(captions)==len(figures)
    return figures

chapters, note_info = {}, {}
for folder in sorted(project.iterdir()):
    if not folder.is_dir() or not re.match(r"^第\d+章-",folder.name):
        continue
    ch = chapter_no(folder)
    chapter_path = folder/(folder.name+"总览.canvas")
    notes = sorted(folder.glob("*.md"),key=lambda path: tuple(int(x) for x in note_no(path).split(".")))
    chapters[ch] = (folder, notes, chapter_path)
    for note in notes:
        no = note_no(note)
        old = folder/"figures"/(note.stem+".canvas")
        new = folder/"figure"/(note.stem+".canvas")
        png = folder/"figure"/(note.stem+"-导图.png")
        assert old.is_file(),f"Missing original canvas: {old}"
        assert no not in note_info
        note_info[no] = (note,old,new,png,chapter_path)
assert set(chapters)==set(chapter_specs)
assert set(note_info)==set(section_specs)

replacements = {ref(old):ref(new) for note,old,new,png,overview in note_info.values()}
heading_index = {x.split(" 章",1)[0].split(" ")[-1]:x for x in (m[1] for m in HEAD_RE.finditer(read(index_path))) if re.match(r"^第 [1-8] 章 ·",x)}
assert set(heading_index)==set(chapters)

def native_json(path,nodes,edges):
    native_nodes,native_edges=[],[]
    def nodeid(name):
        return hashlib.blake2s((ref(path)+"#"+name).encode("utf-8"),digest_size=8).hexdigest()
    def geometry(node):
        X=1.95
        return {key:round(node[src]*X) for key,src in (("x","x"),("y","y"),("width","w"),("height","h"))}
    for node in nodes:
        base={"id":nodeid(node["key"]),"type":node["kind"],**geometry(node)}
        if node["kind"]=="file":
            base["file"]=ref(node["asset"])
        else:
            base["text"]="\n\n".join(part for part in (
                "**"+node["title"]+"**",node["body"]," · ".join(wiki(key,label) for key,label in node["links"])) if part)
            color=COLORS[node["style"]][3]
            if color:
                base["color"]=color
        native_nodes.append(base)
    for i,edge in enumerate(edges):
        native_edges.append({"id":nodeid("edge-"+str(i)), "fromNode":nodeid(edge["start"]),
            "fromSide":edge["sides"][0],"toNode":nodeid(edge["end"]),"toSide":edge["sides"][1],
            "toEnd":"arrow" if edge["arrow"] else "none","label":edge["label"]})
    return json.dumps({"nodes":native_nodes,"edges":native_edges},ensure_ascii=False,indent=2).encode("utf-8")+b"\n"

def md_intro(source,note,new,png,overview,cards):
    original=source.decode("utf-8-sig")
    newline="\r\n" if "\r\n" in original else "\n"
    current=original.replace("\r\n","\n")
    title_match=re.search(r"(?m)^# [^\n]+\n",current)
    assert title_match
    split=title_match.end()
    direct = wiki(ref(new),"打开 Canvas")+" · "+wiki(ref(overview),"本章总览")
    preview = "!"+wiki(ref(png))
    body_links = []
    seen=set()
    for card in cards:
        links = [(target,label) for target,label in card["links"] if "#" in target]
        assert links, card["title"]
        target = links[0][0]
        local = "#"+target.partition("#")[2]
        if local in seen:
            continue
        seen.add(local)
        label = card["title"].replace("$","")
        body_links.append(wiki(local,label))
    insert = "\n"+direct+"\n\n"+preview+"\n\n**正文跳转** · "+" · ".join(body_links)+"\n\n"
    remainder = current[split:]
    old = re.match(r"\n\*\*画布\*\* · [^\n]+\n\n> \[!abstract\]- 画布缩略预览\n> !\[\[[^\n]+\]\]\n\n",remainder)
    assert old, f"Cannot isolate the old preview block in {note.name}"
    updated=current[:split]+insert+remainder[old.end():]
    assert updated.endswith(remainder[old.end():])
    bom=b"\xef\xbb\xbf" if source.startswith(b"\xef\xbb\xbf") else b""
    return bom+updated.replace("\n",newline).encode("utf-8")

def make_section(no,info):
    note,old,new,png,overview=info
    old_board=existing_board(old)
    content=[unpack(node) for node in old_board["nodes"]
             if node["type"]=="text" and unpack(node)[0]!="原笔记配图"]
    _,lead,_=content.pop(0)
    if no=="2.3":
        content=content[:3]
        for line in SPLINE.strip().splitlines():
            _,title,body,anchors=line.split("|")
            targets=[(target_ref(note,resolve_anchor(note,num)),"§"+num) for num in anchors.split()]
            content.append((title,body.replace("；","。"),targets))
        content[2]=("三次 Hermite：匹配高度和斜率",
                    r"每端给高度和对 $x$ 的斜率。$t=(x-x_k)/h_k$ 时，左端斜率基函数为 $\beta_k=h_k t(1-t)^2$。分段曲线为 $C^1$，若 $f\in C^4$，误差为 $O(h^4)$。",
                    content[2][2])
        content[4]=(content[4][0],
                    r"每个内部节点令左右斜率相等，再加两条端点条件。等距并给端点二阶导数时，内部方程为 $M_{j-1}/2+2M_j+M_{j+1}/2=d_j$。",
                    content[4][2])
    for i,(t,b,links) in enumerate(content):
        slot=(no,str(i))
        formula=supplement.get(slot)
        if slot in BODY_REFINEMENTS:
            b=BODY_REFINEMENTS[slot]
        elif formula:
            b=b+" "+formula if formula not in b else b
        content[i]=(t,b.replace("；","。"),links)
    style_for=lambda title: "compare" if any(word in title for word in ("误差","判据","条件","比较","收敛","余项","例题")) else (
        "method" if any(word in title for word in ("法","求解","校正","构造","公式","递推","步骤")) else "concept")
    cards = [text_node(i,title,body,links,style_for(title))
             for i,(title,body,links) in enumerate(content)]
    hero=text_node("hero",first_header(note),lead,
                   [(target_ref(note),"原笔记"),(ref(overview),"本章总览")],"hero")
    rows,relations=section_specs[no]
    nodes,edges,height=make_layout(hero,cards,rows,relations,existing_figures(old_board))
    return nodes,edges,height,md_intro(note.read_bytes(),note,new,png,overview,cards),lead

def make_chapter(ch,info,notes_leads):
    folder,notes,path = info
    old=existing_board(path)
    source_hero = next(node for node in old["nodes"] if node["type"]=="text")
    _,summary,_ = unpack(source_hero)
    title=folder.name.replace("章-","章 · ",1)
    hero=text_node("hero",title,summary,[(target_ref(index_path,heading_index[ch]),"课程索引")],"hero")
    cards=[]
    for note in notes:
        no=note_no(note)
        _,_,section_board,_,_ = note_info[no]
        if ch=="2" and no=="2.3":
            for label,anchor,body,style in (
                    ("2.3 · 分段线性与三次 Hermite","2",
                     "固定每段次数，用最大段长控制误差。若还给了每点斜率，可令一阶导数连续。","method"),
                    ("2.3 · 三次样条","5",
                     "共用节点的二阶导数，令左右斜率相接，再加边界条件求出整条曲线。","method")):
                links=[(target_ref(note,resolve_anchor(note,anchor)),"原笔记"),
                       (ref(section_board),"小节 Canvas")]
                cards.append(text_node(len(cards),label,body,links,style))
        else:
            links=[(target_ref(note),"原笔记"),(ref(section_board),"小节 Canvas")]
            cards.append(text_node(len(cards),first_header(note),notes_leads[no],links,"concept"))
    rows,relations=chapter_specs[ch]
    figs=existing_figures(old,overview=True) if ch=="2" else []
    if figs:
        for caption,asset,ratio in figs:
            note=notes[-1]
            key="1" if "runge" in asset.stem else "6.2"
            caption["links"]=[(target_ref(note,resolve_anchor(note,key)),"配图所在小节")]
    return make_layout(hero,cards,rows,relations,figs)

stage=Path(tempfile.mkdtemp(prefix="ky-review-",dir=project/".ky-canvas-work-92f7"))
payload=stage/"project"
review=stage/"review"
review.mkdir()
outputs={}
retire={}
audit=[]
notes_leads={}

def stage_file(path,data,old_required=False):
    choice=path.relative_to(project)
    staged=payload/choice
    staged.parent.mkdir(parents=True,exist_ok=True)
    if old_required:
        assert path.is_file(),path
    else:
        assert not path.exists(),f"Destination already exists: {path}"
    staged.write_bytes(data)
    outputs[choice.as_posix()]=hash_bytes(path.read_bytes()) if path.is_file() else None

def stage_image(path,img):
    buffer=io.BytesIO()
    img.save(buffer,format="PNG",optimize=False)
    stage_file(path,buffer.getvalue())

for no,info in note_info.items():
    note,old,new,png,overview=info
    try:
        nodes,edges,height,markdown,lead=make_section(no,info)
        raster=render(nodes,edges,height)
    except Exception as err:
        raise RuntimeError(f"{no}: {note.name}: {err}") from err
    notes_leads[no]=lead
    stage_file(new,native_json(new,nodes,edges))
    stage_image(png,raster)
    stage_file(note,markdown,old_required=True)
    retire[old.relative_to(project).as_posix()]=hash_bytes(old.read_bytes())
    audit.append((ref(new),payload/png.relative_to(project),len(nodes),len(edges)))

for ch,info in chapters.items():
    path=info[2]
    try:
        nodes,edges,height=make_chapter(ch,info,notes_leads)
        raster=render(nodes,edges,height)
    except Exception as err:
        raise RuntimeError(f"第 {ch} 章: {err}") from err
    stage_file(path,native_json(path,nodes,edges),old_required=True)
    raster_path=review/("chapter-"+ch+".png")
    raster.save(raster_path)
    audit.append((ref(path),raster_path,len(nodes),len(edges)))

planned_anchors = {}
reference_count = 0
asset_count = 0
def course_name(path):
    return project/path.relative_to(vault).relative_to(project.name)

def planned_read(path):
    if path.is_relative_to(project):
        rel = path.relative_to(project).as_posix()
        if rel in retire:
            raise ValueError(f"Reference to old canvas: {path}")
        if rel in outputs:
            return (payload/rel).read_bytes()
    return path.read_bytes()

def check_link(target,source_note=None):
    global reference_count
    path_txt,_,anchor=target.partition("#")
    if not path_txt:
        assert source_note is not None
        path=source_note
    else:
        path=vault/path_txt
        if not path_txt.lower().endswith((".canvas",".md",".png",".svg",".jpg",".jpeg",".webp")):
            path=path.with_name(path.name+".md")
    if anchor:
        if path not in planned_anchors:
            planned_anchors[path]={match[1].strip() for match in HEAD_RE.finditer(planned_read(path).decode("utf-8-sig"))}
        assert anchor in planned_anchors[path], (path,anchor)
    else:
        planned_read(path)
    reference_count+=1
    return path,anchor

for note,old,new,png,overview in note_info.values():
    heading_block="\n".join(planned_read(note).decode("utf-8-sig").splitlines()[:8])
    assert "!"+wiki(ref(png)) in heading_block
    assert wiki(ref(new),"打开 Canvas") in heading_block
    for target,_ in links_in(heading_block):
        check_link(target,note)
    assert all(ref(old) not in heading_block for old in (old,))
for ch,(_,_,path) in chapters.items():
    assert wiki(ref(path),"打开本章总览画布") in read(index_path)
    check_link(ref(path))

for name,data in outputs.items():
    if not name.endswith(".canvas"):
        continue
    path=project/name
    board=json.loads(planned_read(path))
    ids={node["id"] for node in board["nodes"]}
    assert len(ids)==len(board["nodes"]),path
    assert all(edge["fromNode"] in ids and edge["toNode"] in ids for edge in board["edges"]),path
    for n in board["nodes"]:
        if n["type"]=="file":
            file,_=check_link(n["file"])
            fig=load_figure(file)
            assert fig.width>0 and fig.height>0
            asset_count+=1
        else:
            refs=links_in(n["text"])
            assert refs,(name,n["text"])
            for target,_ in refs:
                check_link(target)
            if path.parent.name=="figure" and not n["text"].startswith("**"+first_header(path.parent.parent/(path.stem+".md"))+"**"):
                assert any("#" in target for target,_ in refs), (name,n["text"])

# Contact sheets for visual review. These files stay in the temporary workspace.
for sheet_index in range(0,len(audit),6):
    batch=audit[sheet_index:sheet_index+6]
    page=Image.new("RGB",(1200,1380),"#E8EFF7")
    dr=ImageDraw.Draw(page)
    for page_index,(canvas_name,image_path,_,__) in enumerate(batch):
        with Image.open(image_path) as src:
            thumb=src.copy()
        thumb.thumbnail((370,620),Image.Resampling.LANCZOS)
        xx=(page_index%3)*400+15
        yy=(page_index//3)*690+37
        tag=Path(canvas_name).stem.split("-",1)[0]
        dr.text((xx,yy-20),tag,font=ImageFont.truetype(str(FONTROOT/"msyhbd.ttc"),15),fill="#16334F")
        page.paste(thumb,(xx,yy))
    page.save(review/("contact-"+str(sheet_index//6+1)+".png"))

manifest={"root":str(project),"outputs":outputs,"retire":retire}
(stage/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({"stage":str(stage),"chapters":len(chapters),"section_maps":len(note_info),
                  "previews":len(note_info),"validated_links":reference_count,
                  "figures":asset_count,"sheets":math.ceil(len(audit)/6)},ensure_ascii=False))

