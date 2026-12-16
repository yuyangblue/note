"""Render published JSON Canvas layouts as SVG."""

import json
import math
import re
from html import escape
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from xml.etree import ElementTree

from markdown import markdown


IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif"}
NODE_TYPES = {"text", "file", "link", "group"}
COLORS = dict(zip("123456", ("#ed796e", "#e99a56", "#d7ae47", "#71aa79", "#60aeba", "#a28bd8")))
SIDES = {
    "top": (0.5, 0, 0, -1),
    "right": (1, 0.5, 1, 0),
    "bottom": (0.5, 1, 0, 1),
    "left": (0, 0.5, -1, 0),
}
WIKI_LINK = re.compile(r"!?\[\[([^\]\n]+)\]\]")

SVG_STYLE = """
.obsidian-canvas {
  --canvas-paper: var(--paper, #f5f3ea);
  --canvas-card: var(--paper-raised, #fffdf8);
  --canvas-ink: var(--md-default-fg-color, #1e2b23);
  --canvas-line: var(--md-default-fg-color--lighter, #708071);
  font-family: system-ui, 'Microsoft YaHei', sans-serif;
}
@media (prefers-color-scheme: dark) {
  .obsidian-canvas {
    --canvas-paper: var(--paper, #212a23);
    --canvas-card: var(--paper-raised, #1d2620);
    --canvas-ink: var(--md-default-fg-color, #edece1);
    --canvas-line: var(--md-default-fg-color--lighter, #93a694);
  }
}
.obsidian-canvas .canvas-text {
  box-sizing: border-box;
  width: 100%;
  height: 100%;
  padding: 12px 15px;
  overflow: auto;
  overflow-wrap: anywhere;
  color: var(--canvas-ink);
  font: 17px/1.4 system-ui, 'Microsoft YaHei', sans-serif;
  user-select: text;
}
.obsidian-canvas .canvas-text > :first-child { margin-top: 0; }
.obsidian-canvas .canvas-text > :last-child { margin-bottom: 0; }
.obsidian-canvas .canvas-text :is(p, ul, ol, pre) { margin: 0 0 .45em; }
.obsidian-canvas .canvas-text :is(h1, h2, h3, h4, h5, h6) {
  color: inherit;
  font: 700 1.1em/1.3 system-ui, 'Microsoft YaHei', sans-serif;
  margin: .35em 0;
  padding: 0;
  border: 0;
}
.obsidian-canvas .canvas-text a { color: inherit; text-decoration: underline; }
.obsidian-canvas .canvas-text pre { white-space: pre-wrap; }
"""


