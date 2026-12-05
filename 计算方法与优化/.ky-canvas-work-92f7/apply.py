
import hashlib
import json
import sys
import tempfile
from pathlib import Path

root=Path.cwd().resolve()
stage=Path(sys.argv[1]).resolve()
manifest=json.loads((stage/"manifest.json").read_text(encoding="utf-8"))
assert root==Path(manifest["root"]).resolve() and root.name=="计算方法与优化"
plan=manifest["outputs"]
retired=manifest["retire"]
assert not set(plan).intersection(retired)
backup=stage/"backup"
def digest(data):
    return hashlib.sha256(data).hexdigest()
def verified_relative(root,relative):
    destination=(root/relative).resolve()
    assert destination.is_relative_to(root) and destination!=root,destination
    return destination
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".ky-canvas-",suffix=".tmp",delete=False) as handle:
        handle.write(data)
    temp=Path(handle.name)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
all_files={}
for relative,expected in {**plan,**retired}.items():
    path=verified_relative(root,relative)
    existing=path.read_bytes() if path.is_file() else None
    assert (digest(existing) if existing is not None else None)==expected, f"Changed while reviewing: {path}"
    if existing is not None:
        holding=verified_relative(backup,relative)
        holding.parent.mkdir(parents=True,exist_ok=True)
        holding.write_bytes(existing)
    all_files[relative]=path

written=[]
removed=[]
try:
    for relative in plan:
        path=all_files[relative]
        staged=verified_relative(stage/"project",relative)
        data=staged.read_bytes()
        atomic(path,data)
        written.append((relative,digest(data)))
        assert path.read_bytes()==data, f"Unable to verify written bytes: {path}"
    for relative in retired:
        path=all_files[relative]
        assert digest(path.read_bytes())==retired[relative],path
        assert path.suffix==".canvas" and path.parent.name=="figures",path
        path.unlink()
        removed.append(relative)
    for chapter in root.iterdir():
        if not chapter.is_dir() or not chapter.name.startswith("第") or "章-" not in chapter.name:
            continue
        notes=list(chapter.glob("*.md"))
        assert len(list(chapter.glob("*.canvas")))==1,chapter
        for note in notes:
            assert (chapter/"figure"/(note.stem+".canvas")).is_file(),note
            assert (chapter/"figure"/(note.stem+"-导图.png")).is_file(),note
            intro="\n".join(note.read_text(encoding="utf-8-sig").splitlines()[:8])
            assert "打开 Canvas" in intro and "正文跳转" in intro and "-导图.png]]" in intro,note
    assert all(not all_files[relative].exists() for relative in retired)
except Exception:
    for relative in removed:
        path=all_files[relative]
        if not path.exists():
            atomic(path,(backup/relative).read_bytes())
    for relative,written_hash in reversed(written):
        path=all_files[relative]
        if path.is_file() and digest(path.read_bytes())==written_hash:
            old=backup/relative
            if old.is_file():
                atomic(path,old.read_bytes())
            else:
                path.unlink()
    raise
print(json.dumps({"saved":len(written),"relocated":len(removed),"verified":True},ensure_ascii=False))

