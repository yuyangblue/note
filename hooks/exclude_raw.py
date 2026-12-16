"""构建钩子：定制 MkDocs 站点生成。

1. 从站点中排除所有「原始材料」目录（B站字幕、素材、jsonl 等非笔记内容）。
2. 站点按「分区 → 课程」两级组织：
   - 为每个课程目录生成 index.md 落地页（课程统计 + 快速入口）；
   - 为每个分区目录生成 index.md 落地页（课程卡片入口）。
3. 修正自动导航标题：index.md 显示为「首页」。
4. 解析正文里的 `[[wikilink]]`（Obsidian 写法），转成站内相对链接，
   使同一份笔记在 Obsidian 与站点里都能跳转。
"""

import posixpath
import re
from hashlib import blake2s
from html import escape

from canvas_svg import canvas_image_references, read_canvas, render_canvas
from mkdocs.plugins import get_plugin_logger
from mkdocs.structure.files import File, Files, file_sort_key
from mkdocs.utils import get_relative_url


log = get_plugin_logger(__name__)


# 分区顺序与元数据（dict 保持插入顺序，决定分区展示顺序）
PARTITIONS = {
    "算法与数据结构": {
        "icon": "{}",
        "desc": "ICPC 刷题路线与数据结构笔记，涵盖搜索、动态规划与图论。",
    },
    "数学": {
        "icon": "∑",
        "desc": "离散数学、概率统计、数值计算和数学竞赛，配有公式推导和例题。",
    },
    "计算机与编程": {
        "icon": ">_",
        "desc": "计算机系统原理、RISC-V、存储层次与系统实验。",
    },
    "人工智能": {
        "icon": "∇",
        "desc": "深度学习课程笔记与前沿论文讲座翻译。",
    },
    "课程合集": {
        "icon": "≡",
        "desc": "大一下学期各门课程的学习笔记合集。",
    },
}

# 课程 -> 图标（未匹配的课程用默认图标）
COURSE_ICONS = {
    "ICPC": "{}",
    "数据结构": "[ ]",
    "离散数学": "∩",
    "计算方法与优化": "∇",
    "数学竞赛": "∫",
    "概率论MIT": "P",
    "统计学完全教程": "σ",
    "计算机系统导论": ">_",
    "深度学习": "∂",
    "一些讲座": "「」",
    "大一下": "≡",
}

# 课程 -> 一句话简介（分区卡片与课程卡片复用）
COURSE_DESCS = {
    "ICPC": "数据结构与算法系统笔记：复杂度、搜索、动态规划、字符串、数学、图论七大部分，附洛谷题单与完整刷题路线。",
    "数据结构": "陈越《数据结构》课程笔记：线性结构、树、图、排序与散列查找十二讲，附 PTA 题目清单。",
    "离散数学": "集合、命题与谓词逻辑、关系、次序关系、函数、图论基础，经典教材章节式学习笔记。",
    "计算方法与优化": "数值计算方法系统笔记：误差分析、非线性方程求根、线性方程组、插值与拟合、数值积分、矩阵特征值与常微分方程。",
    "数学竞赛": "数学竞赛入门十讲，从极限与连续起步，涵盖微分、积分、微分方程、级数与空间解析几何。",
    "概率论MIT": "MIT 6.041SC 概率论课程笔记：样本空间与公理、离散与一般随机变量、导出分布与卷积、条件期望、极限定理、伯努利与泊松过程、马尔可夫链、贝叶斯与经典统计推断。",
    "统计学完全教程": "Wasserman《All of Statistics》学习笔记：概率、随机变量与重要分布、数学期望与条件期望、不等式、收敛与大数定律、中心极限定理与 Delta 方法、统计推断与学习。",
    "计算机系统导论": "程序结构与执行、RISC-V 指令系统与处理器、存储层次与链接，附带 Vivado / Verilog 硬件设计入门笔记。",
    "深度学习": "深度学习课程笔记：线性回归、神经网络、损失函数、模型训练、梯度与初始化、正则化与模型评价。",
    "一些讲座": "讲座笔记与论文中文翻译：Functional Scaling Laws、Spend Less Fit Better 等深度学习方向前沿材料。",
    "大一下": "大一第二学期课程合集：工科数学分析、高等代数、机器学习、大数据解析与人工智能导引等。",
}


