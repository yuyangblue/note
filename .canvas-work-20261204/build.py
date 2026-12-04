import codecs
import hashlib
import itertools
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image

WORK = Path(__file__).resolve().parent
VAULT = WORK.parent
COURSE = VAULT / "离散数学"
NOTES = COURSE / "笔记"
FIGURES = NOTES / "figures"
INDEX = COURSE / "00-索引.md"
HEADING = re.compile(r"^(#{1,3})[ \t]+(.+?)[ \t]*$")
FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})(.*)$")
INLINE_IMAGE = re.compile(r"!\[([^\]\n]*)\]\((figures/[^)\n]+)\)")
WIKI_IMAGE = re.compile(r"!\[\[([^\]\n]+?\.(?:png|jpe?g|webp|gif))(?:\|([^\]\n]+))?\]\]", re.I)
WIKI_LINK = re.compile(r"\[\[([^|\]\n]+)(?:\|[^\]\n]+)?\]\]")
OPENING = "**Canvas** · "
SECTION_OPEN = "> [!abstract]- 本节画布\n"
COLORS = ["4", "5", "6"]

IMAGE_HINTS = {
    "01": {3: "极小项极大项对比", 4: "证明序列例题", 5: "反证法"},
    "02": {1: "量词语义", 2: "量词次序", 3: "UG规则"},
    "03": {9: "有理数-对角线遍历"},
    "04": {5: "关系合成图示", 8: "Warshall示例"},
    "05": {8: "幂集哈斯图"},
    "06": {5: "函数三对照", 6: "逆函数条件"},
    "08": {7: "连通性三对照", 8: "Dijkstra完整例"},
    "09": {2: "哈夫曼编码树", 3: "三种遍历", 5: "MST割边引理"},
    "10": {2: "BFS二部图判别", 3: "交错路与增广路", 4: "欧拉判定",
           5: "哈密顿必要条件例", 6: "平面图欧拉公式"},
}


def vault_path(path):
    return path.relative_to(VAULT).as_posix()


def link(path, label, heading=None):
    target = vault_path(path)
    if path.suffix == ".md":
        target = target[:-3]
    if heading:
        target += "#" + heading
    return f"[[{target}|{label}]]"


def headings(lines):
    fence = None
    for index, line in enumerate(lines):
        fence_match = FENCE.match(line)
        if fence_match:
            marks, tail = fence_match.groups()
            if fence is None:
                fence = marks
                continue
            if marks[0] == fence[0] and len(marks) >= len(fence) and not tail.strip():
                fence = None
                continue
        match = HEADING.fullmatch(line)
        if fence is None and match:
            hashes, title = match.groups()
            yield index, len(hashes), title


def read_notes():
    definitions = {}
    for file in sorted(WORK.glob("cards*.txt")):
        for line in file.read_text(encoding="utf-8").splitlines():
            if line.startswith("@"):
                rows = definitions.setdefault(line[1:], [])
            elif line:
                cards = [tuple(part.split("|", 1)) for part in line.lstrip(">").split("~")]
                assert len(cards) == 3 and all(len(card) == 2 for card in cards), line
                rows.append((line.startswith(">"), cards))
    return definitions


def title_slug(title):
    slug = re.sub(r'[<>:"/\\|?*\[\]#^]', " ", title)
    return re.sub(r"\s+", "-", slug).strip(" .-")


def units(value):
    return sum(2 if unicodedata.east_asian_width(char) in "FWA" else 1 for char in value)


def card_height(value, width, minimum):
    letters_per_line = (width - 54) // 10
    lines = 0
    for line in value.splitlines():
        visible = WIKI_LINK.sub(lambda item: item[0][2:-2].split("|")[-1], line)
        lines += max(1, math.ceil(units(visible) / letters_per_line))
    return max(minimum, 48 + 26 * lines)


class Canvas:
    def __init__(self, path):
        self.path = path
        self.nodes = []
        self.edges = []

    def unique_id(self, name):
        return hashlib.blake2s(f"{vault_path(self.path)}::{name}".encode(), digest_size=8).hexdigest()

    def text(self, name, body, x, y, width, height, color=None):
        node = {"id": self.unique_id(name), "type": "text", "x": x, "y": y,
                "width": width, "height": height, "text": body}
        if color:
            node["color"] = color
        self.nodes.append(node)
        return node

    def picture(self, path, x, y, width, height):
        node = {"id": self.unique_id("illustration"), "type": "file", "file": vault_path(path),
                "x": x, "y": y, "width": width, "height": height}
        self.nodes.append(node)
        return node

    def connect(self, source, target, sides=("bottom", "top"), color=None):
        edge = {"id": self.unique_id(f'{source["id"]}=>{target["id"]}'),
                "fromNode": source["id"], "fromSide": sides[0],
                "toNode": target["id"], "toSide": sides[1], "toEnd": "arrow"}
        if color:
            edge["color"] = color
        self.edges.append(edge)

    def payload(self):
        return {"nodes": self.nodes, "edges": self.edges}