def read_canvas(file):
    """Keep valid nodes, including fractional coordinates produced by Obsidian tools."""
    doc = json.loads(file.content_bytes.decode("utf-8-sig"))
    if not isinstance(doc, dict):
        raise ValueError("expected a canvas object")
    nodes = doc.get("nodes", [])
    edges = doc.get("edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("expected node and edge arrays")
    nodes = [
        node for node in nodes if isinstance(node, dict)
        and isinstance(node.get("id"), str)
        and isinstance(node.get("type"), str)
        and node["type"] in NODE_TYPES
        and all(
            type(node.get(key)) in (int, float) and abs(node[key]) <= 10_000_000
            for key in ("x", "y", "width", "height")
        )
        and node["width"] > 0 and node["height"] > 0
    ]
    return nodes, [edge for edge in edges if isinstance(edge, dict)]


def canvas_image_references(nodes):
    for node in nodes:
        for key in ("file", "background"):
            path = node.get(key)
            if isinstance(path, str) and PurePosixPath(path).suffix.lower() in IMAGE_TYPES:
                yield path


def color(value):
    if isinstance(value, str):
        if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            return value
        if value in COLORS:
            return COLORS[value]
    return "var(--canvas-line)"


def bounds(node):
    return node["x"], node["y"], node["width"], node["height"]


def side_point(node, side, other):
    x, y, width, height = bounds(node)
    if not isinstance(side, str) or side not in SIDES:
        other_x, other_y, other_width, other_height = bounds(other)
        dx = other_x + other_width / 2 - (x + width / 2)
        dy = other_y + other_height / 2 - (y + height / 2)
        if abs(dx / width) >= abs(dy / height):
            side = "right" if dx >= 0 else "left"
        else:
            side = "bottom" if dy >= 0 else "top"
    px, py, dx, dy = SIDES[side]
    return x + width * px, y + height * py, dx, dy


def render_edge(edge, nodes, marker):
    source_id, target_id = edge.get("fromNode"), edge.get("toNode")
    if not isinstance(source_id, str) or not isinstance(target_id, str):
        return ""
    source, target = nodes.get(source_id), nodes.get(target_id)
    if source is None or target is None:
        return ""
    x, y, dx, dy = side_point(source, edge.get("fromSide"), target)
    tx, ty, tdx, tdy = side_point(target, edge.get("toSide"), source)
    length = min(240, max(24, math.hypot(tx - x, ty - y) / 2))
    cx, cy = x + dx * length, y + dy * length
    tcx, tcy = tx + tdx * length, ty + tdy * length
    start = f' marker-start="url(#{marker})"' if edge.get("fromEnd") == "arrow" else ""
    end = f' marker-end="url(#{marker})"' if edge.get("toEnd", "arrow") == "arrow" else ""
    path = (f'<path d="M{x} {y} C{cx} {cy} {tcx} {tcy} {tx} {ty}"'
            f' fill="none" stroke="{color(edge.get("color"))}" stroke-width="2"{start}{end}/>')
    label = edge.get("label")
    if isinstance(label, str) and label:
        mx = (x + 3 * cx + 3 * tcx + tx) / 8
        my = (y + 3 * cy + 3 * tcy + ty) / 8 - 5
        path += (f'<text x="{mx}" y="{my}" fill="var(--canvas-ink)" text-anchor="middle"'
                 f' font-size="14">{escape(label)}</text>')
    return path


def web_url(value):
    """Only allow ordinary external links from authored canvas text."""
    if not isinstance(value, str):
        return ""
    try:
        parsed = urlsplit(value)
    except ValueError:
        return ""
    return value if parsed.scheme in {"http", "https"} and parsed.netloc else ""


def text_content(text, resolve):
    if not isinstance(text, str):
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    local_links = set()

    def wiki(match):
        target, _, label = match[1].partition("|")
        path, _, fragment = target.partition("#")
        href = resolve(path)
        if not href:
            return label or target
        if fragment:
            href += f"#{fragment}"
        local_links.add(href)
        return f"[{label or PurePosixPath(path).stem}](<{href}>)"

    # Escape authored HTML before enabling Markdown and known site links.
    source = WIKI_LINK.sub(wiki, escape(text, quote=False))
    root = ElementTree.Element("div")
    try:
        root = ElementTree.fromstring(f'<div>{markdown(source, extensions=["fenced_code", "tables"])}</div>')
    except ElementTree.ParseError:
        root.text = text
    root.attrib.update({"xmlns": "http://www.w3.org/1999/xhtml", "class": "canvas-text"})
    for element in root.iter():
        if element.tag == "a" and element.get("href") not in local_links and not web_url(element.get("href")):
            element.attrib.pop("href", None)
        if element.tag == "img":
            element.tag = "span"
            element.text = element.get("alt", "")
            element.attrib.clear()
    return ElementTree.tostring(root, encoding="unicode")


def image_markup(href, node, fit="xMidYMid meet"):
    x, y, width, height = bounds(node)
    return (f'<image href="{escape(href)}" x="{x}" y="{y}" width="{width}"'
            f' height="{height}" preserveAspectRatio="{fit}"/>')


def render_node(node, resolve, prefix, index):
    x, y, width, height = bounds(node)
    kind = node["type"]
    stroke = color(node.get("color"))
    if kind == "group":
        background = node.get("background")
        href = (resolve(background) if isinstance(background, str)
                and PurePosixPath(background).suffix.lower() in IMAGE_TYPES else "")
        panel = (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="12"'
                 f' fill="{stroke}" fill-opacity=".10" stroke="{stroke}" stroke-opacity=".5"/>')
        if href:
            layout = node.get("backgroundStyle")
            if layout == "repeat":
                pattern = f"{prefix}-group-{index}"
                tile = min(width, height, 240)
                panel += (f'<defs><pattern id="{pattern}" patternUnits="userSpaceOnUse" '
                          f'width="{tile}" height="{tile}"><image href="{escape(href)}" '
                          f'width="{tile}" height="{tile}"/></pattern></defs>'
                          f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="url(#{pattern})"/>')
            else:
                panel += image_markup(href, node, "xMidYMid slice" if layout == "cover" else "xMidYMid meet")
        label = node.get("label", "")
        if isinstance(label, str) and label:
            panel += (f'<text x="{x + 7}" y="{y - 9}" fill="var(--canvas-ink)"'
                      f' font-size="18" font-weight="650">{escape(label)}</text>')
        return panel

    panel = (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="10"'
             f' fill="var(--canvas-card)" stroke="{stroke}" stroke-width="2"/>')
    href = ""
    if kind == "file":
        file = node.get("file", "")
        file = file if isinstance(file, str) else ""
        href = resolve(file)
        if href and PurePosixPath(file).suffix.lower() in IMAGE_TYPES:
            return panel + image_markup(href, node)
        text = PurePosixPath(file).name
        subpath = node.get("subpath", "")
        if href and isinstance(subpath, str) and subpath.startswith("#"):
            href += subpath
    elif kind == "link":
        text = href = web_url(node.get("url"))
    else:
        text = node.get("text", "")

    if kind == "text":
        contents = text_content(text, resolve)
    else:
        label = f'<a href="{escape(href)}">{escape(text)}</a>' if href else escape(text)
        contents = f'<div xmlns="http://www.w3.org/1999/xhtml" class="canvas-text">{label}</div>'
    return (panel + f'<foreignObject x="{x}" y="{y}" width="{width}" height="{height}">'
            + contents + '</foreignObject>')


def render_canvas(nodes, edges, resolve, *, title, prefix):
    """Return SVG markup and the native canvas width for the article viewport."""
    padding = 44
    left = min(node["x"] for node in nodes) - padding
    top = min(node["y"] for node in nodes) - padding
    width = math.ceil(max(node["x"] + node["width"] for node in nodes) - left + padding)
    height = math.ceil(max(node["y"] + node["height"] for node in nodes) - top + padding)
    marker = f"{prefix}-arrow"
    by_id = {node["id"]: node for node in nodes}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" class="obsidian-canvas"'
        f' width="{width}" height="{height}" viewBox="{left} {top} {width} {height}"'
        f' role="group" aria-label="{escape(title)}">',
        f'<title>{escape(title)}</title>',
        f"<style>{SVG_STYLE}</style>",
        f'<defs><marker id="{marker}" markerWidth="7" markerHeight="7" refX="6" refY="3.5"'
        ' orient="auto-start-reverse"><path d="M0 0 L7 3.5 L0 7z" fill="context-stroke"/></marker></defs>',
        f'<rect x="{left}" y="{top}" width="{width}" height="{height}" fill="var(--canvas-paper)"/>',
    ]
    parts.extend(render_node(node, resolve, prefix, index)
                 for index, node in enumerate(nodes) if node["type"] == "group")
    parts.extend(render_edge(edge, by_id, marker) for edge in edges)
    parts.extend(render_node(node, resolve, prefix, index)
                 for index, node in enumerate(nodes) if node["type"] != "group")
    parts.append("</svg>")
    return "".join(parts), width
