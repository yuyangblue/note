import json
import re
import shutil

from build import Canvas, COURSE, INDEX, NOTES, VAULT, WORK, check_canvas, headings

notes = sorted(NOTES.glob("*.md"))
targets = {note: {title for _, _, title in headings(note.read_text(encoding="utf-8-sig").splitlines())}
           for note in notes}
canvases = sorted(NOTES.rglob("*.canvas"))
assert len(canvases) == 99
assert sum(path.parent.name == "figures" for path in canvases) == 89
for path in canvases:
    data = json.loads(path.read_text(encoding="utf-8"))
    canvas = Canvas(path)
    canvas.nodes = data["nodes"]
    canvas.edges = data["edges"]
    check_canvas(canvas, set(canvases), targets)

for note in notes:
    lines = note.read_text(encoding="utf-8-sig").splitlines()
    assert lines[2].startswith("**Canvas**")
    for i, level, title in headings(lines):
        if level == 2:
            assert lines[i+2] == "> [!abstract]- 本节画布", (note, title)
            embed = re.fullmatch(r"> !\[\[([^]]+\.canvas)\]\]", lines[i+3])
            assert embed and (VAULT / embed[1]).is_file(), (note, title)
            assert sum(f"[[{embed[1]}|" in line for line in lines[:i]) == 1

site_work = WORK / "site-check"
source = site_work / "docs" / "数学" / COURSE.name
source.mkdir(parents=True, exist_ok=False)
for file in [INDEX, *notes, *canvases, *sorted((NOTES / "figures").glob("*.png")),
             *sorted((NOTES / "figures").glob("*.jpeg")), *sorted((COURSE / "题目").glob("*.md"))]:
    target = source / file.relative_to(COURSE)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(file, target)
for file in [VAULT / "mkdocs.yml", VAULT / "hooks" / "exclude_raw.py"]:
    target = site_work / file.relative_to(VAULT)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(file, target)

print("Verified 99 Canvas JSON files, all note entry points, heading links, media paths and card bounds.")