def image_candidates(body):
    positions = []
    for match in INLINE_IMAGE.finditer(body):
        positions.append((match.start(), NOTES / match[2], match[1]))
    for match in WIKI_IMAGE.finditer(body):
        original = match[1].replace("\\", "/")
        candidates = [VAULT / original, NOTES / original, FIGURES / Path(original).name]
        for candidate in candidates:
            if candidate.is_file():
                positions.append((match.start(), candidate, Path(original).stem))
                break
    return [(path, caption) for _, path, caption in sorted(positions) if path.is_file()]


def choose_image(section, chapter):
    pictures = image_candidates(section["body"])
    hint = IMAGE_HINTS.get(chapter, {}).get(section["number"])
    if hint:
        for path, caption in pictures:
            if hint in path.stem:
                return path, caption
    if pictures:
        return pictures[0]
    return None


def create_section(note, overview, section, chapter):
    canvas = Canvas(section["path"])
    headings_link = link(note, "打开本节正文", section["heading"])
    root = canvas.text("title", f'## {section["heading"]}\n\n'
                       f'{headings_link} · {link(overview, "章节总览")}',
                       432, 0, 696, 156, COLORS[0])
    bodies = [f"### {title}\n\n{body}" for title, body in section["cards"]]
    width = 480
    offsets = [0, 540, 1080]
    height = max(card_height(body, width, 212) for body in bodies)
    tiles = [canvas.text(f"concept-{index}", body, offsets[index], 242, width, height, COLORS[index])
             for index, body in enumerate(bodies)]
    if section["flow"]:
        canvas.connect(root, tiles[0])
        for previous, current in zip(tiles, tiles[1:]):
            canvas.connect(previous, current, ("right", "left"))
    else:
        for tile, color in zip(tiles, COLORS):
            canvas.connect(root, tile, color=color)

    below = 242 + height + 86
    chosen = choose_image(section, chapter)
    if chosen:
        path, caption = chosen
        with Image.open(path) as image:
            image_width, image_height = image.size
            image.verify()
        scale = min(780 / image_width, 480 / image_height, 1.3)
        shown_width, shown_height = round(image_width * scale), round(image_height * scale)
        image_x = 180
        canvas.picture(path, image_x, below, shown_width, shown_height)
        caption_text = f"### {caption.strip() or path.stem}\n\n{headings_link}"
        caption_x = image_x + shown_width + 70
        canvas.text("image-caption", caption_text, caption_x, below, 420,
                    card_height(caption_text, 420, 144), COLORS[0])
        below += max(shown_height, card_height(caption_text, 420, 144)) + 70

    anchors = [h for h in section["subheads"] if not re.search(r"[\[\]#|]", h)]
    if anchors:
        part_count = min(3, math.ceil(len(anchors) / 4))
        part_size = math.ceil(len(anchors) / part_count)
        for idx, start in enumerate(range(0, len(anchors), part_size)):
            items = anchors[start:start + part_size]
            body = "### 正文小标题\n\n" + "\n".join(f"- {link(note, title, title)}" for title in items)
            canvas.text(f"anchors-{idx}", body, offsets[idx], below, width, card_height(body, width, 140))
    return canvas


