# -*- coding: utf-8 -*-
"""把 index.html 里引用的 img/*.jpg、audio/*.mp3 全部内联成 data URI，
输出可直接上传/发布的单文件 case-escape-v3-standalone.html。
改完 index.html 后跑一次：python build_standalone.py
"""
import io, os, re, base64

SRC = "index.html"
OUT = "case-escape-v3-standalone.html"


def datauri(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".jpg", ".jpeg"):
        mime = "image/jpeg"
    elif ext == ".mp3":
        mime = "audio/mpeg"
    elif ext == ".png":
        mime = "image/png"
    else:
        mime = "application/octet-stream"
    b = base64.b64encode(open(path, "rb").read()).decode()
    return "data:%s;base64,%s" % (mime, b)


def main():
    s = io.open(SRC, encoding="utf-8").read()
    # 运行时拼出来的音频路径：voice("id") / voice:"id" -> 注入 AUDIO_DATA 映射
    vids = sorted(set(re.findall(r'voice:\s*"([A-Za-z0-9_\-]+)"', s) +
                      re.findall(r'voice\(\s*"([A-Za-z0-9_\-]+)"', s)))
    s = s.replace('var a=new Audio("audio/"+id+".mp3");',
                  'var a=new Audio((window.AUDIO_DATA&&window.AUDIO_DATA[id])||("audio/"+id+".mp3"));')
    refs = sorted(set(re.findall(r'(?:img|audio)/[A-Za-z0-9_\-\.]+\.(?:jpg|mp3|png)', s)))
    for v in vids:
        p = "audio/%s.mp3" % v
        if os.path.exists(p):
            refs = sorted(set(refs + [p]))
        else:
            raise SystemExit("missing voice file: %s" % p)
    missing = [p for p in refs if not os.path.exists(p)]
    if missing:
        raise SystemExit("missing files: %r" % missing)
    for p in refs:
        s = s.replace(p, datauri(p))
    if vids:
        amap = "window.AUDIO_DATA={%s};" % ",".join(
            '"%s":"%s"' % (v, datauri("audio/%s.mp3" % v)) for v in vids)
        s = s[:s.rfind("</script>")] + amap + "\n" + s[s.rfind("</script>"):]
    left = re.findall(r'(?:img|audio)/[A-Za-z0-9_\-\.]+\.(?:jpg|mp3|png)', s)
    if left:
        raise SystemExit("unresolved refs: %d" % len(left))
    io.open(OUT, "w", encoding="utf-8", newline="").write(s)
    print("inlined %d files (%d voices) -> %s (%.2f MB)" % (
        len(refs), len(vids), OUT, os.path.getsize(OUT) / 1048576.0))


if __name__ == "__main__":
    main()