EMBED_RE = re.compile(r"!\[\[([^\[\]]+)\]\]")


def collect_embeds(files) -> set:
    """收集正文里 ![[图片]] 引用到的文件名（只看文件名，不管它在哪个目录）。"""
    refs = set()
    for f in files.documentation_pages():
        if is_raw(f):
            continue
        try:
            txt = f.content_string
        except OSError:
            continue
        for m in EMBED_RE.finditer(txt):
            target = m.group(1).split("|", 1)[0].rstrip("\\").strip().replace("\\", "/")
            refs.add(posixpath.basename(target))
    return refs


def is_raw(f, refs=frozenset()) -> bool:
    """判断文件是否位于「原始材料」目录中。

    例外：正文用 ![[...]] 真正引用到的图片要放行，否则站点会缺图
    （例如 统计学完全教程/原始材料/武大课件截图/ 下的配图）。
    """
    src = f.src_uri
    if "/原始材料/" not in "/" + src + "/":
        return False
    return (
        posixpath.splitext(src)[1].lower() not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
        or posixpath.basename(src) not in refs
    )


def on_files(files, config):
    """排除原始材料，生成分区入口、课程入口和首页统计。"""
    refs = collect_embeds(files)
    canvases = {}
    for file in files:
        if not file.src_uri.lower().endswith(".canvas") or is_raw(file) or not file.inclusion.is_included():
            continue
        try:
            nodes, edges = read_canvas(file)
        except (OSError, ValueError) as error:
            log.warning("无法读取画布 %s：%s", file.src_uri, error)
            continue
        if nodes:
            canvases[file.src_uri] = (file, nodes, edges)
            refs.update(posixpath.basename(target.replace("\\", "/"))
                        for target in canvas_image_references(nodes))
    files = Files(f for f in files if not is_raw(f, refs))
    published_files = [f for f in files if f.inclusion.is_included()]
    for canvas, nodes, edges in canvases.values():
        preview_path = f"{canvas.src_uri}.svg"
        if files.get_file_from_path(preview_path):
            continue
        preview = File.generated(config, preview_path, content="")
        preview.content_string, _ = render_canvas(
            nodes, edges, canvas_resolver(canvas, preview, files, published_files),
            title=canvas.name, prefix="canvas",
        )
        files.append(preview)
    pages = files.documentation_pages()
    by_destination = {f.dest_uri: f for f in pages}

    by_part = {}
    for f in pages:
        parts = f.src_uri.split("/")
        if len(parts) >= 3 and parts[0] in PARTITIONS:
            by_part.setdefault(parts[0], {}).setdefault(parts[1], []).append(f)

    partitions = {}
    for part in PARTITIONS:
        if part not in by_part:
            continue
        courses = {}
        for course, course_pages in by_part[part].items():
            dirname = f"{part}/{course}"
            index = by_destination.get(f"{dirname}/index.html")
            notes = [f for f in course_pages if f is not index]
            if index is None:
                index = File.generated(config, f"{dirname}/index.md", content="")
                index.content_string = build_course_index(course, index, notes)
                files.append(index)
            courses[course] = (index, len(notes))

        index = by_destination.get(f"{part}/index.html")
        if index is None:
            index = File.generated(config, f"{part}/index.md", content="")
            index.content_string = build_partition_index(part, index, courses)
            files.append(index)
        partitions[part] = (index, courses)

    home = by_destination.get("index.html")
    if home:
        home.content_string = render_home(home, partitions)
    return Files(sorted(files, key=file_sort_key))


def render_home(home, partitions):
    course_count = sum(len(courses) for _, courses in partitions.values())
    note_count = sum(count for _, courses in partitions.values() for _, count in courses.values())
    stats = ['<div class="hero-stats">']
    for count, label in (
        (len(partitions), "个分区"),
        (course_count, "个专题"),
        (note_count, "篇笔记"),
    ):
        stats.append(f'<div class="stat"><strong class="stat-num">{count}</strong>'
                     f'<span class="stat-label">{label}</span></div>')
    stats.append("</div>")

    cards = ['<div class="part-grid">']
    for part, (index, courses) in partitions.items():
        meta = PARTITIONS[part]
        count = sum(count for _, count in courses.values())
        cards.extend([
            f'<a class="part-card" href="{escape(index.url_relative_to(home))}">',
            f'  <span class="part-icon" aria-hidden="true">{escape(meta["icon"])}</span>',
            '  <span class="part-body">',
            f'    <strong class="part-name">{escape(part)}</strong>',
            f'    <span class="part-desc">{escape(meta["desc"])}</span>',
            f'    <span class="part-meta">{len(courses)} 个专题 · {count} 篇笔记'
            '<span class="card-arrow" aria-hidden="true">↗</span></span>',
            '  </span>',
            '</a>',
        ])
    cards.append("</div>")
    return (home.content_string
            .replace("<!-- home-stats -->", "\n".join(stats))
            .replace("<!-- home-partitions -->", "\n".join(cards)))