def create_overview(note, overview, chapter_title, plan, sections):
    canvas = Canvas(overview)
    description, *lanes = plan
    width = 474
    spacing = 58
    overall_width = len(lanes) * width + (len(lanes) - 1) * spacing
    banner_width = 750
    banner = f"## {chapter_title} · 章节总览\n\n{description}\n\n{link(note, '打开整章笔记')} · {link(INDEX, '课程索引')}"
    root_node = canvas.text("title", banner, (overall_width - banner_width) // 2, 0,
                            banner_width, card_height(banner, banner_width, 178), COLORS[0])
    covered = []
    for lane_index, (name, ordering, context) in enumerate(lanes):
        position = lane_index * (width + spacing)
        color = COLORS[lane_index]
        body = f"### {name}\n\n{context}"
        previous = canvas.text(f"lane-{lane_index}", body, position, 255, width, 127, color)
        canvas.connect(root_node, previous, color=color)
        next_y = 430
        for number in map(int, ordering.split(",")):
            section = sections[number - 1]
            covered.append(number)
            cue = " · ".join(title for title, _ in section["cards"])
            heading_link = link(note, "正文", section["heading"])
            canvas_link = link(section["path"], "小节画布")
            card_body = f'### {section["heading"]}\n\n{cue}\n\n{canvas_link} · {heading_link}'
            current = canvas.text(f"section-{number}", card_body, position, next_y,
                                  width, card_height(card_body, width, 175), color)
            canvas.connect(previous, current, color=color)
            previous = current
            next_y += current["height"] + 53
    assert sorted(covered) == list(range(1, len(sections) + 1)), overview
    return canvas


def read_markdown(path):
    raw = path.read_bytes()
    bom = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    newline = "\r\n" if b"\r\n" in raw else "\n"
    decoded = raw.decode("utf-8-sig")
    text = decoded.replace("\r\n", "\n")
    assert bom + text.replace("\n", newline).encode("utf-8") == raw
    return raw, text, bom, newline


def encode_markdown(text, bom, newline):
    return bom + text.replace("\n", newline).encode("utf-8")


def render_note(raw, sections, overview):
    lines = raw.split("\n")
    assert lines[0].startswith("# ") and OPENING not in raw
    index_links = [f'> - {link(section["path"], section["heading"])}' for section in sections]
    lead = "\n".join([OPENING + link(overview, "打开章节总览"), "", "> [!abstract]- 小节画布目录",
                      *index_links, ""])
    lines[2:2] = [lead, ""]
    added_at_start = 2
    for section in reversed(sections):
        i = section["line"] + added_at_start + 1
        assert lines[i - 1] == f'## {section["heading"]}', (section, lines[i - 1])
        relative_path = vault_path(section["path"])
        block = f'{SECTION_OPEN}> ![[{relative_path}]]'
        lines[i:i] = ["", block]
    final = "\n".join(lines)
    compare = final.replace(lead + "\n\n", "", 1)
    compare = re.sub(r"\n\n> \[!abstract\]- 本节画布\n> !\[\[[^\n]+\]\]", "", compare)
    assert compare == raw, "Existing Markdown content changed"
    return final


def render_index(raw, overviews, line_counts):
    lines = raw.split("\n")
    header = "| 篇 | 主题 | 教材位置 | 行数 |"
    i = lines.index(header)
    lines[i] += " 章节画布 |"
    lines[i + 1] += " --- |"
    for row_index, (stem, overview) in enumerate(overviews, start=i + 2):
        assert lines[row_index].startswith(f"| [{stem}]"), lines[row_index]
        original_columns, _ = lines[row_index].rsplit(" | ", 1)
        relative = overview.relative_to(COURSE).as_posix()
        lines[row_index] = f"{original_columns} | {line_counts[stem]} | [总览]({relative}) |"
    return "\n".join(lines)


def check_canvas(canvas, known, note_headings):
    nodes = canvas.nodes
    ids = {node["id"] for node in nodes}
    assert len(ids) == len(nodes), canvas.path
    edge_ids = {edge["id"] for edge in canvas.edges}
    assert len(edge_ids) == len(canvas.edges) and not (ids & edge_ids)
    for edge in canvas.edges:
        assert {edge["fromNode"], edge["toNode"]} <= ids
    for node in nodes:
        assert node["width"] > 0 and node["height"] > 0
        if node["type"] == "file":
            assert (VAULT / node["file"]).is_file()
        else:
            assert node["height"] >= card_height(node["text"], node["width"], 0), (canvas.path, node)
            check_links(node["text"], known, note_headings)
    for a, b in itertools.combinations(nodes, 2):
        overlap_x = min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"])
        overlap_y = min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"])
        assert overlap_x <= 0 or overlap_y <= 0, (canvas.path, a["id"], b["id"])


def check_links(value, known, note_headings):
    for match in WIKI_LINK.finditer(value):
        target, _, heading = match[1].partition("#")
        path = VAULT / target
        if not path.suffix == ".canvas":
            path = path.with_name(path.name + ".md")
        assert path in known or path.is_file(), path
        if heading:
            assert heading in note_headings.get(path, set()), (path, heading)


def main():
    plans = json.loads((WORK / "plans.json").read_text(encoding="utf-8"))
    cards_by_chapter = read_notes()
    canvas_files = {}
    note_files = {}
    note_headings = {}
    overviews = []
    original_bytes = {}
    chapter_details = []
    line_counts = {}
    for note in sorted(NOTES.glob("*.md")):
        chapter = note.stem.split("-", 1)[0]
        cards = cards_by_chapter.pop(chapter)
        raw_bytes, raw, bom, newline = read_markdown(note)
        original_bytes[note] = raw_bytes
        old_lines = raw.split("\n")
        positions = list(headings(old_lines))
        note_headings[note] = {title for _, _, title in positions}
        section_titles = [(i, title) for i, depth, title in positions if depth == 2]
        assert len(section_titles) == len(cards), (note, len(section_titles), len(cards))
        chapter_directory = NOTES / note.stem
        overview = chapter_directory / f"{note.stem}-总览.canvas"
        overviews.append((note.stem, overview))
        sections = []
        for count, ((line, title), (flow, contents)) in enumerate(zip(section_titles, cards), start=1):
            end = section_titles[count][0] if count < len(section_titles) else len(old_lines)
            section_idx = re.match(r"^(\d+(?:\.\d+)*)[. ]\s*(.+)$", title)
            if section_idx:
                number, topic = section_idx.groups()
                number = number.zfill(2) if number.isdigit() else number
                suffix = f"{number}-{title_slug(topic)}"
            else:
                suffix = title_slug(title)
            item = {
                "number": count, "heading": title, "line": line, "flow": flow, "cards": contents,
                "path": FIGURES / f"{chapter}-{suffix}.canvas",
                "body": "\n".join(old_lines[line + 1:end]),
                "subheads": [heading for i, depth, heading in positions if depth == 3 and line < i < end],
            }
            sections.append(item)
            assert item["path"] not in canvas_files, item["path"]
            canvas_files[item["path"]] = create_section(note, overview, item, chapter)
        chapter_title = "代数系统与群" if chapter == "07" else note.stem.split("-", 1)[1]
        canvas_files[overview] = create_overview(note, overview, chapter_title, plans[chapter], sections)
        updated = render_note(raw, sections, overview)
        for section in sections:
            assert updated.count(vault_path(section["path"])) == 2, section["path"]
        assert updated.count(SECTION_OPEN) == len(sections)
        note_files[note] = encode_markdown(updated, bom, newline)
        line_counts[note.stem] = len(updated.splitlines())
        chapter_details.append((chapter_title, len(sections)))
    assert not cards_by_chapter, cards_by_chapter

    raw_bytes, raw, bom, newline = read_markdown(INDEX)
    original_bytes[INDEX] = raw_bytes
    revised_index = render_index(raw, overviews, line_counts)
    note_files[INDEX] = encode_markdown(revised_index, bom, newline)
    known = set(canvas_files) | set(note_files)
    for canvas in canvas_files.values():
        check_canvas(canvas, known, note_headings)
    for path, content in note_files.items():
        for line in content.decode("utf-8-sig").splitlines():
            if ".canvas" in line:
                check_links(line, known, note_headings)
                if path == INDEX:
                    relative = re.search(r"\[总览\]\(([^)]+\.canvas)\)", line)[1]
                    assert path.parent / relative in known, line
    for canvas in canvas_files:
        assert not canvas.exists(), f"Would overwrite existing Canvas: {canvas}"
    payloads = {path: (json.dumps(canvas.payload(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
                for path, canvas in canvas_files.items()}
    if "--write" in sys.argv:
        for path, content in original_bytes.items():
            assert path.read_bytes() == content, f"Markdown changed while building: {path}"
        for folder in {path.parent for path in canvas_files}:
            folder.mkdir(exist_ok=True)
        for path, content in payloads.items():
            with path.open("xb") as output:
                output.write(content)
        for path, content in note_files.items():
            path.write_bytes(content)
        for path, content in (payloads | note_files).items():
            assert path.read_bytes() == content, path

    images = sum(node["type"] == "file" for canvas in canvas_files.values() for node in canvas.nodes)
    print(json.dumps({"applied": "--write" in sys.argv, "chapters": chapter_details,
                      "canvases": len(canvas_files), "illustrated": images,
                      "markdown": len(note_files)}, ensure_ascii=False))


if __name__ == "__main__":
    main()