def build_partition_index(part, index, courses):
    """生成分区落地页：课程卡片入口。"""
    meta = PARTITIONS[part]
    lines = [f"# {part}", "", meta["desc"], "", '<div class="course-grid">']
    for course, (course_index, count) in courses.items():
        icon = COURSE_ICONS.get(course, "≡")
        desc = COURSE_DESCS.get(course, "")
        lines.append(f'<a class="course-card" href="{escape(course_index.url_relative_to(index))}">')
        lines.append(f'  <span class="course-icon" aria-hidden="true">{escape(icon)}</span>')
        lines.append("  <span class=\"course-body\">")
        lines.append(f'    <strong class="course-name">{escape(course)}</strong>')
        if desc:
            lines.append(f'    <span class="course-desc">{escape(desc)}</span>')
        lines.append(f'    <span class="course-meta">{count} 篇笔记'
                     '<span class="card-arrow" aria-hidden="true">↗</span></span>')
        lines.append("  </span>")
        lines.append("</a>")
    lines.append("</div>")
    if part == "算法与数据结构":
        lines.extend([
            "",
            "## 参考资料",
            "",
            "- [OI Wiki（原站）](https://oi-wiki.org/) 汇集算法竞赛常用知识，可按算法、数据结构和图论查阅。",
        ])
    return "\n".join(lines)


def competition_lesson_title(file):
    match = re.fullmatch(r"数学/数学竞赛/p0*(\d+) \d+ (.+)\.md", file.src_uri)
    if match:
        lesson, topic = match.groups()
        return f"P{lesson} {topic}"
    return None


def build_course_index(course, index, notes):
    """生成课程落地页 Markdown 内容。"""
    dirname = posixpath.dirname(index.src_uri)
    subdirs = {}
    topfiles = []
    for f in sorted(notes, key=file_sort_key):
        rel_src = f.src_uri[len(dirname) + 1:]
        rel_url = f.url_relative_to(index)
        subdir, separator, _ = rel_src.partition("/")
        if separator:
            subdirs.setdefault(subdir, rel_url)
        else:
            title = competition_lesson_title(f) or f.name.replace("_", " ").replace("-", " ")
            topfiles.append((title, rel_url))

    priority_kw = ("学习路线", "清单", "入门", "目录", "总览", "索引")
    featured = [entry for entry in topfiles if any(k in entry[0] for k in priority_kw)]
    other = [entry for entry in topfiles if entry not in featured]
    entries = [*featured, *subdirs.items(), *other]

    lines = [f"# {course}", ""]
    if desc := COURSE_DESCS.get(course):
        lines.extend([desc, ""])
    lines.extend([f"共 **{len(notes)}** 篇笔记。", ""])

    if entries:
        lines.extend(["## 快速入口", "", '<div class="course-list">'])
        for title, rel in entries:
            lines.append(f'<p><a href="{escape(rel)}"><strong>{escape(title)}</strong>'
                         '<span class="card-arrow" aria-hidden="true">→</span></a></p>')
        lines.append("</div>")

    return "\n".join(lines)


# ------------------------------------------------------------------ wikilink
# 正文里的 [[链接]] 由本钩子解析成 MkDocs 站内链接，支持四种写法：
#   [[路径/文件名]]                  → 目标文件
#   [[路径/文件名#小节]]              → 目标文件的指定小节
#   [[路径/文件名#小节|显示文本]]      → 同上，链接文字用显示文本
#   [[#小节]]                        → 当前页内锚点
# 前面加 `!` 即图片嵌入（![[图片.png]]），会按文件名在站内静态文件中查找。
# 目标可写库根相对路径，也可只写文件名；跨分区（笔记在根、站点在 docs/数学/ 下）也能对上。

WIKILINK_RE = re.compile(r"(?P<bang>!?)\[\[(?P<inner>.+?)\]\]")

# Obsidian callout：> [!note]- 标题（`-` 默认收起，`+` 默认展开，无标记为固定展开）
CALLOUT_RE = re.compile(r"^>\s*\[!(?P<kind>[A-Za-z]+)\](?P<fold>[-+]?)\s*(?P<title>.*)$")


def convert_callouts(markdown: str) -> str:
    """把 Obsidian 的折叠 callout 转成 pymdownx.details 的 ??? 块。

    笔记源文件里写 `> [!note]- 解答`，Obsidian 靠 callout 折叠；站点侧没有 callout
    语法，这里翻成 `??? note "解答"`，由 pymdownx.details 渲染成同样的折叠块。两边都合得上。
    """
    if "[!" not in markdown:
        return markdown
    lines = markdown.split("\n")
    out, i = [], 0
    while i < len(lines):
        m = CALLOUT_RE.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        kind = m.group("kind").lower()
        title = m.group("title").strip() or kind
        body = []
        i += 1
        while i < len(lines):
            cur = lines[i]
            if cur.startswith(">"):
                body.append(re.sub(r"^>\s?", "", cur))
                i += 1
                continue
            if cur.strip() == "":  # 引用块内部的空行：下一非空行仍是引用才继续
                j = i + 1
                while j < len(lines) and lines[j].strip() == "":
                    j += 1
                if j < len(lines) and lines[j].startswith(">"):
                    body.append("")
                    i += 1
                    continue
            break
        out.append('{} {} "{}"'.format("???+" if m.group("fold") == "+" else "???", kind, title))
        for b in body:
            out.append("    " + b if b.strip() else "")
        out.append("")
    return "\n".join(out)


def slugify(text: str, sep: str = "-") -> str:
    """复刻 mkdocs（markdown 的 toc 扩展）的锚点规则：删掉标点 → 小写 → 空白与连字符逐个换成 sep。

    规则由既有构建日志反推：标题「五、完整项目实战：分频器 + 跑马灯」的锚点是
    `#五完整项目实战分频器--跑马灯`（`+` 被删后留下两个空格，各自变成一个连字符），
    可见是逐个替换而非合并替换。
    """
    s = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]", sep, s)


def wiki_resolve(target: str, pool):
    """把 wikilink 的目标解析成 File：完整 src_path → 路径后缀 → 文件名，依次尝试。"""
    t = target.replace("\\", "/").strip().strip("/")
    if not t:
        return None
    for f in pool:  # 1) 完整 src_path（目标可带或不带扩展名）
        src = f.src_path.replace("\\", "/")
        if src == t or src == t + ".md":
            return f
    for f in pool:  # 2) src_path 后缀（笔记在根目录、站点在分区下时对得上）
        src = f.src_path.replace("\\", "/")
        if src.endswith("/" + t) or src.endswith("/" + t + ".md"):
            return f
    base = t.rsplit("/", 1)[-1]  # 3) 仅文件名
    for f in pool:
        if f.name == base or f.src_path.replace("\\", "/").rsplit("/", 1)[-1] == base:
            return f
    return None


def canvas_resolver(canvas, viewer, files, published_files):
    """Resolve real, published targets from either vault paths or canvas-relative paths."""
    def resolve(target):
        target = target.replace("\\", "/").strip()
        if not target:
            return ""
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(canvas.src_uri), target))
        partition = canvas.src_uri.partition("/")[0]
        vault_path = f"{partition}/{target.lstrip('/')}"
        file = (files.get_file_from_path(relative) or files.get_file_from_path(vault_path)
                or wiki_resolve(target, published_files))
        if file and file.inclusion.is_included():
            return file.url_relative_to(viewer)
        return ""

    return resolve


# 旧笔记的 Obsidian 注释可能还保留静态预览图片。
SITE_IMAGE_RE = re.compile(r"%%[ \t]*(!\[\[[^\]\n]+\]\]|!\[[^\]\n]*\]\([^\)\n]*\))[ \t]*%%")
CANVAS_SIZE = re.compile(r"\d{1,4}(?:x(\d{1,4}))?")


def on_page_markdown(markdown, page, config, files, **kwargs):
    """把 Obsidian 折叠 callout 转成 details 块、[[wikilink]] 转成站内相对链接。"""
    markdown = convert_callouts(markdown)
    markdown = SITE_IMAGE_RE.sub("", markdown)
    if "[[" not in markdown:
        return markdown
    try:
        pages = list(files.documentation_pages())
        media = [f for f in files if not f.is_documentation_page()]
    except Exception:
        return markdown

    def repl(m):
        # 表格里的别名分隔符按 Obsidian 约定写成 `\|`（避免被当成列分隔），这里统一还原
        inner = m.group("inner").replace("\\|", "|")
        text = None
        if "|" in inner and "#" not in inner.rsplit("|", 1)[1]:
            inner, text = inner.rsplit("|", 1)
        anchor = None
        if "#" in inner:
            inner, anchor = inner.split("#", 1)
        target = inner.strip()
        label = text or anchor or (target.rsplit("/", 1)[-1] or "链接")
        bang = m.group("bang")

        if target.lower().endswith(".canvas"):
            size = CANVAS_SIZE.fullmatch(text or "")
            label = text if text and not size else "打开画布"
            local = posixpath.normpath(posixpath.join(posixpath.dirname(page.file.src_uri), target))
            canvas = files.get_file_from_path(local) or wiki_resolve(target, media)
            if canvas is None:
                return label
            original = canvas.url_relative_to(page.file)
            preview = files.get_file_from_path(f"{canvas.src_uri}.svg")
            if preview is None:
                return f"[{label}](<{original}>)"
            preview_url = preview.url_relative_to(page.file)
            line_start = markdown.rfind("\n", 0, m.start()) + 1
            line_end = markdown.find("\n", m.end())
            if line_end == -1:
                line_end = len(markdown)
            if not bang or markdown[line_start:m.start()].strip() or markdown[m.end():line_end].strip():
                return f"[{label}](<{preview_url}>)"
            nodes, edges = read_canvas(canvas)
            published_files = [f for f in files if f.inclusion.is_included()]
            resolve = canvas_resolver(canvas, page.file, files, published_files)
            prefix = "canvas-" + blake2s(f"{page.file.src_uri}:{m.start()}".encode(),
                                        digest_size=6).hexdigest()
            svg, width = render_canvas(
                nodes, edges, resolve, title=canvas.name, prefix=prefix,
            )
            height = max(160, min(1440, int(size[1] or size[0]))) if size else 720
            return (
                '\n\n<figure class="canvas-embed">'
                f'<div class="canvas-viewport" role="region" aria-label="{escape(canvas.name)}"'
                f' tabindex="0" style="--canvas-width:{width}px;--canvas-height:{height}px">'
                f'{svg}</div><figcaption>'
                '<label class="canvas-zoom"><input type="checkbox"> 原尺寸</label>'
                f'<a href="{escape(preview_url)}" target="_blank" rel="noopener">放大查看</a>'
                f'<a href="{escape(original)}">原始画布</a>'
                '</figcaption></figure>\n\n'
            )

        if bang:  # ![[图片.png]]：按文件名找站内静态文件
            img = wiki_resolve(target, media)
            if img is None:  # 图片缺失（如被排除的原始材料）时保留原文，便于发现
                return m.group(0)
            return f"![{label}](<{get_relative_url(img.url, page.file.url)}>)"

        frag = "#" + slugify(anchor) if anchor else ""
        if not target:  # [[#小节]]：本页锚点
            return f"[{label}](<{frag}>)" if frag else m.group(0)
        f = wiki_resolve(target, pages)
        if f is None:  # 找不到目标就只留文字，避免出现死链
            return text or label
        return f"[{label}](<{get_relative_url(f.url, page.file.url) + frag}>)"

    try:
        return WIKILINK_RE.sub(repl, markdown)
    except Exception:
        return markdown


def on_nav(nav, config, files):
    for page in nav.pages:
        if page.file.src_uri == "index.md":
            page.title = "首页"
        elif title := competition_lesson_title(page.file):
            page.title = title

    # 按分区定义顺序重排顶级导航项（首页最前，分区按 PARTITIONS 顺序）
    def nav_key(item):
        title = (getattr(item, "title", "") or "").strip()
        if getattr(item, "is_page", False):
            return (0, title)
        for i, part in enumerate(PARTITIONS):
            if title == part:
                return (1, i)
        return (2, title)

    nav.items.sort(key=nav_key)
    return nav
