"""鲸鱼娘桌宠 · 启动器

窗口层：pywebview（Windows 走系统 Edge WebView2）+ 透明无边框 + 置顶
托盘：pystray
素材：CC BY-NC-SA 4.0，仅限非商业自用，署名见 AUTHORS.md
"""
import ctypes
import ctypes.wintypes
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from pathlib import Path

import webview

try:
    import schedule_import
except Exception:                       # 导入器坏了也不能拖垮桌宠本体
    schedule_import = None
try:
    import whu_import
except Exception:                       # 武大课表归一化同理
    whu_import = None

def _res_dir() -> Path:
    """资源根目录。

    打包后（PyInstaller onedir）数据在 _internal 下，即 sys._MEIPASS；
    源码运行时就是 main.py 所在目录。
    """
    meipass = getattr(sys, "_MEIPASS", None)
    return Path(meipass) if meipass else Path(__file__).resolve().parent


BASE = _res_dir()
INDEX = BASE / "index.html"
ICON = BASE / "assets" / "model" / "icon.png"


def _app_dir() -> Path:
    """配置 / 存档目录。

    默认：%APPDATA%/WhalePet（按 Windows 用户隔离，装 Program Files 也能写）。
    便携版：exe 同目录放一个空的 `portable.mode` 文件，数据就改存 exe 旁边的
    `data/`——整个文件夹拷到别的电脑，待办、打卡、皮肤、窗口位置都跟着走。
    第一次切便携模式会把旧的用户目录数据复制过来，不会丢档。
    """
    if getattr(sys, 'frozen', False):
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / 'portable.mode').exists():
            d = exe_dir / 'data'
            try:
                d.mkdir(parents=True, exist_ok=True)
                if sys.platform == 'win32':
                    old_root = os.environ.get('APPDATA') or os.path.expanduser('~')
                else:
                    old_root = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
                old = Path(old_root) / 'WhalePet'
                for name in ('data.json', 'state.json'):
                    src, dst = old / name, d / name
                    if src.exists() and not dst.exists():
                        try:
                            dst.write_bytes(src.read_bytes())
                        except Exception:
                            pass
            except Exception:
                pass
            return d
    if sys.platform == "win32":
        root = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        root = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    d = Path(root) / "WhalePet"
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return d


STATE = _app_dir() / "state.json"

# 当前版本：打包脚本会把同一串写到 exe 旁边的 version.json，更新时用来认包
APP_VERSION = "v117"

UPD_DIR = _app_dir() / "update"
UPD_STAGE = UPD_DIR / "staging"


def _install_dir() -> Path:
    """程序目录（exe 所在）；源码运行时是 main.py 所在目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _ver_key(v):
    """把 v108 / 108 / 1.2.3 统一成可比较的元组。"""
    nums = re.findall(r"\d+", str(v or ""))
    return tuple(int(x) for x in nums[:3]) if nums else (0,)


def _read_pkg_version(root: Path) -> str:
    for p in (root / "version.json", root / "_internal" / "version.json"):
        try:
            if p.exists():
                return str(json.loads(p.read_text(encoding="utf-8")).get("version") or "")
        except Exception:
            pass
    return ""


def _pkg_root(root: Path):
    """zip 里有时多套一层文件夹，这里找出真正带 exe 的那层。"""
    if (root / "鲸鱼娘.exe").exists():
        return root
    try:
        for p in root.iterdir():
            if p.is_dir() and (p / "鲸鱼娘.exe").exists():
                return p
    except Exception:
        pass
    return None


def _stage_pkg(zip_path: Path):
    """解压更新包到 staging 并校验，返回给前端的描述。"""
    try:
        if not zip_path or not zip_path.exists():
            return {"ok": False, "err": "找不到这个更新包"}
        if zip_path.stat().st_size < 1024 * 1024:
            return {"ok": False, "err": "包只有 %d KB，不像完整安装包（应该十几 MB）"
                    % max(1, zip_path.stat().st_size // 1024)}
        shutil.rmtree(UPD_STAGE, ignore_errors=True)
        UPD_STAGE.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(str(zip_path)) as z:
            for n in z.namelist():
                if n.startswith("/") or ".." in Path(n).parts:
                    return {"ok": False, "err": "包里有可疑路径，已拒绝"}
            z.extractall(str(UPD_STAGE))
        root = _pkg_root(UPD_STAGE)
        if root is None:
            return {"ok": False, "err": "包里没找到「鲸鱼娘.exe」，确认选的是便携版 zip"}
        if not (root / "_internal").exists():
            return {"ok": False, "err": "包不完整（缺 _internal 目录），重新下一次"}
        files = [f for f in root.rglob("*") if f.is_file()]
        return {"ok": True, "version": _read_pkg_version(root) or "未知版本",
                "size": sum(f.stat().st_size for f in files), "count": len(files),
                "root": str(root)}
    except zipfile.BadZipFile:
        return {"ok": False, "err": "这不是一个有效的 zip"}
    except Exception as e:
        return {"ok": False, "err": "解包失败：%r" % (e,)}


UPD_PS1 = r"""
param([int]$ProcId,[string]$Stage,[string]$Target,[string]$Exe,[string]$Log)
$ErrorActionPreference = "Continue"
# 结果日志只留一行最终结论（前端按首行 OK/FAIL 判断）；过程记到 trace 里便于排查。
$Trace = Join-Path (Split-Path -Parent $Log) "apply_trace.txt"
function Trace([string]$s) { try { Add-Content -LiteralPath $Trace -Value $s -Encoding UTF8 } catch {} }
function Verdict([string]$s) { try { Set-Content -LiteralPath $Log -Value $s -Encoding UTF8 } catch {} }
try {
  Trace ("START " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " pid=" + $ProcId)
  # 等旧进程真的退出：它退出前 _internal 里的 dll 还锁着，抢着覆盖会失败。
  # 这里用轮询而不是 Wait-Process -Timeout，免得撞上 PowerShell 版本差异。
  $waited = 0.0
  while ($waited -lt 90) {
    if (-not (Get-Process -Id $ProcId -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Milliseconds 400
    $waited += 0.4
  }
  Trace ("old gone after " + [math]::Round($waited, 1) + "s")
  Start-Sleep -Milliseconds 800
  $ok = $false; $code = 0
  for ($i = 0; $i -lt 8; $i++) {
    robocopy $Stage $Target /E /R:2 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    $code = $LASTEXITCODE
    Trace ("robocopy try " + ($i + 1) + " -> " + $code)
    if ($code -lt 8) { $ok = $true; break }
    Start-Sleep -Seconds 2
  }
  if ($ok) { Verdict ("OK " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss")) }
  else     { Verdict ("FAIL robocopy=" + $code) }
  if ($ok) { Start-Process -FilePath $Exe -WorkingDirectory $Target }
  if ($ok) {
    Remove-Item -LiteralPath $Stage -Recurse -Force -ErrorAction SilentlyContinue
    # staging 目录本身也顺手清掉，别在 update 里留个空壳
    $parent = Split-Path -Parent $Stage
    if ($parent -and (Test-Path -LiteralPath $parent) -and -not (Get-ChildItem -LiteralPath $parent -Force -ErrorAction SilentlyContinue)) {
      Remove-Item -LiteralPath $parent -Force -ErrorAction SilentlyContinue
    }
  }
  Trace "DONE"
} catch {
  Trace ("ERROR " + $_.Exception.Message)
  Verdict ("ERROR " + $_.Exception.Message)
} finally {
  Remove-Item -LiteralPath $MyInvocation.MyCommand.Path -Force -ErrorAction SilentlyContinue
}
"""


def _apply_update(root: Path) -> dict:
    """写一份「等进程退出 → 覆盖 → 重启」的 PowerShell，并以脱离进程方式拉起。"""
    target = _install_dir()
    exe = target / "鲸鱼娘.exe"
    if not exe.exists():
        return {"ok": False, "err": "当前目录里没有 鲸鱼娘.exe，像是源码运行，不能自更新"}
    UPD_DIR.mkdir(parents=True, exist_ok=True)
    ps = UPD_DIR / "apply_update.ps1"
    ps.write_text(UPD_PS1.strip() + "\n", encoding="utf-8-sig")
    log = UPD_DIR / "last_result.txt"
    try:
        log.unlink()
    except Exception:
        pass
    # 注意：这里绝对不能用 DETACHED_PROCESS —— 脱开控制台后 powershell.exe 会
    # 一声不响地立刻退出（rc=0，脚本一行都不执行）。CREATE_NO_WINDOW 就能既不弹
    # 黑框又把活干完；再单独开一个进程组，避免和本程序共用控制台信号。
    ps_exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if not ps_exe.exists():
        ps_exe = Path("powershell.exe")
    try:
        subprocess.Popen(
            [str(ps_exe), "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-WindowStyle", "Hidden", "-File", str(ps),
             "-ProcId", str(os.getpid()), "-Stage", str(root),
             "-Target", str(target), "-Exe", str(exe), "-Log", str(log)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
            close_fds=True)
    except Exception as e:
        return {"ok": False, "err": "起不来更新程序：%r" % (e,)}
    return {"ok": True}



def _dbg(msg):
    """调试日志：写到 %APPDATA%/WhalePet/debug.log，打包后也能看。

    超过 256KB 轮转一代（debug.log.1），常驻程序不能无限攒日志。
    """
    try:
        p = _app_dir() / "debug.log"
        try:
            if p.exists() and p.stat().st_size > 256 * 1024:
                bak = p.with_name("debug.log.1")
                if bak.exists():
                    bak.unlink()
                p.rename(bak)
        except Exception:
            pass
        with open(p, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))
    except Exception:
        pass


def _dump_net_diag(tag=''):
    """把登录窗口见过的请求清单落到本地，方便事后定位课表接口。

    只写 URL（query 值打码）+ method + header 名字，**不写任何 header 值/cookie/密码**。
    """
    try:
        seen, reqs = set(), []
        for r in reversed(_NET_REQS):
            u = re.sub(r'([?&][^=]*=)[^&]*', r'\1***', str(r.get('u') or ''))
            if u in seen:
                continue
            seen.add(u)
            reqs.append({'u': u[:220], 'm': str(r.get('m') or 'GET'),
                         'h': sorted(str(k).lower() for k in (r.get('h') or {}))})
        out = {'tag': tag, 'time': time.strftime('%Y-%m-%d %H:%M:%S'),
               'count': len(_NET_REQS), 'reqs': reqs[:200]}
        (_app_dir() / 'zhlj_net_diag.json').write_text(
            json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    except Exception:
        pass


def get_dpi_scale():
    """读显示器缩放比（1.0 / 1.5 / 2.0）。

    只读 GetDeviceCaps，不调 SetProcessDpiAwareness——
    exe 自带 dpiAware 清单，那个调用会失败，调了也没用。
    """
    try:
        user32 = ctypes.windll.user32
        dc = user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)   # LOGPIXELSX
        user32.ReleaseDC(0, dc)
        return max(1.0, dpi / 96.0)
    except Exception:
        return 1.0

FULL_W, FULL_H = 680, 430
MINI_W, MINI_H = 260, 340

SCALE = 1.0


def init_dpi():
    """让进程 DPI 感知，并取得缩放比。

    这里必须自己算：Windows 上 WebView2 总是按显示器 DPI 渲染，
    而 pywebview 的 width/height 是「物理像素」。若进程不感知 DPI，
    窗口会被系统按逻辑像素建出来（比如 400 → 387），
    内容却是 2 倍渲染，于是只剩左上角一块可见。
    """
    global SCALE
    try:
        user32 = ctypes.windll.user32
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            user32.SetProcessDPIAware()
        dc = user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)   # LOGPIXELSX
        user32.ReleaseDC(0, dc)
        SCALE = max(1.0, dpi / 96.0)
    except Exception:
        SCALE = 1.0


def px(v):
    return int(round(v * SCALE))


def start_local_server():
    """在本进程内起一个只监听 127.0.0.1 的静态服务。

    不用 file:// 是因为 WebView2 会拦掉模型文件（.moc3 / .json）的读取，
    而且不报错、只一直等待——表现就是角色永远不出现。

    必须用 ThreadingTCPServer + HTTP/1.1：
    单线程 TCPServer 会被 WebView2 预开的空闲 keep-alive 连接占死，
    后面所有请求（包括模型 .moc3）全部排队，表现同样是
    「面板正常、角色永远不出、也不报错」。已实测踩坑。
    """
    import functools
    import http.server
    import socketserver

    class Quiet(http.server.SimpleHTTPRequestHandler):
        # 用 HTTP/1.0：每个请求一条新连接、响应后立即关闭。
        # 实测 WebView2 复用 keep-alive 长连接时会「请求到了服务器、浏览器却
        # 拿不到响应」，表现为模型纹理加载第二个就永久挂起（角色不出现）。
        # 本地静态资源多开几条连接毫无压力，稳比省重要。
        protocol_version = "HTTP/1.0"

        def log_message(self, *args):
            pass

        def do_GET(self):
            _dbg("GET %s" % self.path)
            super().do_GET()

    handler = functools.partial(Quiet, directory=str(BASE))
    # **端口必须固定**：localStorage 按 origin（协议+域名+端口）隔离，
    # 随机端口会让每次启动都是一份全新的空数据 —— 鱼汤之前建的待办就是这样
    # 全部消失的。固定端口后，同一个 origin 才能读到上次的 localStorage。
    port = 18761
    httpd = None
    for candidate in (port,) + tuple(range(port + 1, port + 20)):
        try:
            httpd = socketserver.ThreadingTCPServer(("127.0.0.1", candidate), handler)
            port = candidate
            break
        except OSError:
            continue
    if httpd is None:
        httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
        port = httpd.server_address[1]
    httpd.allow_reuse_address = True
    httpd.daemon_threads = True
    _dbg("http fixed port=%d" % port)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return port


# ---------------- 武大课表：浏览器 → 桌宠 的本地交接 ----------------
# 设计边界（重要）：
#   1) 只监听 127.0.0.1，局域网/外网都连不上；
#   2) 只接受白名单 Origin（武大教务域 + 本机），别的网页推不进来；
#   3) 只收课表字段，姓名/学号/cookie/URL 一律在入口处丢弃，不落盘、不进日志；
#   4) 登录完全发生在用户自己的浏览器里，这里只收一份已经显示出来的课表。
WHU_BRIDGE_PORT = 17861
WHU_ALLOW_HOSTS = ('jwgl.whu.edu.cn', '127.0.0.1', 'localhost')
_WHU_INBOX = {}
_WHU_BRIDGE_PORT = 0


def _whu_sanitize(data):
    """白名单式清洗：只留课表字段，别的一概丢掉。"""
    if not isinstance(data, dict):
        return None
    def s(v, n=80):
        return str(v if v is not None else '')[:n].strip()
    term = data.get('term') if isinstance(data.get('term'), dict) else {}
    items = data.get('items') if isinstance(data.get('items'), list) else []
    out = []
    for it in items[:500]:
        if not isinstance(it, dict):
            continue
        try:
            day = int(it.get('day') or 0)
        except Exception:
            day = 0
        out.append({
            'name': s(it.get('name'), 60),
            'day': day,
            'periodText': s(it.get('periodText'), 20),
            'weekText': s(it.get('weekText'), 60),
            'place': s(it.get('place'), 80),
            'teacher': s(it.get('teacher'), 30),
            'adjust': bool(it.get('adjust')),
            'noTime': bool(it.get('noTime')),
            'raw': s(it.get('raw'), 80),
        })
    return {
        'v': 1,
        'source': 'whu-jwgl',
        'term': {'label': s(term.get('label'), 40),
                 'year': s(term.get('year'), 12),
                 'half': s(term.get('half'), 4)},
        'items': out,
        'at': time.strftime('%Y-%m-%dT%H:%M:%S'),
    }


def start_whu_bridge(app_api, pref=WHU_BRIDGE_PORT):
    """起一条只给本地浏览器用的接收口。返回实际端口（失败返回 0）。"""
    global _WHU_BRIDGE_PORT
    import http.server
    import socketserver

    def _notify():
        """让前端自己来取（不在 HTTP 线程里拼 JS 字符串，避免转义问题）。"""
        win = getattr(app_api, '_window', None)
        if win is None:
            return
        for _ in range(6):
            try:
                win.evaluate_js("window.__whuIncoming&&window.__whuIncoming();1")
                return
            except Exception:
                time.sleep(0.4)

    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _origin_ok(self):
            o = (self.headers.get('Origin') or '').strip()
            if not o or o == 'null':
                return True
            host = re.sub(r'^https?://', '', o).split('/')[0].split(':')[0].lower()
            return host in WHU_ALLOW_HOSTS

        def _cors(self):
            o = (self.headers.get('Origin') or '').strip()
            if o and o != 'null':
                self.send_header('Access-Control-Allow-Origin', o)
                self.send_header('Vary', 'Origin')
            else:
                self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'content-type')
            self.send_header('Access-Control-Allow-Private-Network', 'true')
            self.send_header('Access-Control-Max-Age', '600')

        def _json(self, code, obj):
            body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self._cors()
            self.end_headers()
            try:
                self.wfile.write(body)
            except Exception:
                pass

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header('Content-Length', '0')
            self._cors()
            self.end_headers()

        def do_GET(self):
            if self.path.split('?')[0] in ('/whu/ping', '/ping'):
                self._json(200, {'ok': True, 'app': '鲸鱼娘', 'bridge': 'whu',
                                 'ver': 99, 'inbox': bool(_WHU_INBOX)})
            else:
                self._json(404, {'ok': False, 'err': 'not found'})

        def do_POST(self):
            if self.path.split('?')[0] not in ('/whu/schedule', '/schedule'):
                return self._json(404, {'ok': False, 'err': 'not found'})
            if not self._origin_ok():
                _dbg('[whu] reject origin %s' % (self.headers.get('Origin'),))
                return self._json(403, {'ok': False, 'err': 'origin not allowed'})
            try:
                n = int(self.headers.get('Content-Length') or 0)
            except Exception:
                n = 0
            if n <= 0 or n > 2_000_000:
                return self._json(413, {'ok': False, 'err': 'bad length'})
            try:
                raw = self.rfile.read(n)
                data = json.loads(raw.decode('utf-8'))
            except Exception as e:
                _dbg('[whu] bad json %r' % (e,))
                return self._json(400, {'ok': False, 'err': 'bad json'})
            clean = _whu_sanitize(data)
            if not clean or not clean.get('items'):
                return self._json(400, {'ok': False, 'err': 'no items'})
            _WHU_INBOX.clear()
            _WHU_INBOX.update(clean)
            _dbg('[whu] inbox items=%d term=%s' % (len(clean['items']), clean['term'].get('label')))
            self._json(200, {'ok': True, 'n': len(clean['items'])})
            threading.Thread(target=_notify, daemon=True).start()

    handler = H
    httpd = None
    port = pref
    for cand in (pref,) + tuple(range(pref + 1, pref + 30)):
        try:
            httpd = socketserver.ThreadingTCPServer(("127.0.0.1", cand), handler)
            port = cand
            break
        except OSError:
            continue
    if httpd is None:
        _dbg('[whu] bridge bind failed')
        return 0
    httpd.allow_reuse_address = True
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    _WHU_BRIDGE_PORT = port
    _dbg('[whu] bridge on 127.0.0.1:%d' % port)
    return port


# ---------------- 武大课表：桌宠内置登录窗口（v97） ----------------
# 和上面那条桥不一样：这里不靠浏览器扩展，也不靠抓接口。
# 桌宠自己开一个普通窗口，鱼汤在里面登录一次（学校统一身份认证 / 扫码都行），
# 登录态留在 WebView2 自己的配置里；之后直接打开「个人课表查询」，
# 自动点一次「查询」，把这一页的表格读出来交给现有的预览/确认/撤销。
# 边界：密码、验证码不经过 Python，不读不存不打印；只取课表字段。
JWGL_HOME = os.environ.get("WHALEPET_JWGL_HOME") or "https://jwgl.whu.edu.cn/"
JWGL_KB_URLS = [
    os.environ.get("WHALEPET_JWGL_KB") or "https://jwgl.whu.edu.cn/kbcx/xskbcx_cxXskbcxIndex.html?gnmkdm=N2151&layout=default",
    "https://jwgl.whu.edu.cn/jwglxt/kbcx/xskbcx_cxXskbcxIndex.html?gnmkdm=N2151&layout=default",
]
_JWGL_WIN = None
_JWGL_LOCK = threading.Lock()
_JWGL_STATE = {"state": "idle", "msg": "", "items": 0, "term": "", "at": "",
               "fresh": False}
_JWGL_READY = threading.Event()   # 页面加载/登录完成
_JWGL_WAIT = float(os.environ.get("WHALEPET_JWGL_WAIT") or 30)   # 查询后等表格的秒数（测试可调小）
_JWGL_LOGIN_WAIT = float(os.environ.get("WHALEPET_JWGL_LOGIN_WAIT") or 320)   # 等登录的秒数
_JWGL_EVAL_WAIT = float(os.environ.get("WHALEPET_JWGL_EVAL_WAIT") or 12)   # 单次读页面 JS 的超时（秒）
_JWGL_ERR_AT = {"msg": "", "t": 0.0}   # 同一条 JS 错误只记一行日志


def _wv2_profile() -> Path:
    """WebView2 用户数据目录（cookie / 登录态 / localStorage 都在这）。

    为什么要单独指定：pywebview 默认按应用名落到 %APPDATA%\\pywebview\\EBWebView，
    那是所有 pywebview 小工具共用的一份档案——别人家的小工具能看到同一份 cookie，
    反过来我们清登录也会牵连别人。这里给鲸鱼娘自己一份：

      便携版 / 安装版（默认）：%LOCALAPPDATA%\\WhalePet\\WebView2
      测试或指定：环境变量 WHALEPET_WV2_PROFILE 指到哪就用哪

    注意：这里只放浏览器档案，不碰 data\\（课表、待办、好感度）。
    """
    p = (os.environ.get("WHALEPET_WV2_PROFILE") or "").strip()
    if p:
        return Path(os.path.expandvars(p)).expanduser()
    root = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return Path(root) / "WhalePet" / "WebView2"


WV2_PROFILE = _wv2_profile()
_WV2_FRESH = not (WV2_PROFILE / "EBWebView").exists()   # 这次是不是一份新档案
try:
    WV2_PROFILE.mkdir(parents=True, exist_ok=True)
except Exception:
    pass
_JWGL_STATE["fresh"] = _WV2_FRESH

# 读当前这一页：表头/行/格都试，跨行星期继承上一行；返回原始行，归一化仍在 whu_import。
_WHU_SCRAPE_JS = r"""
(function () {
  var result = { term: {}, items: [], rows: 0, hasPw: false, reason: 'table-not-found' };
  try {
  if (location.hostname !== 'jwgl.whu.edu.cn' && location.hostname !== '127.0.0.1' && location.hostname !== 'localhost') {
    result.reason = 'off-page';
    return result;
  }
  if (location.hostname === 'jwgl.whu.edu.cn' && !/\/kbcx\/xskbcx_cxXskbcxIndex\.html$/i.test(location.pathname)) {
    result.reason = 'off-page';
    return result;
  }
  function text(el) {
    if (!el) return '';
    var s = el.innerText || el.textContent || '';
    return ('' + s).replace(/\u00a0/g, ' ').trim();
  }
  function compact(s) { return ('' + (s || '')).replace(/\s+/g, ''); }
  // 站点自己的 jQuery 扩展会把手写的回调换成 (值, 下标, 数组) 甚至传进数字，
  // 所以这里绝不能假设拿到的是 DOM 节点——之前 getClientRects 直接抛 TypeError，
  // 整个读表脚本每次都崩，界面就一直停在“等待”。
  function visible(el) {
    if (!el || typeof el.getClientRects !== 'function') return false;
    try { return el.getClientRects().length > 0; } catch (e) { return false; }
  }
  function asArray(nodes) { return Array.prototype.slice.call(nodes || []); }
  function firstLine(s) {
    var lines = ('' + (s || '')).split(/\n/);
    for (var i = 0; i < lines.length; i++) {
      var t = lines[i].trim();
      if (t) return t;
    }
    return '';
  }
  function hasItem(items, test) {
    for (var i = 0; i < items.length; i++) { if (test(items[i])) return true; }
    return false;
  }
  var days = { '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '日': 7, '天': 7 };
  var dayPattern = /^(?:星期|周)([一二三四五六日天])$/;
  var periodPattern = /^(?:第)?(\d{1,2})(?:\s*[-–—～~至]\s*(\d{1,2}))?节?$/;
  var fields = /上课地点|教室|周数|周次|教师|任课教师|教学班组成|教学班|选课备注|学分|重修标记/g;
  function period(s) {
    var m = compact(s).match(periodPattern);
    if (!m) return '';
    var start = +m[1], end = m[2] ? +m[2] : start;
    return start > 0 && end >= start && end <= 15 ? (start === end ? String(start) : start + '-' + end) : '';
  }
  function getTerm(doc) {
    var y = doc.querySelector('#xnm'), h = doc.querySelector('#xqm'), year = '', half = '';
    if (y && y.options && y.selectedIndex >= 0) {
      year = compact(text(y.options[y.selectedIndex]));
      if (/^20\d\d$/.test(year)) year = year + '-' + (+year + 1);
    }
    if (h && h.options && h.selectedIndex >= 0) {
      var selected = compact(text(h.options[h.selectedIndex]));
      var selectedHalf = selected.match(/^(?:第)?([一二三1-3])(?:学期)?$/);
      if (selectedHalf) half = selectedHalf[1];
    }
    function semester(s) { return ({ '一': '1', '二': '2', '三': '3' })[s] || s; }
    half = semester(half);
    var shown = text(doc.body).match(/(20\d\d)\s*[-–—]\s*(20\d\d)\s*学年\s*第?\s*([一二三1-3])\s*学期/);
    var stale = false;
    if (shown) {
      var shownYear = shown[1] + '-' + shown[2], shownHalf = semester(shown[3]);
      stale = !!((year && year !== shownYear) || (half && half !== shownHalf));
      year = shownYear;
      half = shownHalf;
    }
    return { year: year, half: half, label: (year ? year + ' 学年 ' : '') + (half ? '第 ' + half + ' 学期' : ''), stale: stale };
  }
  function identify(rows) {
    for (var i = 0; i < Math.min(rows.length, 8); i++) {
      var raw = rows[i].cells || [], headers = [];
      for (var h = 0; h < raw.length; h++) headers.push(compact(text(raw[h])));
      var day = headers.indexOf('星期'), time = headers.indexOf('节次'), course = headers.indexOf('课表信息');
      if (time < 0) continue;
      if (day >= 0 && course >= 0) return { kind: 'list', header: i, day: day, time: time, course: course };
      course = headers.indexOf('课程名称');
      if (course >= 0) return { kind: 'split', header: i, day: day, time: time, course: course,
        week: headers.indexOf('周次'), place: headers.indexOf('上课地点') };
    }
    return null;
  }
  function courseItem(name, day, time, weeks, place, adjust) {
    name = name.replace(/^\s*(?:【调课?】|\[调课?\]|（调课?）|\(调课?\))\s*/, '').trim();
    if (!name || name.length > 100 || /^(其[它他]课程|课表信息|暂无课程)$/.test(name)) return null;
    return { name: name, day: day || 0, periodText: time, weekText: compact(weeks), place: place.trim(),
      adjust: adjust, noTime: !time };
  }
  function parseInfo(cell, day, time) {
    var value = text(cell);
    var label = new RegExp('(' + fields.source + ')\\s*[:：]', 'g'), parts = [], m;
    while ((m = label.exec(value))) parts.push({ name: m[1], start: m.index, end: label.lastIndex });
    if (!parts.length || !day || !time) return null;
    var name = firstLine(value.slice(0, parts[0].start));
    var weeks = '', place = '';
    parts.forEach(function (p, i) {
      var content = value.slice(p.end, parts[i + 1] ? parts[i + 1].start : value.length).trim();
      if (p.name === '周数' || p.name === '周次') weeks = content;
      if (p.name === '上课地点' || p.name === '教室') place = content;
    });
    return courseItem(name, day, time, weeks, place, /^(?:【调课?】|\[调课?\]|（调课?）|\(调课?\))/.test(name));
  }
  function otherCourses(el, items) {
    var m = text(el).match(/^其[它他]课程\s*[:：]\s*([^]*?)(?:\n(?=星期\s*(?:\n|节次))|$)/);
    if (!m) return;
    m[1].split(/[;；]/).forEach(function (segment) {
      var course = segment.trim().match(/^(.+?)[（(]\s*无时间(?:\s*无地点)?\s*[）)]/);
      if (!course) return;
      var item = courseItem(course[1], 0, '', '', '', false);
      if (item && !hasItem(items, function (old) { return old.noTime && old.name === item.name; })) items.push(item);
    });
  }
  var documents = [document], table = null, rows = [], shape = null, targetDoc = document;
  for (var d = 0; d < documents.length && d < 12 && !table; d++) {
    var doc = documents[d];
    asArray(doc.querySelectorAll('iframe,frame')).forEach(function (frame) {
      try {
        if (visible(frame) && frame.contentDocument && documents.indexOf(frame.contentDocument) < 0) documents.push(frame.contentDocument);
      } catch (ignored) {}
    });
    result.hasPw = result.hasPw || !!doc.querySelector('input[type=password]');
    var tables = asArray(doc.querySelectorAll('table'));
    for (var t = 0; t < tables.length; t++) {
      if (!visible(tables[t])) continue;
      var subRows = asArray(tables[t].rows), found = identify(subRows);
      if (found) { table = tables[t]; rows = subRows; shape = found; targetDoc = doc; break; }
    }
  }
  // 表格模式兜底：查询后站点可能停在「表格」视图，列表是空的（或根本没有三列表头），
  // 但每个格子 td[id=星期-节次] 里都挂着课。按格子 id 反推星期和节次。
  function parseGrid(doc, items) {
    var cellPattern = /^([1-7])-(\d{1,2})$/;
    asArray(doc.querySelectorAll("table[id^='kbgrid_table'], table.timetable1, .timetable")).forEach(function (grid) {
      if (!visible(grid)) return;
      asArray(grid.querySelectorAll('td')).forEach(function (cell) {
        var m = (cell.id || '').match(cellPattern);
        if (!m) return;
        var base = +m[2], span = Math.max(1, parseInt(cell.getAttribute('rowspan') || '1', 10) || 1);
        var slot = base + '-' + (base + span - 1);
        var holds = asArray(cell.querySelectorAll('.timetable_con, .course-item, .kb-course'));
        if (!holds.length) holds = [cell];
        holds.forEach(function (node) {
          if (!/(?:周数|周次)\s*[:：]/.test(text(node))) return;
          var entry = parseInfo(node, +m[1], slot);
          if (entry && !hasItem(items, function (old) {
            return old.name === entry.name && old.day === entry.day && old.periodText === entry.periodText;
          })) items.push(entry);
        });
      });
    });
    return items.length;
  }
  if (!table) {
    var gridDocs = documents.length ? documents : [document];
    for (var gd = 0; gd < gridDocs.length; gd++) {
      if (parseGrid(gridDocs[gd], result.items)) break;
    }
    if (result.items.length) {
      result.term = getTerm(document);
      result.reason = 'ok-grid';
    } else {
      result.reason = 'table-not-found';
    }
    return result;
  }
  result.term = getTerm(targetDoc);
  if (!result.term.year && targetDoc !== document) result.term = getTerm(document);
  result.rows = rows.length;
  if (result.term.stale) { result.reason = 'stale-term'; return result; }
  var day = 0, lastSlot = '';
  rows.slice(shape.header + 1).forEach(function (row) {
    if (!visible(row)) return;
    var cells = asArray(row.cells);
    if (!cells.length) return;
    // School layouts use a merged weekday cell. Subsequent rows therefore omit that cell.
    var first = compact(text(cells[0])).match(dayPattern), offset = 0, item = null;
    if (first) { day = days[first[1]]; offset = 1; }
    if (shape.kind === 'list') {
      // 同节次合并的第二门课：整行只有一个「课程详情」格，节次沿用上一行
      if (cells.length === offset + 1) {
        var only = cells[offset];
        if (/(?:周数|周次)\s*[:：]/.test(text(only)) && lastSlot) {
          var merged = parseInfo(only, day, lastSlot);
          if (merged) result.items.push(merged);
        } else {
          otherCourses(row, result.items);
        }
        return;
      }
      if (cells.length < offset + 2) { otherCourses(row, result.items); return; }
      var slot = period(text(cells[offset]));
      if (slot) lastSlot = slot;
      var details = cells[offset + 1];
      var containers = [], allCons = asArray(details.querySelectorAll('.timetable_con, .course-item, .kb-course'));
      for (var ci = 0; ci < allCons.length; ci++) {
        if (visible(allCons[ci]) && /(?:周数|周次)\s*[:：]/.test(text(allCons[ci]))) containers.push(allCons[ci]);
      }
      if (containers.length) {
        containers.forEach(function (node) {
          var nested = false;
          for (var k = 0; k < containers.length; k++) {
            if (containers[k] !== node && node.contains(containers[k])) { nested = true; break; }
          }
          if (nested) return;
          var entry = parseInfo(node, day, slot);
          if (entry) result.items.push(entry);
        });
        return;
      }
      item = parseInfo(details, day, slot);
    } else {
      var name = text(cells[shape.course + offset]);
      item = courseItem(name, day, period(text(cells[shape.time + offset])),
        text(cells[shape.week + offset]), text(cells[shape.place + offset]), /^(?:【调课?】|\[调课?\]|（调课）)/.test(name));
    }
    if (item) result.items.push(item);
  });
  // The untimed-course banner can be a row above the column headers or a neighboring block.
  rows.slice(0, shape.header).forEach(function (row) { otherCourses(row, result.items); });
  var neighbor = table.previousElementSibling;
  if (neighbor) otherCourses(neighbor, result.items);
  // 表格模式兜底：查询后站点可能停在「表格」视图，列表是空的，但每个格子 td[id=星期-节次] 里都挂着课。
  if (!result.items.length) {
    var cellPattern = /^([1-7])-(\d{1,2})$/;
    var grids = asArray(targetDoc.querySelectorAll("table[id^='kbgrid_table'], table.timetable1, .timetable"));
    grids.forEach(function (grid) {
      if (!visible(grid)) return;
      asArray(grid.querySelectorAll('td')).forEach(function (cell) {
        var m = (cell.id || '').match(cellPattern);
        if (!m) return;
        var base = +m[2], span = Math.max(1, parseInt(cell.getAttribute('rowspan') || '1', 10) || 1);
        var slot = base + '-' + (base + span - 1);
        var holds = asArray(cell.querySelectorAll('.timetable_con, .course-item, .kb-course'));
        if (!holds.length) holds = [cell];
        holds.forEach(function (node) {
          if (!/(?:周数|周次)\s*[:：]/.test(text(node))) return;
          var entry = parseInfo(node, +m[1], slot);
          if (entry && !hasItem(result.items, function (old) {
            return old.name === entry.name && old.day === entry.day && old.periodText === entry.periodText;
          })) result.items.push(entry);
        });
      });
    });
    if (result.items.length) result.reason = 'ok-grid';
  }
  if (!result.items.length && result.reason === 'table-not-found') result.reason = 'empty';
  result.reason = result.items.length ? (result.reason === 'ok-grid' ? 'ok-grid' : 'ok') : (result.reason || 'empty');
  return result;
  } catch (err) {
    // 宁可返回一条能读懂的原因，也不要让整段脚本静默崩掉、界面无限“等待”
    return { term: {}, items: [], rows: 0, hasPw: false, reason: 'js-error',
      error: '' + ((err && err.message) || err) };
  }
})()

"""

_JWGL_QUERY_JS = r"""
(function () {
  var b = document.querySelector('#btn_cx') || document.querySelector('#btnCx') ||
          document.querySelector('input[value="查询"]') || document.querySelector('button[value="查询"]');
  if (!b) {
    var els = document.querySelectorAll('button,a,input[type=button],input[type=submit]');
    for (var i = 0; i < els.length; i++) {
      var s = ((els[i].value || els[i].textContent || '') + '').replace(/\s+/g, '');
      if (s === '查询' || s === '检索') { b = els[i]; break; }
    }
  }
  if (!b) return 'no-button';
  try { b.click(); return 'clicked'; } catch (e) { return 'click-error'; }
})()
"""


def _jwgl_set(state=None, msg=None, items=None, term=None):
    with _JWGL_LOCK:
        if state is not None:
            _JWGL_STATE["state"] = state
        if msg is not None:
            _JWGL_STATE["msg"] = msg
        if items is not None:
            _JWGL_STATE["items"] = items
        if term is not None:
            _JWGL_STATE["term"] = term
        _JWGL_STATE["at"] = time.strftime("%H:%M:%S")
        return dict(_JWGL_STATE)


def _whu_notify(app_api):
    """让前端自己来取 inbox（只在 UI 线程里拼一句固定 JS，避免转义问题）。"""
    win = getattr(app_api, "_window", None)
    if win is None:
        return
    for _ in range(8):
        try:
            win.evaluate_js("window.__whuIncoming&&window.__whuIncoming();1")
            return
        except Exception:
            time.sleep(0.4)


def _jwgl_open_window():
    """在 UI 线程外建一个普通窗口（不是桌宠那个透明小窗），返回 Window。

    pywebview 6.2.1 允许运行期 create_window；放到线程里建，主线程不会被卡住。
    """
    import webview as _wv
    box = {}

    def _mk():
        try:
            w = _wv.create_window(
                "武汉大学教务 · 登录后导入",
                url=JWGL_HOME,
                width=1180, height=840, min_size=(900, 620),
                resizable=True, on_top=False, background_color="#ffffff",
            )
            box["w"] = w

            def _closed():
                globals()["_JWGL_WIN"] = None
                _jwgl_set(msg="登录窗口已关闭")
            try:
                w.events.closed += _closed
            except Exception:
                pass
        except Exception as e:
            box["err"] = e

    th = threading.Thread(target=_mk, daemon=True)
    th.start()
    th.join(8)
    return box.get("w")


def _jwgl_eval(win, js, timeout=None):
    """在教务窗口里跑一段 JS。带超时看门狗：页面被弹窗/模态卡住时不能把整条流程吊死。

    pywebview 的 evaluate_js 是同步阻塞的，WebView2 里一旦有 JS dialog（alert）
    或者页面在提交中，调用就可能永远不返回。这里放到旁路线程里等，超时返回 None。
    """
    if timeout is None:
        timeout = _JWGL_EVAL_WAIT
    box = {}

    def work():
        try:
            box["v"] = win.evaluate_js(js)
        except Exception as e:
            box["e"] = e

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        _dbg("[jwgl] eval timeout %.1fs: %s" % (timeout, js.strip()[:60]))
        return None
    if "e" in box:
        # 轮询每 0.8 秒读一次，同一个错只记一行，别把日志刷爆
        msg = str(box["e"])[:160]
        now = time.time()
        if _JWGL_ERR_AT.get("msg") != msg or now - _JWGL_ERR_AT.get("t", 0) > 20:
            _JWGL_ERR_AT.update({"msg": msg, "t": now})
            _dbg("[jwgl] eval error %s" % msg)
        return None
    return box.get("v")


def _jwgl_wait_page(win, timeout=None):
    """等页面进入「已登录 + 课表页」。返回 (ok, 说明)。"""
    if timeout is None:
        timeout = _JWGL_LOGIN_WAIT
    t0 = time.time()
    tried_reload = False
    last = ""
    n = 0
    while time.time() - t0 < timeout:
        n += 1
        if win is None:
            return False, "登录窗口被关掉了"
        try:
            url = str(win.get_current_url() or "")
        except Exception:
            url = ""
        low = url.lower()
        info = _jwgl_eval(win, "JSON.stringify((function(){return {"
                              "ready:document.readyState,href:location.href,"
                              "pw:!!document.querySelector('input[type=password]')};})())")
        try:
            info = json.loads(info) if isinstance(info, str) else (info or {})
        except Exception:
            info = {}
        href = str(info.get("href") or url or "")
        ready = info.get("ready") == "complete"
        pw = bool(info.get("pw")) or ("authserver" in href.lower()) or ("/login" in href.lower())
        on_kb = ("kbcx" in href.lower()) or ("xskbcx" in href.lower())
        if n % 6 == 0:
            _dbg("[jwgl] wait n=%d url=%r href=%r ready=%s pw=%s on_kb=%s"
                 % (n, url[:90], href[:90], ready, pw, on_kb))
        if pw:
            if last != "login":
                _jwgl_set("login", "在窗口里登录一次（账号密码、短信验证或智慧珞珈扫码都行）")
                last = "login"
            time.sleep(0.8)
            continue
        if ready and not on_kb and not tried_reload and href and href != "about:blank":
            # 登录后落到首页：直接去「个人课表查询」，省得找菜单
            tried_reload = True
            _jwgl_set("loading", "登录成功，正在打开「个人课表查询」…")
            try:
                win.load_url(JWGL_KB_URLS[0])
            except Exception:
                pass
            time.sleep(1.2)
            continue
        if ready and on_kb:
            return True, href
        time.sleep(0.7)
    return False, "等登录超时了，点「登录教务读取」可以再试一次"


def _jwgl_scrape(win, tag=""):
    raw = _jwgl_eval(win, "JSON.stringify(" + _WHU_SCRAPE_JS + ")")
    try:
        data = json.loads(raw) if isinstance(raw, str) else (raw or {})
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}
    if raw is None:
        # 读页面超时：多半是窗口里压着弹窗/页面正在跳转，先给个能行动的原因
        data = {"reason": "eval-timeout", "items": [], "rows": 0}
    if tag:
        _dbg("[jwgl] scrape %s rows=%s items=%s reason=%r eval=%r"
             % (tag, data.get("rows"), len(data.get("items") or []), data.get("reason"),
                "timeout" if raw is None else "ok"))
    return data


def _jwgl_captcha_needed(win):
    """页面是否挂着「查询前滑块验证」（正方 V-9.0：每次点查询都会弹）。"""
    raw = _jwgl_eval(win, "(function(){var s=document.querySelector('#sfxyyzm');"
                          "return JSON.stringify({need:!!s&&(s.value=='1'||s.value=='3'),"
                          "btn:!!document.querySelector('#search_go')});})()")
    try:
        d = json.loads(raw) if isinstance(raw, str) else (raw or {})
        _dbg("[jwgl] probe captcha=%s search_go=%s eval=%r"
             % (d.get("need"), d.get("btn"), "timeout" if raw is None else "ok"))
        return bool(d.get("need"))
    except Exception:
        return False


def _jwgl_query_and_scrape(win, app_api, auto_query=True):
    """在已经打开的课表页上：读表；只有页上没课表时才点一次查询，等表格出来送预览。"""
    data = _jwgl_scrape(win, "first")
    rows = int(data.get("rows") or 0)
    if data.get("items"):
        # 课表已经显示出来了：绝不再点「查询」——那会再弹一次滑块验证，把现成的课表废掉
        auto_query = False
    captcha = _jwgl_captcha_needed(win)
    if auto_query:
        _jwgl_set("query", "正在点「查询」，等课表刷新…")
        clicked = _jwgl_eval(win, _JWGL_QUERY_JS)
        _dbg("[jwgl] query click=%r rows_before=%d captcha=%s" % (clicked, rows, captcha))
    # 查询可能整页提交/刷新，也可能弹滑块等人拖：轮询读表，人拖完验证课表出来就继续
    wait = 150 if captcha else _JWGL_WAIT
    deadline = time.time() + wait
    hinted = False
    n = 0
    while time.time() < deadline:
        time.sleep(0.8)
        n += 1
        data = _jwgl_scrape(win, "poll%d" % n if n in (1, 5) or n % 12 == 0 else "")
        if data.get("hasPw"):
            _dbg("[jwgl] password field came back -> login lost")
            return False, "登录态掉了，请在窗口里重新登录"
        if data.get("items"):
            _dbg("[jwgl] got %d items at poll %d" % (len(data["items"]), n))
            break
        if captcha and not hinted and not data.get("items"):
            hinted = True
            _jwgl_set("query", "如果弹出了滑块验证，请在窗口里拖动滑块还原图片；课表出来后会自动继续")
    # 再兜一次：有些页面查询按钮在 iframe 里/点了没反应（有滑块时不重复点，避免反复弹验证）
    if not data.get("items") and not captcha and data.get("reason") != "stale-term":
        _dbg("[jwgl] retry query (reason=%r)" % (data.get("reason"),))
        _jwgl_eval(win, _JWGL_QUERY_JS)
        deadline = time.time() + max(6, _JWGL_WAIT / 2)
        while time.time() < deadline:
            time.sleep(0.8)
            data = _jwgl_scrape(win)
            if data.get("items"):
                break
    _jwgl_set("reading", "正在读这一页…")
    items = data.get("items") or []
    term = data.get("term") or {}
    _dbg("[jwgl] finish items=%d reason=%r rows=%s"
         % (len(items), data.get("reason"), data.get("rows")))
    if not items:
        if data.get("reason") == "stale-term":
            return False, "已选择的学期与显示的课表不同：请点「查询」，等待刷新后再点「重新读取」"
        if data.get("reason") == "eval-timeout":
            return False, "教务窗口卡住了（有弹窗挡着或页面还在跳转）：点掉窗口里的弹窗，再点「重新读取」"
        if data.get("reason") == "js-error":
            return False, "读表脚本在这一页出错了（%s）：把这一页截图发我" % str(data.get("error") or "")[:60]
        if data.get("reason") == "off-page":
            return False, "请打开武大「个人课表查询」页面后再读取"
        if captcha:
            return False, "滑块验证还没完成：在窗口里拖动滑块还原图片，等课表显示出来再点「重新读取」"
        if data.get("reason") == "table-not-found":
            return False, "未识别到课表的三列表头：请切到「列表」并查询，再点「重新读取」"
        return False, "找到了课表表头，但没有可预览的课程，请核对查询结果"
    payload = {"v": 1, "source": "whu-jwgl",
               "term": {"label": term.get("label") or "", "year": term.get("year") or "",
                        "half": term.get("half") or ""},
               "items": items}
    clean = _whu_sanitize(payload)
    if not clean or not clean.get("items"):
        return False, "读到了内容，但没有一条像课程；把这一页截图发我看看"
    _WHU_INBOX.clear()
    _WHU_INBOX.update(clean)
    _jwgl_set("done", "读到 %d 行，桌宠已打开预览" % len(clean["items"]),
              items=len(clean["items"]), term=clean["term"].get("label") or "")
    _whu_notify(app_api)
    return True, "ok"


def _jwgl_run(app_api, mode="open"):
    """后台线程：开窗（或复用）→ 等登录 → 到课表页 → 查询 → 读表 → 送预览。"""
    global _JWGL_WIN
    win = _JWGL_WIN
    try:
        if mode == "open" or win is None:
            _jwgl_set("opening", "正在打开登录窗口…")
            win = _jwgl_open_window()
            if win is None:
                _jwgl_set("error", "登录窗口没打开（可能被安全软件拦了）")
                return
            _JWGL_WIN = win
        ok, why = _jwgl_wait_page(win)
        if not ok:
            _jwgl_set("error", why)
            return
        ok, why = _jwgl_query_and_scrape(win, app_api, auto_query=True)
        if not ok:
            _jwgl_set("error", why)
    except Exception as e:
        _dbg("[jwgl] run fail %r" % (e,))
        _jwgl_set("error", "读取失败：%s" % (e,))


def start_jwgl_import(app_api, mode="open"):
    """js_api 调用：起一条后台线程做完整流程，立刻返回当前状态。"""
    if mode == "open":
        # 已经在跑就别重复开窗
        if _JWGL_STATE.get("state") in ("opening", "login", "loading", "query", "reading"):
            return dict(_JWGL_STATE)
        _jwgl_set("opening", "正在打开登录窗口…")
    threading.Thread(target=_jwgl_run, args=(app_api, mode), daemon=True).start()
    time.sleep(0.2)
    return dict(_JWGL_STATE)


_STATE_CACHE = None     # (mtime_ns, size, dict)：follow_loop 每 120ms 就要查一次
                        # collapsed，不缓存的话全天都在重复读盘+解析同一份小文件。
                        # 按 mtime+size 失效：本进程 save_state 或外部改动都能被察觉。


def load_state():
    global _STATE_CACHE
    # utf-8-sig 会吃掉 BOM：PowerShell 的 Set-Content -Encoding utf8 会写 BOM，
    # json.loads 遇到 BOM 直接抛异常 → 状态被当成空字典 → 位置/尺寸字段全丢。
    try:
        stt = STATE.stat()
        key = (stt.st_mtime_ns, stt.st_size)
        if _STATE_CACHE and _STATE_CACHE[0] == key:
            return dict(_STATE_CACHE[1])   # 给副本：调用方常就地 update 再写回
    except Exception:
        return {}
    try:
        st = json.loads(STATE.read_text("utf-8-sig"))
        if not isinstance(st, dict):
            st = {}
    except Exception:
        return {}
    # 以前边缘缩放允许把窗口压到 200px 宽，存下 wcss=298；
    # 下次启动按这个尺寸开，面板就直接挤成竖条。这里兜底纠正。
    try:
        if not st.get("collapsed"):
            w = float(st.get("wcss") or FULL_W)
            h = float(st.get("hcss") or FULL_H)
            if w < MIN_FULL_W or h < MIN_FULL_H:
                _dbg("sanitize size %sx%s -> %sx%s" % (w, h, FULL_W, FULL_H))
                st["wcss"], st["hcss"] = FULL_W, FULL_H
    except Exception:
        pass
    # 缺字段（旧版本/写坏的文件）直接补默认值，别让窗口按错尺寸启动
    st.setdefault("x", px(1180))
    st.setdefault("y", px(220))
    st.setdefault("wcss", FULL_W)
    st.setdefault("hcss", FULL_H)
    st.setdefault("pin", True)
    st.setdefault("collapsed", False)
    _STATE_CACHE = (key, dict(st))
    return st


def save_state(d):
    """合并写回：调用方常只传一两个字段（pin / collapsed / x,y），
    直接覆盖会把 wcss/hcss/x/y 冲掉，下次启动窗口尺寸就错了。
    """
    try:
        old = {}
        try:
            old = json.loads(STATE.read_text("utf-8-sig"))
            if not isinstance(old, dict):
                old = {}
        except Exception:
            pass
        old.update(d or {})
        STATE.write_text(json.dumps(old, ensure_ascii=False), "utf-8")
        global _STATE_CACHE
        _STATE_CACHE = None      # 写完立刻失效，别依赖 mtime 粒度
    except Exception:
        pass


TITLE = "鲸鱼娘"
_WINDOW = None          # pywebview 的 Window 实例，改尺寸要用它走 UI 线程
_HWND = 0               # 宠物真窗口句柄（按进程+类名认，不按标题）
_LOGIN_WINDOW = None    # 智慧珞珈登录窗口（普通窗口，登录会话留在 WebView2 里）

ZHLJ_HOME = "https://zhlj.whu.edu.cn/"
# 这个移动接口留着只为记录（PC 会话调它一律 8005，b=65 起不再使用）
ZHLJ_API = "https://zhlj.whu.edu.cn/mobile/homepageapi/getCurriculumData"
# PC 版真正的课表接口（2026-11-26 从她登录窗口的网络记录里抓到，只认 cookie、不挑 header）：
#   GET /pcapi/kb/list?date=YYYY-MM-DD  ->  {"data":[{"day":1,"curriculumList":[...]}]}
# 有了它就不用非等她点开课表页：配方抓不到时直接按这个地址重放。
KB_API = "https://zhlj.whu.edu.cn/pcapi/kb/list?date=2026-01-01"
# 抓包钩子：登录窗口里的网页「自己」发课表请求时，把 url / 方法 / 请求头 / 响应体留下来。
#
# 为什么放弃「直接调 /mobile/homepageapi」：
#   实测 PC 版登录成功后 cookie 齐全（zhlj_authorization、PORTAL-TOKEN 都在），
#   localStorage/sessionStorage 全空，但那个移动接口仍然返回 {"code":-1,"msg":"用户异常（8005）"}。
#   说明它要的不只是 cookie，还有一个我们猜不出来的 header（/mobile/ 路径本身 404，
#   是给手机 App 用的接口，不是网页）。猜 header 试一次就要她陪跑一轮，代价太高。
#
# 现在的做法：给 fetch / XHR 打补丁，网页自己请求课表时把「请求配方 + 响应体」留下，
# 我们从网页手里直接拿结果；拿不到配方就把它原样重放 20 周。
#   响应体留在内存（window.__nbCap），配方另存 sessionStorage —— 跨页面跳转也不丢。
#   不记录 Cookie：浏览器自己会带，用不着也不该落盘。
CAPTURE_JS = r"""
(function(){
  try{
    window.__nbCap = window.__nbCap || [];
    if (window.__nbHooked) return 'ok';
    window.__nbHooked = 1;
    var PAT = /curriculum|kbList|kbcx|course|schedule|timetable|kebiao|kcb/i;
    // 不靠 URL 认课表：PC 版的课表接口名字猜不到，改成「响应体里有课程字段」才记。
    var BODY = /curriculum|kbList|kcmc|courseName|teacher|xqj|zcd|fromClass|classroom/i;
    var MAXB = 900000;
    function recipe(){
      try{
        var a = [], arr = window.__nbCap;
        for (var i=0;i<arr.length;i++){
          var r = arr[i];
          a.push({u:r.u, m:r.m, h:r.h, st:r.st, n:(r.b||'').length});
        }
        sessionStorage.setItem('__nbRecipe', JSON.stringify(a));
      }catch(e){}
    }
    function push(u, m, h, st, b){
      try{
        b = String(b || '');
        if (!(BODY.test(b) || PAT.test(String(u||'')))) return;
        var arr = window.__nbCap;
        for (var i=0;i<arr.length;i++){ if (arr[i].u===u && arr[i].m===m) return; }
        arr.push({u:u, m:m||'GET', h:h||{}, st:st||0, b:b.slice(0, MAXB)});
        if (arr.length > 16) arr.shift();
        recipe();
      }catch(e){}
    }
    function hdr(h){
      var o = {};
      try{
        if (!h) return o;
        if (typeof h.forEach === 'function'){ h.forEach(function(v,k){ o[k]=v; }); }
        else if (Object.prototype.toString.call(h)==='[object Array]'){
          for (var i=0;i<h.length;i++){ if (h[i] && h[i].length===2) o[h[i][0]]=h[i][1]; }
        } else {
          for (var k in h){ if (Object.prototype.hasOwnProperty.call(h,k)) o[k]=String(h[k]); }
        }
      }catch(e){}
      return o;
    }
    var of = window.fetch;
    if (of){
      window.fetch = function(input, init){
        var u = (typeof input === 'string') ? input : ((input && input.url) || '');
        var m = (init && init.method) || (input && input.method) || 'GET';
        var h = hdr(init && init.headers);
        // 我们自己发的重放/探测请求带 X-NB-Skip，不能被自己的钩子记进配方（会自我污染）
        var sk = false;
        for (var kk in h){ if (String(kk).toLowerCase() === 'x-nb-skip') sk = true; }
        var p = of.apply(this, arguments);
        try{
          p.then(function(resp){
            try{
              var ct = (resp.headers && resp.headers.get && resp.headers.get('content-type')) || '';
              if (!sk && /json|text/i.test(ct)){
                resp.clone().text().then(function(t){ push(u, m, h, resp.status, t); }).catch(function(){});
              }
            }catch(e){}
          }).catch(function(){});
        }catch(e){}
        return p;
      };
    }
    var OX = XMLHttpRequest.prototype.open;
    var OS = XMLHttpRequest.prototype.send;
    var OH = XMLHttpRequest.prototype.setRequestHeader;
    XMLHttpRequest.prototype.open = function(m, u){
      try{ this.__nu = u; this.__nm = m || 'GET'; this.__nh = {}; }catch(e){}
      return OX.apply(this, arguments);
    };
    XMLHttpRequest.prototype.setRequestHeader = function(k, v){
      try{ this.__nh[k] = v; }catch(e){}
      return OH.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function(){
      var self = this;
      try{
        self.addEventListener('load', function(){
          try{
            var sk = false, hh = self.__nh || {};
            for (var kk in hh){ if (String(kk).toLowerCase() === 'x-nb-skip') sk = true; }
            var ct = (self.getResponseHeader && self.getResponseHeader('content-type')) || '';
            if (!sk && /json|text/i.test(ct)) push(self.__nu, self.__nm, hh, self.status, self.responseText);
          }catch(e){}
        });
      }catch(e){}
      return OS.apply(this, arguments);
    };
    return 'ok';
  }catch(e){ return 'err'; }
})();
"""

# 用「网页自己那套请求配方」把整学期重放一遍（cookie 由浏览器带，headers 抄原样）。
# 带 tok：上一次重放的 __kbReplay 可能还留着 state='done'，不认 tok 会在
# 「注入还没生效」的那一瞬间读到旧结果（曾经只读到 2 周就以为抓完了）。
REPLAY_JS = r"""
(function(){
  var tok=%s, dates=%s, base=%s, hdrs=%s, method=%s;
  var R = window.__kbReplay = {tok:tok, state:'running', done:0, total:dates.length, payload:[]};
  var idx = 0, W = 5;
  async function one(k){
    var u = base;
    if (/[?&]date=/.test(u)) u = u.replace(/([?&]date=)[^&]*/, '$1' + dates[k]);
    else u = u + (u.indexOf('?') >= 0 ? '&' : '?') + 'date=' + dates[k];
    var item = {week:k+1, date:dates[k], data:null};
    try{
      var opt = {credentials:'include', headers:hdrs};
      if (method === 'POST') {
        opt.method = 'POST';
        opt.body = 'date=' + dates[k];
        hdrs['Content-Type'] = 'application/x-www-form-urlencoded; charset=UTF-8';
        hdrs['X-Requested-With'] = 'XMLHttpRequest';
      }
      var r = await fetch(u, opt);
      var t = await r.text();
      try{ item.data = JSON.parse(t); }
      catch(e){ item.data = {_text:t.slice(0,300), _status:r.status}; }
    }catch(e){ item.data = {_error:String(e)}; }
    R.payload[k] = item;
    R.done++;
  }
  async function worker(){
    while(true){
      var k = idx++;
      if (k >= dates.length) return;
      await one(k);
    }
  }
  (async function(){
    var ws = [];
    for (var w=0; w<W && w<dates.length; w++) ws.push(worker());
    try{ await Promise.all(ws); }catch(e){}
    R.state = 'done';
  })();
})();
"""

# 从登录窗口自己加载的 JS / 页面源码里反查课表接口路径。
# 不猜地址：2026-11-26 实测 `/pcapi/kb/list` 是 404，门户真正用的是 `/whdxSchedule/*`。
DISCOVER_JS = r"""
(function(){
  var tok=%s;
  var R = window.__nbApis = {tok:tok, state:'running', paths:[]};
  function scan(text){
    if (!text) return;
    var re = /["'](\/[A-Za-z0-9_\-\/\.]*(?:whdxSchedule|Schedule|Curriculum|curriculum|Kb|KB|kebiao|Course|course|Timetable|Jkb)[A-Za-z0-9_\-\/\.]*)["']/g, m;
    var guard = 0;
    while ((m = re.exec(text)) && guard++ < 4000) {
      var p = m[1];
      if (p.length > 100 || R.paths.indexOf(p) >= 0) continue;
      R.paths.push(p);
    }
  }
  (async function(){
    try { scan(document.documentElement.outerHTML); } catch(e){}
    var srcs = [], seen = {};
    try {
      for (var i=0;i<document.scripts.length;i++){
        var s = document.scripts[i].src;
        if (s && s.indexOf(location.origin) === 0 && !seen[s]) { seen[s]=1; srcs.push(s); }
      }
    } catch(e){}
    try {
      var es = performance.getEntriesByType('resource') || [];
      for (var j=0;j<es.length;j++){
        var u = es[j].name;
        if (/\.js(\?|$)/.test(u) && u.indexOf(location.origin) === 0 && !seen[u]) { seen[u]=1; srcs.push(u); }
      }
    } catch(e){}
    for (var k=0;k<srcs.length && k<40;k++){
      try {
        var r = await fetch(srcs[k], {credentials:'include'});
        scan(await r.text());
      } catch(e){}
    }
    R.state = 'done';
  })();
})();
"""

# 拿一批候选地址各打一枪，看谁的响应体里真有课程字段。
PROBE_JS = r"""
(function(){
  var tok=%s, jobs=%s;
  var R = window.__nbProbe = {tok:tok, state:'running', r:[]};
  var i = 0;
  async function one(k){
    var j = jobs[k], out = {u:j.u, st:0, b:'', m:j.m, body:j.b||''};
    var h = {'X-NB-Skip':'1', 'X-Requested-With':'XMLHttpRequest'};
    if (j.m === 'POST') h['Content-Type'] = 'application/x-www-form-urlencoded; charset=UTF-8';
    try {
      var opt = {method:j.m, credentials:'include', headers:h};
      if (j.m === 'POST' && j.b) opt.body = j.b;
      var r = await fetch(j.u, opt);
      out.st = r.status;
      out.b = (await r.text()).slice(0, 500000);
    } catch(e){ out.e = String(e); }
    R.r[k] = out;
  }
  async function worker(){
    while (true) { var k = i++; if (k >= jobs.length) return; await one(k); }
  }
  (async function(){
    var ws = [];
    for (var w=0; w<8 && w<jobs.length; w++) ws.push(worker());
    try { await Promise.all(ws); } catch(e){}
    R.state = 'done';
  })();
})();
"""

# fetch / XHR 不让改的 header（改了浏览器会静默丢掉或直接报错），重放时剔掉。
_CAP_BLOCK = {
    'cookie', 'host', 'origin', 'referer', 'user-agent', 'accept-encoding',
    'content-length', 'connection', 'transfer-encoding', 'upgrade-insecure-requests',
    'cache-control', 'pragma', 'te', 'trailer',
}


def _usable_headers(h):
    """从抓到的请求头里挑出可以重放的（去掉浏览器独占的那些）。"""
    out = {}
    if not isinstance(h, dict):
        return out
    for k, v in h.items():
        n = str(k).strip()
        ln = n.lower()
        if not n or ln in _CAP_BLOCK or ln.startswith('sec-') or ln.startswith(':'):
            continue
        if v is None:
            continue
        out[n] = str(v)[:400]
    return out


def _pick_capture_url(recipe):
    """从抓包配方里挑一条最像「课表请求」的 URL。

    PC 版的接口名猜不到，所以三条线索一起打分：URL 里有课表字样、带 date 参数、
    响应体比较大（整学期课表通常不小）。
    """
    best = None
    for r in recipe or []:
        if not isinstance(r, dict):
            continue
        u = str(r.get('u') or '')
        if not u or u.startswith('data:') or u.startswith('blob:'):
            continue
        score = 0
        if re.search(r'curriculum|kbList|kbcx|timetable|schedule|kebiao|kcb', u, re.I):
            score += 3
        if 'date=' in u:
            score += 2
        try:
            if int(r.get('n') or 0) > 500:
                score += 1
        except (TypeError, ValueError):
            pass
        if score and (best is None or score > best[0]):
            best = (score, u)
    return best[1] if best else None


def _week_of(url, d0, nweeks):
    """从请求 URL 的 date= 参数反推第几周；推不出来返回 None。"""
    import datetime as _dt
    m = re.search(r'[?&]date=(\d{4}-\d{2}-\d{2})', str(url or ''))
    if not m:
        return None
    try:
        d = _dt.datetime.strptime(m.group(1), '%Y-%m-%d').date()
    except Exception:
        return None
    w = (d - d0).days // 7 + 1
    return w if 1 <= w <= nweeks else None


def _as_list(v):
    """evaluate_js 可能已经把 JSON 解析好了，也可能还是字符串。"""
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            return []
    return v if isinstance(v, list) else []


def _align_week1(rows, d0, nweeks):
    """把「本学期第一个有课的周」对齐成第 1 周，返回新的第 1 周周一。

    为什么要对齐：抓取起点是「今天往前 24 周」，那只是扫描窗口 —— 里面既有
    上一个学期也有寒暑假。原样把下标当周次，`week1` 会落在暑假里，首页算出来
    的「第几周」偏十几周，课表就全错位。

    做法：从「本周」往两边找最近的有课周当锚点，再从这个锚点往前扩，
    连续两个空周就当作学期边界。寒暑假是整段空的，所以边界正好落在开学那周。
    """
    import datetime as _dt
    present = set()
    for r in rows:
        for w in (r.get('weeks') or []):
            present.add(w)
    today = _dt.date.today()
    if not present:
        # 拿不到周次（接口返回整学期）：让「本周」当第 1 周，反正这种课每周都显示
        return today - _dt.timedelta(days=today.weekday())

    ti = (today - d0).days // 7 + 1
    anchor = None
    for d in range(0, max(nweeks, 40)):
        for c in (ti - d, ti + d):
            if c in present:
                anchor = c
                break
        if anchor:
            break
    if anchor is None:
        anchor = min(present)

    start, gap, w = anchor, 0, anchor - 1
    while w >= 1:
        if w in present:
            start, gap = w, 0
        else:
            gap += 1
            if gap >= 2:            # 连续两周没课 = 假期，学期到这就断了
                break
        w -= 1
    off = start - 1
    if off <= 0:
        return d0
    for r in rows:
        if r.get('weeks'):
            r['weeks'] = [x - off for x in r['weeks'] if x - off >= 1]
            r['rawWeek'] = ','.join(str(x) for x in r['weeks'])[:24]
    new0 = d0 + _dt.timedelta(days=7 * off)
    _dbg("[zhlj] align week1 %s -> %s (off=%d, anchor=%d)" % (
        d0.isoformat(), new0.isoformat(), off, anchor))
    return new0


# WebView2 网络层记录到的请求（URL / 方法 / 请求头）。
# 这是最可靠的一路：不依赖 JS 注入时机，网页一发请求就能拿到 ——
# 等价于人工「Copy as cURL」，只是自动化了。响应体拿不到，但重放只要配方。
_NET_REQS = []
_NET_MAX = 240
_GRAB_REASON = ''
_SKIP_HDR = 'x-nb-skip'


def _net_push(req):
    try:
        u = str(getattr(req, 'url', '') or '')
        m = str(getattr(req, 'method', '') or 'GET').upper()
        h = dict(getattr(req, 'headers', {}) or {})
        low = {str(k).lower() for k in h}
        if _SKIP_HDR in low:                # 我们自己发的重放请求，别记（否则自我污染）
            return
        _NET_REQS.append({'u': u, 'm': m, 'h': h})
        if len(_NET_REQS) > _NET_MAX:
            del _NET_REQS[:-_NET_MAX]
    except Exception:
        pass


def _net_candidates():
    """网络记录里的候选请求，新的优先，剔掉静态资源和已知无效的移动接口。"""
    out = []
    for r in reversed(_NET_REQS):
        u = r['u']
        if not u or u.startswith('data:') or u.startswith('blob:'):
            continue
        if re.search(r'\.(js|css|png|jpe?g|gif|webp|svg|woff2?|ttf|ico)(\?|$)', u, re.I):
            continue
        if 'homepageapi' in u:              # 已证明不认 PC 会话
            continue
        out.append(r)
    return out


def _shape_brief(blobs, limit=2):
    """把 JSON 结构压成「顶层有哪些键」——用来在日志里认出陌生格式（不含内容）。"""
    def desc(o):
        if isinstance(o, dict):
            return '{' + ','.join(list(o.keys())[:12]) + '}'
        if isinstance(o, list):
            return '[%d]%s' % (len(o), desc(o[0]) if o else '')
        return type(o).__name__
    out = []
    for b in blobs[:limit]:
        try:
            j = json.loads(b.get('b') or '')
        except Exception:
            continue
        out.append('%s %s' % (str(b.get('u') or '').split('?')[0][-40:], desc(j)))
    return ' | '.join(out)[:300]


def find_hwnd():
    """找宠物自己的窗口句柄。

    **绝不能按标题 FindWindowW**：桌面上「鲸鱼娘.lnk」让 explorer 建了一个
    `Windows.Internal.Shell.TabProxyWindow`，标题也叫「鲸鱼娘」，而且比真窗口
    先被枚举到。之前按标题找就一直拿到这个代理窗口（680×430、位置也不对），
    于是穿透轮询/拖动/置顶全在操作错误的窗口 —— 表现就是「拖不动、点不准」。

    正确做法：枚举顶层窗口，只认属于当前进程、且类名是 WinForms 窗体的那个。
    """
    try:
        if _HWND and _u32.IsWindow(_HWND):
            # 确认这个句柄仍属于本进程（窗口销毁后句柄可能被复用）
            p = ctypes.wintypes.DWORD()
            _u32.GetWindowThreadProcessId(_HWND, ctypes.byref(p))
            if p.value == os.getpid():
                return _HWND
    except Exception:
        pass
    result = [0]
    pid = os.getpid()

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.c_long)
    cls_buf = ctypes.create_unicode_buffer(256)
    txt_buf = ctypes.create_unicode_buffer(256)

    def _cb(h, _):
        p = ctypes.wintypes.DWORD()
        try:
            _u32.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == pid:
                cls_buf[0] = '\0'
                _u32.GetClassNameW(h, cls_buf, 256)
                name = cls_buf.value or ''
                txt_buf[0] = '\0'
                _u32.GetWindowTextW(h, txt_buf, 256)
                # pywebview winforms 窗体类名形如 WindowsForms10.Window.8.app.0.xxx；
                # 同进程还会有一个无标题的隐藏辅助窗体，靠标题排除。
                if name.startswith('WindowsForms') and txt_buf.value == TITLE:
                    result[0] = h
                    return False
        except Exception:
            pass
        return True

    try:
        _u32.EnumWindows(WNDENUMPROC(_cb), 0)
    except Exception:
        pass
    if result[0]:
        globals()['_HWND'] = result[0]
    return result[0]


# ---- Win32 调用必须声明参数类型 ----
# SetWindowPos 的 hWndInsertAfter 传 HWND_TOPMOST(-1) 时，若不做类型声明，
# ctypes 会按 c_int 传 32 位的 0xFFFFFFFF，内核不认这个值 → 直接返回 0，
# 置顶静默失败（这里踩过：日志里一直没有 topmost 位，靠 exstyle 才查出来）。
_u32 = ctypes.WinDLL("user32", use_last_error=True)
_u32.SetWindowPos.argtypes = [
    ctypes.wintypes.HWND, ctypes.wintypes.HWND,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint,
]
_u32.SetWindowPos.restype = ctypes.wintypes.BOOL
_u32.FindWindowW.argtypes = [ctypes.wintypes.LPCWSTR, ctypes.wintypes.LPCWSTR]
_u32.FindWindowW.restype = ctypes.wintypes.HWND
_u32.GetWindowThreadProcessId.argtypes = [ctypes.wintypes.HWND, ctypes.POINTER(ctypes.wintypes.DWORD)]
_u32.GetWindowThreadProcessId.restype = ctypes.wintypes.DWORD
_u32.EnumWindows.argtypes = [ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.c_long), ctypes.c_long]
_u32.EnumWindows.restype = ctypes.wintypes.BOOL
_u32.GetClassNameW.argtypes = [ctypes.wintypes.HWND, ctypes.wintypes.LPWSTR, ctypes.c_int]
_u32.GetClassNameW.restype = ctypes.c_int
_u32.GetWindowTextW.argtypes = [ctypes.wintypes.HWND, ctypes.wintypes.LPWSTR, ctypes.c_int]
_u32.GetWindowTextW.restype = ctypes.c_int
_u32.IsWindow.argtypes = [ctypes.wintypes.HWND]
_u32.IsWindow.restype = ctypes.wintypes.BOOL
_u32.GetWindowLongW.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
_u32.GetWindowLongW.restype = ctypes.c_long
_u32.SetWindowLongW.argtypes = [ctypes.wintypes.HWND, ctypes.c_int, ctypes.c_long]
_u32.SetWindowLongW.restype = ctypes.c_long

DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMSBT_NONE = 1


class _MARGINS(ctypes.Structure):
    _fields_ = [("cxLeftWidth", ctypes.c_int), ("cxRightWidth", ctypes.c_int),
                ("cyTopHeight", ctypes.c_int), ("cyBottomHeight", ctypes.c_int)]


_dwm = ctypes.WinDLL("dwmapi")
_dwm.DwmExtendFrameIntoClientArea.argtypes = [ctypes.wintypes.HWND, ctypes.POINTER(_MARGINS)]
_dwm.DwmExtendFrameIntoClientArea.restype = ctypes.c_long
_dwm.DwmSetWindowAttribute.argtypes = [ctypes.wintypes.HWND, ctypes.c_uint32,
                                       ctypes.c_void_p, ctypes.c_uint32]
_dwm.DwmSetWindowAttribute.restype = ctypes.c_long
_dwm.DwmGetWindowAttribute.argtypes = [ctypes.wintypes.HWND, ctypes.c_uint32,
                                       ctypes.c_void_p, ctypes.c_uint32]
_dwm.DwmGetWindowAttribute.restype = ctypes.c_long

HWND_TOPMOST = ctypes.wintypes.HWND(-1)
HWND_NOTOPMOST = ctypes.wintypes.HWND(-2)
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

# 用户期望的置顶状态（跟随 ◎ 按钮 / 托盘菜单）
_TOPMOST_WANTED = True


def is_topmost(hwnd=None):
    hwnd = hwnd or find_hwnd()
    if not hwnd:
        return False
    return bool(_u32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)


def apply_topmost(on, hwnd=None):
    """设置置顶。返回是否成功。

    hWndInsertAfter 必须用 HWND 类型（c_void_p）传，不能传 Python 的 -1。
    """
    global _TOPMOST_WANTED
    _TOPMOST_WANTED = bool(on)
    try:
        hwnd = hwnd or find_hwnd()
        if not hwnd:
            _dbg("topmost: 没找到窗口")
            return False
        ok = _u32.SetWindowPos(
            hwnd, HWND_TOPMOST if on else HWND_NOTOPMOST,
            0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        )
        _dbg("topmost %s -> ok=%s bit=%s" % (on, bool(ok), is_topmost(hwnd)))
        return bool(ok)
    except Exception as e:
        _dbg("topmost 失败: %r" % (e,))
        return False


def reassert_topmost():
    """被别的操作（改扩展样式、窗口恢复）弄丢置顶时补回来。

    WS_EX_TOPMOST 也是扩展样式里的位，SetWindowLongW 整体重写样式时
    可能把它清掉；穿透轮询又每秒改好几次样式，所以每次改完都要补一次。
    """
    if not _TOPMOST_WANTED:
        return
    hwnd = find_hwnd()
    if hwnd and not is_topmost(hwnd):
        apply_topmost(True, hwnd)


# ---- 鼠标穿透 ----
# 置顶窗口的透明区域也会挡住下面的点击（鱼汤反馈「开桌宠后点不了屏幕」）。
# 现成方案（掘金《桌宠穿透不是一行 SetWindowLong》/ Electron 桌宠同款）：
# 原生层每 ~40ms 轮询全局光标，前端上报可交互矩形；光标在矩形外 →
# 给窗口加 WS_EX_TRANSPARENT 整窗穿透，矩形内 → 去掉。
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000
GWL_EXSTYLE = -20
LWA_ALPHA = 0x00000002


def set_clickthrough(hwnd, on):
    """鼠标穿透：只翻转 WS_EX_TRANSPARENT 位。

    千万不要再补 WS_EX_LAYERED + SetLayeredWindowAttributes：
    逐像素透明是 DWM 合成的，加图层属性会把合成层顶掉，
    表现是整窗变黑或内容消失（这一版踩过两次）。
    """
    try:
        ex = _u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        want = (ex | WS_EX_TRANSPARENT) if on else (ex & ~WS_EX_TRANSPARENT)
        if want != ex:
            _u32.SetWindowLongW(hwnd, GWL_EXSTYLE, want)
            reassert_topmost()
        return True
    except Exception:
        return False


def _mask_opaque(mask, u, v):
    """角色像素命中：u/v 是包围盒内的归一化坐标；掩码未就绪时退回矩形判定。"""
    if not mask:
        return True
    mw, mh, bits = mask
    ix, iy = int(u * mw), int(v * mh)
    for dy in (-2, -1, 0, 1, 2):    # 5×5 扩张：动作/配饰会挪动手脚，别误判成透明
        for dx in (-2, -1, 0, 1, 2):
            x, y = ix + dx, iy + dy
            if 0 <= x < mw and 0 <= y < mh and bits[y * mw + x]:
                return True
    return False


_eval_lock = threading.Lock()


def _eval_async(win, script, drop_if_busy=False):
    """在独立线程里串行执行 evaluate_js。

    两个坑都在实测里踩过：
    1. 直接在轮询线程里调会阻塞，点一次之后整个轮询卡死；
    2. 多个调用并发涌入会把 pywebview 的桥占满，页面跟着卡。
    所以这里统一走一个锁：目光跟随这类高频调用忙时直接丢，点击必须等锁。
    """
    if win is None:
        return
    if drop_if_busy and _eval_lock.locked():
        return

    def _run():
        with _eval_lock:
            try:
                win.evaluate_js(script)
            except Exception as e:
                _dbg("eval failed: %r" % (e,))

    threading.Thread(target=_run, daemon=True).start()


# 手动拖边缘缩放的下限（CSS 像素）。
# 展开态必须留住面板+角色两栏：低于 560 宽会把 3 个标签挤成竖排（踩过）。
# 收起态只有角色，允许缩到 MINI 尺寸。
MIN_FULL_W, MIN_FULL_H = 560, 400
MIN_RESIZE_W, MIN_RESIZE_H = 200, 250


def clickthrough_loop(app_api):
    """穿透轮询 + 原生鼠标代理 + 拖边缘缩放。

    逐像素透明之后窗口本身收不到「透明区域」的鼠标（交给下面的窗口了），
    所以鼠标行为全由这里代劳：
      - 左键点击面板/角色 → evaluate_js 调前端 __tap / __petTap
      - 按住角色移动 → 拖窗口
      - 按住窗口边缘（6px 内）→ 改窗口尺寸，角色跟着缩放
      - 拖边缘/角色期间锁住穿透标志，否则窗口会从光标下被抽走
    """
    user32 = ctypes.windll.user32

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    EDGE = 6            # CSS px：边缘感应宽度
    # 自适应轮询：光标离窗口很远且没按键时降到 10Hz（桌宠全天挂机，
    # 25Hz 空转纯属浪费）；一旦进入窗口外扩 240px 的感应圈立刻回到 25Hz。
    # 240px 余量 > 快速甩鼠标一次慢轮询的位移，保证进窗前已切回快档，
    # 不会出现「点到了却还穿透」的竞态。
    NEAR = 240
    poll = 0.04
    on = False
    was_down = False
    down_at = (0, 0)
    down_target = None
    drag_last = (0, 0)
    last_click = (0, 0, 0)
    resized = False

    while True:
        time.sleep(poll)
        try:
            hwnd = find_hwnd()
            if not hwnd:
                poll = 0.2
                continue
            r = ctypes.wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            ratio = app_api.ratio or 1.0
            wcss = (r.right - r.left) / ratio
            hcss = (r.bottom - r.top) / ratio
            inside = r.left <= pt.x < r.right and r.top <= pt.y < r.bottom
            cx = (pt.x - r.left) / ratio
            cy = (pt.y - r.top) / ratio

            hit = False
            target = None
            if inside:
                # 先判边缘：贴边 6px 内按「缩放窗口」处理
                z = ""
                if cx <= EDGE:
                    z += "l"
                elif cx >= wcss - EDGE:
                    z += "r"
                if cy <= EDGE:
                    z += "t"
                elif cy >= hcss - EDGE:
                    z += "b"
                if z:
                    hit = True
                    target = "edge:" + z
                else:
                    for (rx, ry, rw, rh, kind) in list(app_api.hit_rects):
                        if rx <= cx < rx + rw and ry <= cy < ry + rh:
                            # 角色包围盒里大片透明（头顶/两角）：按像素掩码判，
                            # 透明处就当没命中 → 整窗穿透，不会占桌面点击。
                            if kind == 'whale' and not _mask_opaque(
                                    app_api.hit_mask, (cx - rx) / rw, (cy - ry) / rh):
                                continue
                            hit = True
                            target = kind
                            break

            lmb = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
            rmb = bool(user32.GetAsyncKeyState(0x02) & 0x8000)
            win = app_api._window

            # 光标远离窗口且无任何按键/拖拽 → 慢档；否则保持原有 25Hz
            far = (pt.x < r.left - NEAR or pt.x > r.right + NEAR
                   or pt.y < r.top - NEAR or pt.y > r.bottom + NEAR)
            poll = 0.1 if (far and not lmb and not rmb and not was_down) else 0.04

            if lmb and not was_down:
                down_at = (pt.x, pt.y)
                drag_last = (pt.x, pt.y)
                down_target = target
                resized = False
            elif lmb and was_down and down_target and down_target.startswith("edge:"):
                dx = pt.x - drag_last[0]
                dy = pt.y - drag_last[1]
                if dx or dy:
                    drag_last = (pt.x, pt.y)
                    m = down_target[5:]
                    # 下限按「记录的形态」算，不能按当前宽度：
                    # 收起态拖大后再缩小，若按当前宽度判 mini，就能拖到 680 宽；
                    # 页面随后切回展开态 → 面板挤成竖条、点击矩形全错位。
                    try:
                        mini_now = bool(load_state().get("collapsed"))
                    except Exception:
                        mini_now = (r.right - r.left) <= int(MINI_W * ratio) + 20
                    floor_w = MIN_RESIZE_W if mini_now else MIN_FULL_W
                    floor_h = MIN_RESIZE_H if mini_now else MIN_FULL_H
                    minw = int(floor_w * ratio)
                    minh = int(floor_h * ratio)
                    left, top = r.left, r.top
                    right, bottom = r.right, r.bottom
                    if "l" in m:
                        left = min(left + dx, right - minw)
                    if "r" in m:
                        right = max(right + dx, left + minw)
                    if "t" in m:
                        top = min(top + dy, bottom - minh)
                    if "b" in m:
                        bottom = max(bottom + dy, top + minh)
                    # 走 WinForms 改尺寸，WebView2 子控件才会一起变
                    set_rect(w=right - left, h=bottom - top, x=left, y=top)
                    app_api.px, app_api.py = left, top
                    app_api.cw, app_api.ch = right - left, bottom - top
                    resized = True
            elif lmb and was_down and down_target == "whale":
                dx = pt.x - drag_last[0]
                dy = pt.y - drag_last[1]
                if dx or dy:
                    drag_last = (pt.x, pt.y)
                    app_api.px += dx
                    app_api.py += dy
                    set_rect(x=app_api.px, y=app_api.py)
            elif (not lmb) and was_down:
                moved = abs(pt.x - down_at[0]) + abs(pt.y - down_at[1])
                if down_target and down_target.startswith("edge:"):
                    if resized:
                        _dbg("resized to %sx%s" % (app_api.cw, app_api.ch))
                        st = load_state()
                        st.update({"x": app_api.px, "y": app_api.py,
                                   "w": app_api.cw, "h": app_api.ch,
                                   "wcss": int(round(app_api.cw / ratio)),
                                   "hcss": int(round(app_api.ch / ratio))})
                        save_state(st)
                elif moved < 8 and down_target and win is not None:
                    _dbg("native click %s at css %.0f,%.0f" % (down_target, cx, cy))
                    # 双击展开/收起已按鱼汤要求取消；两次点击只算两次摸摸。
                    if down_target == "whale":
                        _eval_async(win, "window.__petTap && window.__petTap(%.1f)" % cy)
                    else:
                        _eval_async(win, "window.__tap && window.__tap(%.1f, %.1f)" % (cx, cy))
                down_target = None
            was_down = lmb

            # 右键不再做任何事：以前「按住右键上下划 → 缩放角色」用的是全局
            # 按键轮询，桌面上随便右键都会把角色拉大缩小，鱼汤嫌误触，整块删掉。
            # 缩放只保留滚轮（在角色上滚）和设置里的 大小 ＋/－。

            # 穿透：左键按住时锁住当前状态，避免窗口从光标下被抽走
            if lmb:
                continue
            want = not hit
            ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            cur = bool(ex & WS_EX_TRANSPARENT)
            if want != cur:
                if set_clickthrough(hwnd, want):
                    if want != on:
                        _dbg("ct -> %s inside=%s hit=%s rects=%d" % (want, inside, hit, len(app_api.hit_rects)))
                    on = want
        except Exception as e:
            _dbg("loop error: %r" % (e,))


def clamp_to_screen():
    """把窗口整体拉回屏幕内。

    切换形态（展开/收起）、多屏或缩放变化后，窗口可能有一截跑到屏幕外，
    表现为「右边一半是黑的」。必须在最终尺寸确定之后再算一次。
    """
    try:
        hwnd = find_hwnd()
        if not hwnd:
            return
        r = ctypes.wintypes.RECT()
        _u32.GetWindowRect(hwnd, ctypes.byref(r))
        w, h = r.right - r.left, r.bottom - r.top
        scr_w = _u32.GetSystemMetrics(0)
        scr_h = _u32.GetSystemMetrics(1)
        x = max(0, min(r.left, scr_w - w))
        y = max(0, min(r.top, scr_h - h))
        if (x, y) != (r.left, r.top):
            _dbg("clamp: %s,%s -> %s,%s (%sx%s)" % (r.left, r.top, x, y, w, h))
            set_rect(x=x, y=y)
            _u32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                              SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    except Exception as e:
        _dbg("clamp failed: %r" % (e,))


def apply_size(win, w, h, x=None, y=None):
    """改窗口尺寸必须走 WinForms 的 Form.Size。

    直接用 SetWindowPos 改外层 HWND 时，WebView2 是 WinForms 的子控件，
    它不会重新布局 —— 结果是窗口变大了、页面还是原来那么小（面板被挤成一条）。
    """
    from System import Action
    from System.Drawing import Point, Size

    def _apply():
        f = win.native
        f.Size = Size(int(w), int(h))
        if x is not None and y is not None:
            f.Location = Point(int(x), int(y))

    win.native.Invoke(Action(_apply))


def set_rect(w=None, h=None, x=None, y=None):
    """直接调 SetWindowPos。

    pywebview 的窗口尺寸在 Windows 上会被按「逻辑像素」钳到工作区高度，
    400×726 的窗口只能拿到一半（内容被裁成左上角）。这里绕开它自己设。
    """
    try:
        hwnd = find_hwnd()
        if not hwnd:
            return False
        r = ctypes.wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
        cur_w, cur_h = r.right - r.left, r.bottom - r.top
        w = cur_w if w is None else int(w)
        h = cur_h if h is None else int(h)
        x = r.left if x is None else int(x)
        y = r.top if y is None else int(y)
        size_changed = (w, h) != (cur_w, cur_h)
        if _WINDOW is not None and size_changed:
            try:
                # 只改 Size，位置交给后面的 SetWindowPos：
                # apply_size 是投递到 UI 线程异步执行的，如果把 Location 也写进去，
                # 它会晚于 SetWindowPos 生效，把位置又拉回旧值（踩过）。
                apply_size(_WINDOW, w, h)
            except Exception as e:
                _dbg("apply_size failed: %r" % (e,))
        # 无论走哪条路，最后都用 SetWindowPos 把位置尺寸钉死
        # （WinForms 的 Location 会自己按 DPI 缩放，不能全信）
        _u32.SetWindowPos(
            hwnd, None, x, y, w, h,
            SWP_NOZORDER | SWP_NOACTIVATE | SWP_SHOWWINDOW
        )
        # 改尺寸会让 DWM 的扩边区失效（展开/收起、拖边缘都见过整窗变灰），
        # 异步补一次玻璃板；只动位置时不补。
        if size_changed:
            _reassert_glass_async()
        # 尺寸/位置变化后 WinForms 可能重排 z 序，补一次置顶
        reassert_topmost()
        return True
    except Exception:
        return False


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _blob(data):
    buf = ctypes.create_string_buffer(data, len(data))
    return _DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte))), buf


def _dpapi_protect(data):
    """用当前 Windows 用户的 DPAPI 加密；换用户/换机器解不开。"""
    in_blob, _keep = _blob(data)
    out = _DATA_BLOB()
    if not ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("CryptProtectData failed: %s" % ctypes.GetLastError())
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def _dpapi_unprotect(data):
    in_blob, _keep = _blob(data)
    out = _DATA_BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("CryptUnprotectData failed: %s" % ctypes.GetLastError())
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.wintypes.UINT),
                ("dwTime", ctypes.wintypes.DWORD)]


def _global_idle_seconds():
    """全局键鼠空闲秒数；拿不到返回 None。

    GetLastInputInfo 只给 32 位 tick，49.7 天回绕一次，所以差值也按 32 位取模。
    这是「人是否在电脑前」的唯一依据，不用桌宠窗口内的 mousemove：
    对方在别的窗口打字时，桌宠一样应该算「在电脑前」。
    """
    try:
        info = _LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(info)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
            return None
        now = ctypes.windll.kernel32.GetTickCount64() & 0xFFFFFFFF
        return ((now - int(info.dwTime)) & 0xFFFFFFFF) / 1000.0
    except Exception:
        return None


class Api:
    def __init__(self):
        self._window = None
        self._tray = None
        self._state = load_state()
        # 注意：pywebview 的 create_window(x/y/width/height) 全部是【逻辑像素】，
        # winforms 源码里会自己 ×GetDpiForWindow()/96。
        # 这里的 self.px / self.py 是【物理像素】，只喂给我们自己的
        # SetWindowPos（set_rect），两者不能混用。
        self.px = int(self._state.get("x", px(1180)))
        self.py = int(self._state.get("y", px(220)))
        self.cw = px(int(self._state.get("wcss") or FULL_W))
        self.ch = px(int(self._state.get("hcss") or FULL_H))
        # 物理像素 / CSS 像素 的真实比例，由 calibrate() 量出来
        self.ratio = SCALE
        # 前端上报的可交互矩形（CSS 像素，相对窗口客户区），给穿透轮询用
        self.hit_rects = []
        # 角色像素命中掩码（64×64，1=有角色）；透明处鼠标穿透
        self.hit_mask = None
        self.top = bool(self._state.get("pin", True))


    def update_hitmask(self, m):
        """js_api：前端量出角色实际像素后上报 64×64 透明度掩码。"""
        try:
            w, h = int(m.get('w') or 0), int(m.get('h') or 0)
            d = m.get('d') or []
            _dbg("[js] hitmask raw type=%s len=%s sample=%s" % (
                type(d).__name__, len(d) if hasattr(d, '__len__') else '?', repr(str(d)[:40])))
            if w > 0 and h > 0 and len(d) >= w * h:
                # pywebview 桥可能把 [0,1,...] 变成字符串；字符 '0' 也是 truthy，
                # 直接 `1 if x else 0` 会把整张图判成不透明（踩过）。
                def _bit(x):
                    try:
                        return 1 if int(x) else 0
                    except (TypeError, ValueError):
                        return 0
                self.hit_mask = (w, h, bytes(_bit(x) for x in d[:w * h]))
                _dbg("[js] hitmask %dx%d opq=%d" % (w, h, sum(self.hit_mask[2])))
        except Exception:
            pass

    def update_rects(self, rects):
        """js_api：前端布局变化时上报可交互矩形列表。"""
        try:
            out = []
            for r in (rects or []):
                out.append((float(r.get("x", 0)), float(r.get("y", 0)),
                            float(r.get("w", 0)), float(r.get("h", 0)),
                            str(r.get("kind") or "ui")))
            self.hit_rects = out
        except Exception:
            pass

    def log(self, msg):
        """js_api：前端可以在 debug.log 里留痕，方便排查交互问题。"""
        _dbg("[js] %s" % (msg,))
        return True

    # ---- 业务数据落盘（第二重保险）----
    # localStorage 会随着 WebView2 用户目录/端口变化而「全部消失」，
    # 所以同步一份到 %APPDATA%/WhalePet/data.json，页面启动优先读它。
    def load_data(self):
        try:
            p = _app_dir() / "data.json"
            if p.exists():
                return p.read_text("utf-8-sig")
        except Exception:
            pass
        return ""

    def save_data(self, text):
        """原子写存档：先写临时文件、校验可解析，再 os.replace 换上去。

        - 临时文件每次都用唯一名（mkstemp），并发写不会互相踩掉内容；
        - 任何一步失败都返回 {ok: False, err: ...}，原 data.json 保持上一份可读内容；
        - 成功替换前把旧文件留一份 data.json.prev，坏档也还有得救；
        - 返回值同时兼容老的 True/False 语义（ok 字段）。
        """
        import tempfile
        p = _app_dir() / "data.json"
        tmp = None
        try:
            data = str(text)
            if len(data) < 2:
                raise ValueError("存档内容为空")
            try:
                json.loads(data)          # 只接受能解析的完整 JSON
            except Exception as ex:
                raise ValueError("存档不是合法 JSON（%r）" % (ex,))
            fd, tmp = tempfile.mkstemp(dir=str(_app_dir()), prefix="data.", suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(data)
                f.flush()
                try:
                    os.fsync(f.fileno())
                except Exception:
                    pass
            if p.exists():
                try:
                    prev = _app_dir() / "data.json.prev"
                    prev.write_bytes(p.read_bytes())
                except Exception:
                    pass
            os.replace(tmp, p)
            tmp = None
            return {"ok": True}
        except Exception as e:
            _dbg("save_data failed: %r" % (e,))
            if tmp:
                try:
                    os.unlink(tmp)
                except Exception:
                    pass
            return {"ok": False, "err": "%s: %s" % (type(e).__name__, e)}

    def _key_file(self):
        return _app_dir() / "chatkey.bin"

    def set_key(self, key):
        """js_api：把 API Key 用 DPAPI 加密后单独存盘，不进 data.json。

        data.json 是明文随时可看的，密钥放里面等于裸奔；这里只落一份
        当前用户可解的密文，换用户/换机器都解不开。
        """
        key = str(key or "").strip()
        p = self._key_file()
        if not key:
            try:
                if p.exists():
                    p.unlink()
            except Exception:
                pass
            return {"ok": True, "cleared": True}
        try:
            tmp = p.with_suffix(".tmp")
            tmp.write_bytes(_dpapi_protect(key.encode("utf-8")))
            os.replace(str(tmp), str(p))
            return {"ok": True}
        except Exception as e:
            _dbg("set_key failed: %r" % (e,))
            return {"ok": False, "err": "%s: %s" % (type(e).__name__, e)}

    def has_key(self):
        try:
            return {"ok": True, "has": self._key_file().exists()}
        except Exception:
            return {"ok": True, "has": False}

    def _secret_key(self):
        p = self._key_file()
        if not p.exists():
            return ""
        try:
            return _dpapi_unprotect(p.read_bytes()).decode("utf-8", "replace").strip()
        except Exception as e:
            _dbg("chatkey decrypt failed: %r" % (e,))
            return ""

    def presence(self):
        """js_api：全局键鼠空闲状态，给前端判断「人在不在电脑前」。

        atDesk < 5 分钟；away 5–30 分钟；sleep > 30 分钟。
        锁屏时没有输入，空闲会继续增长，最终落到 sleep，不需要额外 API。
        """
        idle = _global_idle_seconds()
        if idle is None:
            return {"ok": False, "err": "idle-unavailable",
                    "idleSec": 0, "state": "unknown"}
        if idle < 300:
            state = "atDesk"
        elif idle < 1800:
            state = "away"
        else:
            state = "sleep"
        return {"ok": True, "idleSec": round(idle, 1), "state": state}

    def calibrate(self):
        """取得「物理像素 / CSS 像素」的缩放比。

        源码运行时 init_dpi() 能拿到；exe 里因为自带 dpiAware 清单，
        SetProcessDpiAwareness 会失败，但 GetDeviceCaps 依然能读到正确 DPI。
        """
        try:
            self.ratio = get_dpi_scale()
        except Exception:
            self.ratio = SCALE
        _dbg("calibrate: ratio=%.3f" % self.ratio)
        return self.ratio

    def fit_window(self, css_w, css_h):
        """把窗口调成正好容纳 css_w × css_h 个 CSS 像素，并钳进屏幕。"""
        try:
            self.calibrate()
            w = int(round(css_w * self.ratio))
            h = int(round(css_h * self.ratio))
            self.cw, self.ch = w, h
            x, y = self._clamp(self.px, self.py, w, h)
            self.px, self.py = x, y
            _dbg("fit_window: %sx%s css -> %sx%s phys @ %s,%s" % (css_w, css_h, w, h, x, y))
            set_rect(w=w, h=h, x=x, y=y)
        except Exception as e:
            _dbg("fit_window error: %r" % (e,))

    @staticmethod
    def _clamp(x, y, w, h):
        """把窗口位置钳进屏幕，避免整块跑到屏幕外。"""
        try:
            scr_w = ctypes.windll.user32.GetSystemMetrics(0)
            scr_h = ctypes.windll.user32.GetSystemMetrics(1)
            x = max(0, min(int(x), scr_w - int(w)))
            y = max(0, min(int(y), scr_h - int(h)))
        except Exception:
            pass
        return x, y

    # ---- 拖动：自己记坐标，只改位置 ----
    def nudge(self, dx, dy):
        try:
            self.px += int(round(float(dx) * self.ratio))
            self.py += int(round(float(dy) * self.ratio))
            set_rect(x=self.px, y=self.py)
        except Exception:
            pass

    # ---- 展开 / 收起：右下角为锚点 ----
    def set_mode(self, mode):
        try:
            # 折叠状态一并写进状态文件，下次启动直接是上次的样子
            st = load_state()
            st["collapsed"] = (mode == "mini")
            save_state(st)
            if os.environ.get("WHALEPET_NO_WINOP"):
                return

            if mode == "mini":
                cw, ch = MINI_W, MINI_H
            else:
                # 记住用户拖边缘调出来的大小（展开态不许小于面板+角色两栏）
                cw = max(MIN_FULL_W, int(st.get("wcss") or FULL_W))
                ch = max(MIN_FULL_H, int(st.get("hcss") or FULL_H))
            self.calibrate()
            w, h = int(round(cw * self.ratio)), int(round(ch * self.ratio))
            # 尺寸已经对了就别再挪 —— 页面启动时会重复上报一次模式，
            # 每挪一次锚点都会累加偏移，窗口就跑出屏幕了（踩过）。
            hwnd = find_hwnd()
            if hwnd:
                r0 = ctypes.wintypes.RECT()
                _u32.GetWindowRect(hwnd, ctypes.byref(r0))
                if (r0.right - r0.left, r0.bottom - r0.top) == (int(self.cw), int(self.ch)) and (int(self.cw), int(self.ch)) == (w, h):
                    return
            self.px += self.cw - w
            self.py += self.ch - h
            self.cw, self.ch = w, h
            set_rect(w=w, h=h, x=self.px, y=self.py)
            # apply_size 是投递到 UI 线程的，等它落地再按真实尺寸钳一次
            time.sleep(0.25)
            clamp_to_screen()
        except Exception:
            pass

    def glass_info(self):
        """给调试脚本用：一次性拿到透明链路的全部状态。

        backdrop 1/0 = 正常（无系统背板）；2/3/4 = 被系统背板盖住（会变灰）。
        """
        out = {"backdrop": glass_state()}
        try:
            f = self._window.native
            out["back_color"] = str(f.BackColor)
            out["shim"] = bool(getattr(f, "_whale_theme_shim", False))
            try:
                out["def_bg"] = str(f.browser.webview.DefaultBackgroundColor)
            except Exception:
                out["def_bg"] = "?"
        except Exception as e:
            out["err"] = repr(e)
        return out

    def get_collapsed(self):
        """页面启动时问一次收起状态，跟 Python 侧（也就是窗口实际尺寸）对齐。"""
        try:
            return bool(load_state().get("collapsed"))
        except Exception:
            return False

    def get_pin(self):
        """页面启动时问一次：以 Python 侧记住的状态为准（托盘可能改过）。"""
        return bool(getattr(self, "top", True))

    def set_top(self, on):
        if os.environ.get("WHALEPET_NO_WINOP"):
            return False
        on = bool(on)
        self.top = on
        # 记住偏好：重启后仍按这个状态置顶
        try:
            st = load_state()
            st["pin"] = on
            save_state(st)
        except Exception:
            pass
        return apply_topmost(on)

    def notify(self, title, message):
        try:
            self._window.evaluate_js(
                "window.__nativeNotify && window.__nativeNotify(%s, %s)"
                % (json.dumps(title, ensure_ascii=False), json.dumps(message, ensure_ascii=False))
            )
        except Exception:
            pass

    def toast(self, title, message):
        """js_api：真正的系统通知。

        以前 notify 只是把话回抛给页面弹气泡，人不在电脑前就完全看不到。
        有托盘就用 Windows 气泡（pystray 的 Icon.notify）。
        没有托盘不再回抛气泡——前端在调 toast 之前已经按自己的文案弹过气泡了，
        再回抛一次会用通知正文把庆祝文案顶掉（v115 测试抓到的）。
        """
        try:
            t = self._tray
            if t is not None:
                threading.Thread(
                    target=lambda: t.notify(str(message), str(title)),
                    daemon=True).start()
                return {"ok": True, "via": "tray"}
        except Exception as e:
            _dbg("toast failed: %r" % (e,))
        return {"ok": False, "via": "none"}

    _SOUNDS = {"focus": "focus_done.wav", "break": "break_done.wav",
               "warn5": "warn_5min.wav", "warn1": "warn_1min.wav"}

    def sound(self, kind="focus"):
        """js_api：播一下提示音（异步，不阻塞 UI）。

        wav 是自己合成的（tools/make_chime.py），两个一共 100KB 左右；
        文件万一丢了就退回 Windows 自带的 SystemNotification，不会静默。
        """
        name = self._SOUNDS.get(str(kind), "focus_done.wav")
        p = BASE / "assets" / "sound" / name
        try:
            import winsound
        except Exception as e:
            _dbg("sound: no winsound %r" % (e,))
            return {"ok": False, "why": "no winsound"}
        try:
            if p.exists():
                winsound.PlaySound(str(p), winsound.SND_FILENAME
                                   | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                return {"ok": True, "file": name, "bytes": p.stat().st_size}
            winsound.PlaySound("SystemNotification", winsound.SND_ALIAS | winsound.SND_ASYNC)
            return {"ok": True, "file": "SystemNotification"}
        except Exception as e:
            _dbg("sound failed: %r" % (e,))
            return {"ok": False, "why": str(e)}

    def weather(self):
        """js_api：抓一次天气。走原生 urllib 而不是前端 fetch，
        一是躲开 CORS，二是 webview 里跨域总被拦。
        wttr.in 免费、不要 key；失败就返回 None，前端静默隐藏。"""
        try:
            import urllib.request
            req = urllib.request.Request(
                "https://wttr.in/?format=j1&lang=zh",
                headers={"User-Agent": "curl/8.0"},
            )
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
            cur = (data.get("current_condition") or [{}])[0]
            area = ""
            try:
                area = ((data.get("nearest_area") or [{}])[0]
                        .get("areaName") or [{}])[0].get("value", "")
            except Exception:
                pass
            desc = ""
            for key in ("lang_zh", "weatherDesc"):
                try:
                    desc = (cur.get(key) or [{}])[0].get("value", "") or ""
                except Exception:
                    desc = ""
                if desc:
                    break
            out = {
                "temp": cur.get("temp_C"),
                "feels": cur.get("FeelsLikeC"),
                "code": int(cur.get("weatherCode") or 0),
                "desc": desc,
                "city": area,
            }
            try:                      # 日志本身别再拖垮功能：格式符写错也会被这里兜住
                _dbg("[weather] ok temp=%s C code=%s city=%s" % (out["temp"], out["code"], area))
            except Exception:
                pass
            return out
        except Exception as e:
            _dbg("[weather] fail %s" % (e,))
            return None

    # ---- 武大课表：浏览器按钮推过来的那一份 ----
    def whu_bridge(self):
        """js_api：告诉前端接收口在哪个端口（用于提示与自查）。"""
        return {'ok': True, 'port': _WHU_BRIDGE_PORT or WHU_BRIDGE_PORT,
                'on': bool(_WHU_BRIDGE_PORT)}

    def whu_take(self):
        """js_api：取走待预览的武大课表（取一次就清空，避免重复弹预览）。"""
        if not _WHU_INBOX:
            return None
        data = dict(_WHU_INBOX)
        data['items'] = list(_WHU_INBOX.get('items') or [])
        _WHU_INBOX.clear()
        _dbg('[whu] take items=%d' % len(data.get('items') or []))
        return data

    def whu_parse(self, payload):
        """js_api：把浏览器读到的行归一化成课程（纯本地，不写盘）。"""
        try:
            if not whu_import:
                return {'ok': False, 'err': '武大课表模块没加载'}
            courses, rep = whu_import.normalize(payload)
            if not courses:
                return {'ok': False, 'err': '这一页没读到课程，去官网点「查询」确认课表已经显示',
                        'report': rep}
            return {'ok': True, 'courses': courses, 'report': rep}
        except Exception as e:
            _dbg('[whu] parse fail %r' % (e,))
            return {'ok': False, 'err': '解析出错：%s' % (e,)}

    # ---- 桌宠内置登录窗口：登录 → 个人课表查询 → 自动查询 → 读表 ----
    def jwgl_login_import(self):
        """打开登录窗口并自动走完全程；进度用 jwgl_status 轮询。"""
        return start_jwgl_import(self, 'open')

    def jwgl_refresh(self):
        """窗口还开着时，换了学期/点了查询后重新读一遍当前页。"""
        return start_jwgl_import(self, 'refresh')

    def jwgl_status(self):
        return dict(_JWGL_STATE)

    def jwgl_close(self):
        global _JWGL_WIN
        try:
            if _JWGL_WIN is not None:
                _JWGL_WIN.destroy()
        except Exception:
            pass
        _JWGL_WIN = None
        return _jwgl_set('idle', '登录窗口已关闭')

    def import_schedule(self, raw):
        """js_api：把 DevTools 复制来的 JSON / cURL / ICS 解析成课程列表。

        全程本地：cURL 里带的是用户自己复制的登录 Cookie，重放也只发生在
        她自己的机器上，不经过我们任何服务器。日志只记条数，不记内容。
        """
        try:
            if not schedule_import:
                return {"ok": False, "err": "导入模块没加载"}
            rows, err, rep = schedule_import.import_schedule(raw)
            if err:
                return {"ok": False, "err": err, "report": rep}
            _dbg("[schedule] imported %d courses, %d skipped"
                 % (len(rows), len(rep.get('skipped') or [])))
            return {"ok": True, "courses": rows, "report": rep}
        except Exception as e:
            _dbg("[schedule] fail %s" % (e,))
            return {"ok": False, "err": str(e)[:200]}

    # ---- 智慧珞珈：真人登录 + 在登录会话里抓课表 ----
    # 设计要点（别改错）：
    #  1) 登录窗口是普通窗口：不透明、不置顶、不受桌宠穿透轮询影响；
    #  2) 账号密码由鱼汤在窗口里自己输（CAS/短信/扫码都行），**不经过本文件**，
    #     我们一行密码都不读、不存、不打印；
    #  3) 抓课时在登录窗口的 WebView2 会话里用 JS 同源 fetch —— Cookie 由浏览器
    #     自己带上，我们只拿到课表 JSON，日志里不出现任何凭据。
    def open_schedule_login(self):
        """js_api：打开（或复用）智慧珞珈登录窗口。返回是否成功。"""
        global _LOGIN_WINDOW
        import webview as _wv
        try:
            if _LOGIN_WINDOW is not None:
                try:
                    _LOGIN_WINDOW.show()
                    _LOGIN_WINDOW.restore()
                    return True
                except Exception:
                    pass
            def _mk():
                w = _wv.create_window(
                    "智慧珞珈 · 登录后抓课表",
                    url=ZHLJ_HOME,
                    width=430, height=820, min_size=(360, 600),
                    resizable=True, on_top=False,
                )
                def _closed():
                    globals()['_LOGIN_WINDOW'] = None
                    _dbg("[zhlj] login window closed")
                try:
                    w.events.closed += _closed
                except Exception:
                    pass
                globals()['_LOGIN_WINDOW'] = w
                del _NET_REQS[:]        # 新窗口新会话，旧记录没意义
                self._hook_net(w)       # 网络层：网页发什么请求都能记到（含请求头）
                _dbg("[zhlj] login window opened")
                # 登录期间不断补钩子：SPA 每次跳路由都会换掉 window，不补就抓不到
                threading.Thread(target=self._watch_capture, args=(w,), daemon=True).start()
            th = threading.Thread(target=_mk, daemon=True)
            th.start()
            th.join(6)
            return _LOGIN_WINDOW is not None
        except Exception as e:
            _dbg("[zhlj] open fail %s" % (e,))
            return False

    def close_schedule_login(self):
        """js_api：抓完关掉登录窗口，避免一直挂着一个浏览器。"""
        global _LOGIN_WINDOW
        try:
            w = _LOGIN_WINDOW
            if w is not None:
                w.destroy()
            _LOGIN_WINDOW = None
            _dump_net_diag('close')
            return True
        except Exception:
            _LOGIN_WINDOW = None
            _dump_net_diag('close-fail')
            return False

    def _js(self, win, expr):
        """在登录窗口里执行 JS 并取回值；evaluate_js 返回的是已解析对象。"""
        try:
            v = win.evaluate_js(expr)
            return v
        except Exception as e:
            _dbg("[zhlj] js fail %s" % (e,))
            return None

    def _install_capture(self, win):
        """给登录窗口里的网页装上抓包钩子（幂等，重复注入无副作用）。"""
        try:
            return win.evaluate_js(CAPTURE_JS)
        except Exception:
            return None

    def _wait_tok(self, win, tok, key, seconds=45):
        """等到注入的 async IIFE 真的跑完。tok 防止读到上一次留下的 state='done'。"""
        for _ in range(seconds * 2):
            time.sleep(0.5)
            try:
                v = self._js(win, "JSON.stringify((function(){var x=window.%s;"
                                  "return x&&String(x.tok)===%s?x.state:null;})())"
                             % (key, json.dumps(tok)))
            except Exception:
                v = None
            if v == 'done':
                return True
        return False

    def _discover_apis(self, win):
        """从登录窗口自己的 JS / 页面源码里反查课表接口路径（不再猜地址）。"""
        tok = str(int(time.time() * 1000))
        try:
            win.evaluate_js(DISCOVER_JS % json.dumps(tok))
        except Exception as e:
            _dbg("[zhlj] discover inject fail %s" % (e,))
            return []
        if not self._wait_tok(win, tok, '__nbApis', 40):
            _dbg("[zhlj] discover timeout")
            return []
        paths = _as_list(self._js(win,
                                  "JSON.stringify(window.__nbApis&&window.__nbApis.paths||[])"))
        out = []
        for p in paths:
            if not isinstance(p, str) or not p.startswith('/'):
                continue
            p = p.split('?')[0].split('#')[0]
            if p not in out:
                out.append(p)
        _dbg("[zhlj] discovered api paths=%d %s" % (len(out), ','.join(out[:14])[:300]))
        return out[:80]

    def _probe_urls(self, win, jobs):
        """按给定配方逐个打一枪；每个响应都记样本，便于一次定位。"""
        jobs = [j for j in jobs if isinstance(j, dict) and j.get('u')][:24]
        if not jobs:
            return []
        tok = str(int(time.time() * 1000))
        try:
            win.evaluate_js(PROBE_JS % (json.dumps(tok), json.dumps(jobs)))
        except Exception as e:
            _dbg("[zhlj] probe inject fail %s" % (e,))
            return []
        if not self._wait_tok(win, tok, '__nbProbe', 70):
            _dbg("[zhlj] probe timeout")
            return []
        raw = _as_list(self._js(win, "JSON.stringify(window.__nbProbe&&window.__nbProbe.r||[])"))
        good = []
        for p in raw:
            if not isinstance(p, dict):
                continue
            body = str(p.get('b') or '')
            _dbg("[zhlj] probe %s %s st=%s len=%d sample=%s" % (
                p.get('m'), re.sub(r'([?&][^=]*=)[^&]*', r'\1***', str(p.get('u')))[:64],
                p.get('st'), len(body), body[:180].replace('\n', ' ')))
            if body and re.search(r'curriculumList|kbList|kcmc|courseName|fromClass|'
                                  r'classroom|xqj|zcd|课程名|任课|教师', body, re.I):
                good.append(p)
        _dbg("[zhlj] probe jobs=%d hit=%d" % (len(jobs), len(good)))
        return good

    def _watch_capture(self, win):
        """网页每跳一次，window 上的补丁就没了 —— 所以登录期间每秒补一次。"""
        time.sleep(1.2)
        for _ in range(1800):
            if _LOGIN_WINDOW is not win:
                return
            self._install_capture(win)
            time.sleep(1.0)

    def capture_status(self):
        """js_api：给前端显示「已经抓到几条课表请求」，让她知道该去点课表页了。"""
        win = _LOGIN_WINDOW
        if win is None:
            return {"ok": False, "n": 0, "logged_in": False}
        try:
            v = self._js(win, "JSON.stringify((function(){"
                              "var a=(window.__nbCap||[]),n=0,p=[];"
                              "for(var i=0;i<a.length;i++){"
                              "if(/curriculum|kbList|kcmc|courseName|xqj|zcd|fromClass|classroom/i.test(a[i].b||'')){n++;"
                              "p.push(String(a[i].u||'').split('?')[0].slice(0,80));}}"
                              "return {n:n, p:p, url:location.href};})())")
            d = v if isinstance(v, dict) else (json.loads(v) if isinstance(v, str) and v else {})
            if not isinstance(d, dict):
                d = {}
            url = str(d.get("url") or "")
            low = url.lower()
            return {"ok": True, "n": int(d.get("n") or 0),
                    "paths": [str(x) for x in (d.get("p") or [])][:3],
                    "logged_in": ("caslogin" not in low) and ("login" not in low)}
        except Exception:
            return {"ok": False, "n": 0, "logged_in": False}

    def _hook_net(self, win):
        """挂在 WebView2 网络层：网页发什么请求，这里就记一条（含请求头）。

        比 JS 钩子可靠 —— 不依赖注入时机，网页脚本还没跑起来也能记到。
        """
        try:
            def _on_req(req):
                _net_push(req)
            win.events.request_sent += _on_req
            _dbg("[zhlj] net hook attached")
            return True
        except Exception as e:
            _dbg("[zhlj] net hook fail %s" % (e,))
            return False

    def _rows_from_caps(self, caps, d0, nweeks):
        """从抓到的响应体里解出课程。两种结构都试：
        curriculumList（周次靠 URL 的 date 推）和自带周次的行（kcmc/xqj/jc/zcd）。"""
        payload, plain = [], []
        for c in caps:
            if not isinstance(c, dict):
                continue
            try:
                body = json.loads(c.get('b') or '')
            except Exception:
                continue
            if schedule_import.zhlj_days(body):
                w = _week_of(c.get('u'), d0, nweeks)
                if w is None:
                    # 不知道是哪一周：按「每周都上」处理，至少不漏课
                    payload.extend({'week': i + 1, 'data': body} for i in range(nweeks))
                else:
                    payload.append({'week': w, 'data': body})
                continue
            rows2 = schedule_import.normalize(body)
            if not rows2:
                rows2 = schedule_import.deep_rows(body)   # 门户换壳后的兜底解析
            if rows2:
                plain.extend(rows2)
        rows = schedule_import.parse_zhlj_weeks(payload) if payload else []
        if not rows and plain:
            seen, rows = set(), []
            for r in plain:
                k = (r['name'], r['day'], r['start'], r['end'], r['place'], r['teacher'])
                if k in seen:
                    continue
                seen.add(k)
                r = dict(r)
                r['id'] = None
                rows.append(r)
            rows.sort(key=lambda r: (r['day'], r['start'], r['name']))
        if rows:
            _dbg("[zhlj] capture-body hit caps=%d rows=%d plain=%d" % (len(caps), len(rows), len(plain)))
        elif caps:
            _dbg("[zhlj] body shape unknown caps=%d brief=%s" % (len(caps), _shape_brief(caps)))
        return rows

    def _rows_from_bodies(self, win, d0, nweeks):
        raw = self._js(win, "JSON.stringify((window.__nbCap||[]).filter(function(r){"
                            "return r.b && /curriculum|kbList|kcmc|courseName|xqj|zcd|fromClass|classroom/i.test(r.b);})"
                            ".map(function(r){return {u:r.u,m:r.m,h:r.h,st:r.st,"
                            "b:(r.b||'').slice(0,800000)};}))")
        return self._rows_from_caps(_as_list(raw), d0, nweeks)

    def _pick_recipe(self, win):
        """挑一条最像课表请求的配方：url + 请求头 + 方法（网络层优先）。"""
        cands = []
        for r in _as_list(self._js(win, "sessionStorage.getItem('__nbRecipe') || ''")):
            if isinstance(r, dict) and str(r.get('u') or ''):
                cands.append({'u': str(r['u']), 'h': r.get('h') or {}, 'm': 'GET', 'src': 'js'})
        for r in _net_candidates():
            cands.append({'u': r['u'], 'h': r['h'], 'm': r['m'], 'src': 'net'})
        best = None
        for c in cands:
            u = c['u']
            if 'homepageapi' in u:          # 已证明不认 PC 会话
                continue
            if re.search(r'logout|login|/code|captcha|password', u, re.I):
                continue
            score = 0
            # 实战命中：智慧珞珈 PC 版真正的课表接口就是 /pcapi/kb/list?date=
            if '/pcapi/kb' in u:
                score += 8
            elif '/pcapi/' in u:
                score += 1              # 别的 pcapi 只是「可能是接口」，别当课表
            if re.search(r'curriculum|kbList|kbcx|timetable|schedule|kebiao|kcb|course|kbtb|/kb/', u, re.I):
                score += 3
            if 'date=' in u:
                score += 2
            if c['src'] == 'net':
                score += 1
            if score and (best is None or score > best[0]):
                best = (score, c)
        if not best:
            return None
        c = best[1]
        return {'u': c['u'], 'h': _usable_headers(c['h']), 'm': c['m'], 'src': c['src']}

    def _nudge_page(self, win):
        """她还停在首页时，替她点一下「课表」入口；再不行刷新一次。
        只是触发页面自己的行为，不解析、不修改页面内容。"""
        click_js = (
            "(function(){try{"
            "var els=document.querySelectorAll('a,li,div,span,button');"
            "for(var i=0;i<els.length;i++){var t=(els[i].textContent||'').trim();"
            "if(t&&t.length<=8&&/\u8bfe\u8868|\u8bfe\u7a0b\u8868|\u6211\u7684\u8bfe\u8868/.test(t))"
            "{els[i].click();return 'clicked:'+t;}}"
            "return 'nolink';}catch(e){return 'err';}})()")
        try:
            _dbg("[zhlj] nudge click=%r" % (win.evaluate_js(click_js),))
        except Exception as e:
            _dbg("[zhlj] nudge click fail %s" % (e,))
        for _ in range(12):                     # 等 6 秒看有没有「像课表」的请求
            time.sleep(0.5)
            if self._pick_recipe(win):
                return True
        try:
            win.evaluate_js("location.reload()")
            _dbg("[zhlj] nudge reload")
        except Exception:
            pass
        for _ in range(16):                     # 再等 8 秒
            time.sleep(0.5)
            if self._pick_recipe(win):
                return True
        return False

    def _net_urls_brief(self):
        """日志用：最近请求的路径（去掉 query 值），方便照着适配。"""
        seen, out = set(), []
        for r in reversed(_NET_REQS):
            p = re.sub(r'^https?://[^/]+', '', str(r['u']).split('?')[0])
            if p in seen:
                continue
            seen.add(p)
            out.append('%s %s' % (r['m'], p[:64]))
            if len(out) >= 30:
                break
        return ' | '.join(out)[:900]

    def _replay(self, win, cand, d0, nweeks):
        """用网页自己的配方把整学期重放一遍（cookie 由浏览器带）。"""
        url = cand['u']
        hdrs = dict(cand.get('h') or {})
        hdrs['X-NB-Skip'] = '1'
        dates = [(d0 + datetime.timedelta(days=7 * i)).isoformat() for i in range(nweeks)]
        tok = str(int(time.time() * 1000))
        try:
            win.evaluate_js(REPLAY_JS % (json.dumps(tok), json.dumps(dates),
                                         json.dumps(url), json.dumps(hdrs),
                                         json.dumps(str(cand.get('m') or 'GET').upper())))
        except Exception as e:
            _dbg("[zhlj] replay inject fail %s" % (e,))
            return None
        # 等它真的跑完（认 tok，别把上一次的 'done' 当成这次的结果）
        last, st = -1, None
        for _ in range(200):                    # 最多 100 秒
            time.sleep(0.5)
            try:
                st = win.evaluate_js("JSON.stringify({t:window.__kbReplay&&window.__kbReplay.tok,"
                                     "s:window.__kbReplay&&window.__kbReplay.state,"
                                     "d:window.__kbReplay&&window.__kbReplay.done})")
            except Exception:
                st = None
            if isinstance(st, str):
                try:
                    st = json.loads(st)
                except Exception:
                    st = None
            if not isinstance(st, dict) or str(st.get('t')) != tok:
                continue
            if st.get('s') == 'done':
                break
            if int(st.get('d') or 0) != last:
                last = int(st.get('d') or 0)
                _dbg("[zhlj] replay progress %d/%d" % (last, len(dates)))
        rp = [p for p in _as_list(self._js(win, "JSON.stringify(window.__kbReplay&&window.__kbReplay.payload||[])"))
              if isinstance(p, dict)]
        good = [p for p in rp if isinstance(p.get('data'), dict)
                and schedule_import.zhlj_days(p.get('data'))]
        _dbg("[zhlj] replay src=%s url=%s hdrs=%s weeks=%d ok=%d" % (
            cand.get('src'), re.sub(r'([?&][^=]*=)[^&]*', r'\1***', url)[:90],
            ','.join(sorted(hdrs.keys()))[:120], len(rp), len(good)))
        if good:
            # 20 周里可能有一半是假期/没课，空响应不是错；只有一节课都没有才算失败。
            rows = schedule_import.parse_zhlj_weeks(good)
            if rows:
                # 「每份响应一字不差」不能当判据 —— 一周只上一门的课本来就每周一样。
                # 真正能说明「接口不看 date」的是：连暑假那几周都返回了课，
                # 也就是扫描窗口里**每一周**都有数据。真实学期不可能连续 33 周有课。
                flat = False
                try:
                    ws = {w for r in rows for w in (r.get('weeks') or [])}
                    flat = bool(ws) and len(ws) >= max(8, int(nweeks * 0.9)) and max(ws) >= nweeks
                except Exception:
                    pass
                if flat:
                    _dbg("[zhlj] every scanned week has class -> treat as date-ignored (flat)")
                return {"ok": True, "courses": rows, "weeks_ok": len(good),
                        "weeks_bad": len(rp) - len(good), "mode": "replay", "flat": flat}
        # 有些接口一次返回整学期：直接按单份响应的结构再试一遍
        caps = [{'u': str(p.get('date') or ''), 'b': json.dumps(p.get('data'))}
                for p in rp if isinstance(p, dict) and p.get('data') is not None]
        rows = self._rows_from_caps(caps, d0, nweeks)
        if rows:
            return {"ok": True, "courses": rows, "weeks_ok": 1, "weeks_bad": 0, "mode": "replay-flat"}
        if rp:
            _dbg("[zhlj] replay flat miss brief=%s" % (_shape_brief(caps),))
            try:
                _dbg("[zhlj] replay sample=%s" % (str(rp[0].get('data'))[:260],))
            except Exception:
                pass
        return None

    def _grab_from_capture(self, win, d0, nweeks):
        """三层取数：现成响应体 → 从网页自己挖接口并重放 → 兜底。"""
        self._install_capture(win)
        rows = self._rows_from_bodies(win, d0, nweeks)
        if rows:
            return {"ok": True, "courses": rows, "weeks_ok": 1, "weeks_bad": 0, "mode": "capture-body"}

        # 先看她有没有把课表页打开过（页面自己发过请求就最好办）
        cand = self._pick_recipe(win)
        if not cand:
            self._nudge_page(win)
            cand = self._pick_recipe(win)

        # ---- b=69：直接用诊断文件里确认过的接口，不再挖 JS ----
        # 2026-11-26 的 zhlj_net_diag.json 里明确有：
        #   GET  /whdxIndex/getCurriculum?date=
        #   POST /whdxSchedule/getScheduleData
        #   GET  /whdxSchedule/getNearSchoolTerm
        # b=67 挖 JS 两次各超时 40 秒，纯属浪费时间，先砍掉。
        probe_date = (d0 + datetime.timedelta(days=7 * 12)).isoformat()
        base = 'https://zhlj.whu.edu.cn'
        jobs = [
            {'u': base + '/whdxIndex/getCurriculum?date=' + probe_date, 'm': 'GET'},
            {'u': base + '/whdxIndex/getCurriculum?date=' + probe_date, 'm': 'POST',
             'b': 'date=' + probe_date},
            {'u': base + '/whdxSchedule/getScheduleData', 'm': 'POST', 'b': 'date=' + probe_date},
            {'u': base + '/whdxSchedule/getScheduleData', 'm': 'POST', 'b': ''},
            {'u': base + '/whdxSchedule/getScheduleData?date=' + probe_date, 'm': 'GET'},
            {'u': base + '/whdxSchedule/getNearSchoolTerm', 'm': 'GET'},
        ]
        for r in _net_candidates()[:60]:
            u = str(r.get('u') or '')
            if 'date=' in u and not u.startswith('data:'):
                jobs.append({'u': u, 'm': str(r.get('m') or 'GET').upper()})
        seen = set()
        jobs = [j for j in jobs if (j['u'], j['m'], j.get('b', '')) not in seen
                and not seen.add((j['u'], j['m'], j.get('b', '')))]
        hits = self._probe_urls(win, jobs)
        for h in hits:
            u = str(h.get('u') or '')
            if not u:
                continue
            hdrs = {}
            for r in _net_candidates():
                if str(r.get('u') or '').split('?')[0] == u.split('?')[0]:
                    hdrs = r.get('h') or {}
                    break
            res = self._replay(win, {'u': u, 'h': hdrs, 'm': str(h.get('m') or 'GET').upper(),
                                     'src': 'probe'}, d0, nweeks)
            if res:
                return res

        # 没有命中：把刚才那个「像课表」的网络配方整学期重放一次看看
        if cand:
            res = self._replay(win, cand, d0, nweeks)
            if res:
                return res
            rows = self._rows_from_bodies(win, d0, nweeks)
            if rows:
                return {"ok": True, "courses": rows, "weeks_ok": 1, "weeks_bad": 0, "mode": "capture-body2"}

        globals()['_GRAB_REASON'] = ('网页里没找到可用的课表接口。请在登录窗口点开「课表」'
                                     '页面等课程显示出来，再点抓取')
        _dbg("[zhlj] give up net=%d urls=%s" % (len(_NET_REQS), self._net_urls_brief()))
        return None

    def fetch_schedule_via_session(self, week1, nweeks=20):
        """js_api：在登录窗口会话里逐周抓 getCurriculumData，解析成课程表。

        week1: 'YYYY-MM-DD'，第 1 周周一；nweeks: 抓多少周（默认 20）。
        返回 {"ok":..,"courses":[..]} 或 {"ok":False,"err":..}。
        """
        import datetime
        if not schedule_import:
            return {"ok": False, "err": "导入模块没加载"}
        global _LOGIN_WINDOW
        win = _LOGIN_WINDOW
        if win is None:
            return {"ok": False, "err": "请先点『打开登录窗口』并登录"}
        # week1 可留空：从「今天往前 24 周的周一」一直扫到「今天往后 8 周」，
        # 再把「第一个有课的周」对齐成第 1 周、把对应日期回传给前端当 DB.week1。
        # 这样用户什么都不用填，寒暑假的空周也会被自动裁掉（开学那周之前本来就是空的）。
        if str(week1 or '')[:10]:
            auto = False
            try:
                d0 = datetime.datetime.strptime(str(week1)[:10], "%Y-%m-%d").date()
            except Exception:
                return {"ok": False, "err": "开学第一周周一的日期格式不对"}
            nweeks = max(1, min(int(nweeks or 20), 40))
        else:
            auto = True
            today = datetime.date.today()
            d0 = today - datetime.timedelta(days=today.weekday() + 7 * 24)
            nweeks = 33
        dates = [(d0 + datetime.timedelta(days=7 * i)).isoformat() for i in range(nweeks)]

        # 诊断：记登录窗口当前停在哪（只看 host，不记 query 里的任何票据）
        try:
            cur = win.get_current_url() or ''
            safe = re.sub(r'([?&][^=]*=)[^&]*', r'\1***', cur)[:160]
            _dbg("[zhlj] grab start current_url=%s" % safe)
        except Exception:
            pass

        # ---- 第一优先：从「网页自己发的请求」里拿课表 ----
        # 不猜 /mobile/homepageapi 要什么 header —— 她的 PC 版登录是通的，
        # 网页自己一定发过一条能用的课表请求，抄它就行。
        try:
            cap = self._grab_from_capture(win, d0, nweeks)
        except Exception as e:
            _dbg("[zhlj] capture fail %s" % (e,))
            cap = None
        finally:
            _dump_net_diag('grab')
        if isinstance(cap, dict) and cap.get("courses"):
            rows = cap["courses"]
            if auto and cap.get("flat"):
                # 接口不看 date：周次没有意义，就当每周都上，把「本周」定为第 1 周
                today = datetime.date.today()
                d0 = today - datetime.timedelta(days=today.weekday())
                for r in rows:
                    r['weeks'] = None
                    r['rawWeek'] = ''
            elif auto:
                d0 = _align_week1(rows, d0, nweeks)
            cap.pop("flat", None)
            cap["week1"] = d0.isoformat()
            return cap

        # 到这里说明抓包这条路没成功。原来那段「直接打移动接口」的探测从来没成功过
        # （PC 会话一律 8005），留着只会多等 2 秒并给出误导性提示，故已删除。
        return {"ok": False, "err": globals().get('_GRAB_REASON') or '没拿到课表数据，请重试'}

    def chat(self, messages, cfg=None):
        """js_api：OpenAI 兼容的 /chat/completions 代理。

        为什么不在前端直接 fetch：
          1) WebView2 里跨域会被 CORS 拦；
          2) 密钥不该出现在页面上下文 / 日志里。
        返回 {"ok": True, "text": ...} 或 {"ok": False, "err": ...}，前端按 err 提示。
        """
        import urllib.request
        import urllib.error
        try:
            cfg = cfg or {}
            base = str(cfg.get("base") or "").strip()
            key = str(cfg.get("key") or "").strip() or self._secret_key()
            model = str(cfg.get("model") or "").strip() or "gpt-4o-mini"
            if not base:
                return {"ok": False, "err": "还没填接口地址"}
            if not key:
                return {"ok": False, "err": "还没填 API Key"}
            url = base.rstrip("/")
            if not url.endswith("/chat/completions"):
                url = url + "/chat/completions"
            payload = {
                "model": model,
                "messages": messages or [],
                "temperature": float(cfg.get("temp") or 0.85),
                "max_tokens": int(cfg.get("max_tokens") or 400),
                "stream": False,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + key,
                },
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
            text = ""
            try:
                text = data["choices"][0]["message"]["content"] or ""
            except Exception:
                text = ""
            text = text.strip()
            if not text:
                _dbg("[chat] empty content, raw=%s" % (str(data)[:200],))
                return {"ok": False, "err": "接口没返回内容"}
            _dbg("[chat] ok model=%s len=%d" % (model, len(text)))
            return {"ok": True, "text": text}
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                pass
            _dbg("[chat] http %s %s" % (e.code, detail))
            hint = {401: "密钥不对", 403: "没有权限", 404: "地址或模型名不对",
                    429: "太频繁或额度用完了"}.get(e.code, "")
            return {"ok": False, "err": ("HTTP %s %s %s" % (e.code, hint, detail)).strip()[:300]}
        except Exception as e:
            _dbg("[chat] fail %s" % (e,))
            return {"ok": False, "err": str(e)[:200]}

    # ---- 流式聊天 ----
    # pywebview 的 js_api 一次只能返回一个结果，没法直接 yield。
    # 所以这里开个线程读 SSE，边读边 evaluate_js 调 window.__chatChunk，
    # 结束时 __chatDone / __chatErr 收尾。前端只认这三个回调。
    def chat_stream(self, messages, cfg=None):
        cfg = cfg or {}
        base = str(cfg.get("base") or "").strip()
        key = str(cfg.get("key") or "").strip() or self._secret_key()
        model = str(cfg.get("model") or "").strip() or "gpt-4o-mini"
        if not base:
            return {"ok": False, "err": "还没填接口地址"}
        if not key:
            return {"ok": False, "err": "还没填 API Key"}
        if getattr(self, "_stream_busy", False):
            return {"ok": False, "err": "上一句还没说完"}
        self._stream_stop = False
        self._stream_busy = True
        threading.Thread(target=self._stream_worker,
                         args=(messages or [], base, key, model, cfg),
                         daemon=True).start()
        return {"ok": True}

    def chat_cancel(self):
        self._stream_stop = True
        return {"ok": True}

    def _emit(self, js):
        win = self._window
        if win is None:
            return
        _eval_async(win, js)

    def _stream_worker(self, messages, base, key, model, cfg):
        import urllib.request
        import urllib.error
        url = base.rstrip("/")
        if not url.endswith("/chat/completions"):
            url = url + "/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": float(cfg.get("temp") or 0.85),
            "max_tokens": int(cfg.get("max_tokens") or 400),
            "stream": True,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json",
                     "Accept": "text/event-stream",
                     "Authorization": "Bearer " + key},
        )
        full = []
        pending = []
        last_flush = time.time()

        def flush(force=False):
            nonlocal last_flush
            if not pending:
                return
            if not force and len("".join(pending)) < 8 and time.time() - last_flush < 0.12:
                return
            text = "".join(pending)
            pending.clear()
            last_flush = time.time()
            self._emit("window.__chatChunk && window.__chatChunk(%s)" % json.dumps(text))

        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                for raw in r:
                    if self._stream_stop:
                        break
                    line = raw.decode("utf-8", "replace").strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        obj = json.loads(data)
                        delta = obj["choices"][0].get("delta", {}).get("content") or ""
                    except Exception:
                        continue      # 心跳/非 JSON 行直接跳过
                    if delta:
                        full.append(delta)
                        pending.append(delta)
                        flush()
            flush(True)
            text = "".join(full).strip()
            self._stream_busy = False
            if not text:
                self._emit("window.__chatErr && window.__chatErr('接口没返回内容')")
                return
            _dbg("[chat] stream ok model=%s len=%d" % (model, len(text)))
            self._emit("window.__chatDone && window.__chatDone(%s)" % json.dumps(text))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:200]
            except Exception:
                pass
            hint = {401: "密钥不对", 403: "没有权限", 404: "地址或模型名不对",
                    429: "太频繁或额度用完了"}.get(e.code, "")
            msg = ("HTTP %s %s %s" % (e.code, hint, detail)).strip()[:240]
            self._stream_busy = False
            _dbg("[chat] stream http %s" % msg)
            self._emit("window.__chatErr && window.__chatErr(%s)" % json.dumps(msg))
        except Exception as e:
            self._stream_busy = False
            _dbg("[chat] stream fail %r" % (e,))
            self._emit("window.__chatErr && window.__chatErr(%s)" % json.dumps(str(e)[:200]))

    def quit(self):
        try:
            if self._tray:
                self._tray.stop()
        except Exception:
            pass
        try:
            self._window.destroy()
        except Exception:
            os._exit(0)

    # ---- 供托盘调用 ----
    def toggle_show(self):
        try:
            if self._window.hidden:
                self._window.show()
            else:
                self._window.hide()
        except Exception:
            pass

    def toggle_top(self):
        self.top = not getattr(self, "top", True)
        apply_topmost(self.top)
        # 同步到页面上的 ◎ 按钮，避免两边状态不一致
        try:
            st = load_state()
            st["pin"] = self.top
            save_state(st)
        except Exception:
            pass
        _eval_async(self._window,
                    "window.__setPinUI && window.__setPinUI(%s)" % ("true" if self.top else "false"))

    # ---------------- 应用内更新 ----------------
    def app_info(self):
        frozen = bool(getattr(sys, "frozen", False))
        return {"version": APP_VERSION, "dir": str(_install_dir()),
                "data": str(_app_dir()), "frozen": frozen,
                "exe": str(Path(sys.executable)) if frozen else ""}

    def update_pick(self):
        """弹系统选择框挑一个更新包，返回路径（取消返回空串）。"""
        w = self._window
        if not w:
            return ""
        try:
            r = w.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False,
                                     file_types=("更新包 (*.zip)", "所有文件 (*.*)"))
        except Exception as e:
            _dbg("[upd] dialog fail %r" % (e,))
            return ""
        if not r:
            return ""
        return r[0] if isinstance(r, (list, tuple)) else str(r)

    def update_stage(self, path):
        """校验 + 解压更新包，暂存到 %APPDATA%\\WhalePet\\update\\staging。"""
        d = _stage_pkg(Path(str(path or "")))
        _dbg("[upd] stage %r -> %r" % (path, {k: v for k, v in d.items() if k != "root"}))
        if d.get("ok"):
            self._upd_root = d["root"]
        return d

    def update_apply(self):
        """拉起独立更新脚本，然后自己退出；脚本等退出后覆盖文件并重启。"""
        root = Path(str(getattr(self, "_upd_root", "") or ""))
        if not root or not root.exists():
            return {"ok": False, "err": "还没有暂存好的更新包"}
        r = _apply_update(root)
        _dbg("[upd] apply root=%s -> %r" % (root, r))
        if r.get("ok"):
            threading.Timer(0.9, self.quit).start()
        return r

    def update_manifest(self, url=""):
        """按更新清单检查：{"version","url","sha256"(可选)}。支持 http(s) 与本地文件。"""
        url = (url or "").strip()
        if not url:
            return {"ok": False, "err": "还没填更新清单地址"}
        try:
            if url.startswith("file:"):
                p = Path(urllib.request.url2pathname(url[5:]))
                data = json.loads(p.read_text(encoding="utf-8"))
            elif re.match(r"^[a-zA-Z]:[\\/]", url):
                data = json.loads(Path(url).read_text(encoding="utf-8"))
            else:
                req = urllib.request.Request(url, headers={"User-Agent": "WhalePet/" + APP_VERSION})
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = json.loads(r.read().decode("utf-8", "ignore"))
        except Exception as e:
            return {"ok": False, "err": "清单没读到：%r" % (e,)}
        ver = str(data.get("version") or "")
        if not ver:
            return {"ok": False, "err": "清单里没有 version 字段"}
        if _ver_key(ver) <= _ver_key(APP_VERSION):
            return {"ok": True, "upToDate": True, "version": ver}
        pkg_url = str(data.get("url") or "")
        if not pkg_url:
            return {"ok": False, "err": "清单里没有 url 字段"}
        UPD_DIR.mkdir(parents=True, exist_ok=True)
        dst = UPD_DIR / "pkg.zip"
        try:
            req = urllib.request.Request(pkg_url, headers={"User-Agent": "WhalePet/" + APP_VERSION})
            with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as f:
                shutil.copyfileobj(r, f, 1024 * 256)
        except Exception as e:
            return {"ok": False, "err": "下载失败：%r" % (e,)}
        want = str(data.get("sha256") or "").lower()
        if want:
            got = hashlib.sha256(dst.read_bytes()).hexdigest()
            if got != want:
                try:
                    dst.unlink()
                except Exception:
                    pass
                return {"ok": False, "err": "包的 sha256 与清单不符，已删掉（可能没下全）"}
        d = _stage_pkg(dst)
        if d.get("ok"):
            self._upd_root = d["root"]
            d["manifestVersion"] = ver
        _dbg("[upd] manifest %s -> %r" % (url, {k: v for k, v in d.items() if k != "root"}))
        return d

    def update_last(self):
        """上次更新的结果（更新脚本写的），读到就清掉。"""
        log = UPD_DIR / "last_result.txt"
        try:
            if log.exists():
                s = log.read_text(encoding="utf-8-sig", errors="ignore").strip()
                log.unlink()
                return s
        except Exception:
            pass
        return ""


    # ---- 开机自启：托盘菜单与设置面板共用同一套读写 ----
    def get_autostart(self):
        """js_api：读当前用户真实的自启设置（HKCU Run），不写任何东西。"""
        try:
            return {"ok": True, "on": bool(autostart_enabled())}
        except Exception as e:
            _dbg("[autostart] get fail %r" % (e,))
            return {"ok": False, "on": False, "err": str(e)}

    def set_autostart_state(self, on):
        """js_api：写自启后立刻回读校验；不一致就回滚到原值并返回 ok=False，
        让前端把开关退回原状（避免界面显示「开」而注册表其实没写进去）。"""
        want = bool(on)
        before = autostart_enabled()
        try:
            set_autostart(want)
            now = autostart_enabled()
            if now == want:
                self._refresh_tray_menu()
                return {"ok": True, "on": now}
            if now != before:
                set_autostart(before)
            _dbg("[autostart] verify failed want=%s now=%s" % (want, now))
            self._refresh_tray_menu()
            return {"ok": False, "on": autostart_enabled(), "err": "verify_failed"}
        except Exception as e:
            _dbg("[autostart] set fail %r" % (e,))
            try:
                if autostart_enabled() != before:
                    set_autostart(before)
            except Exception:
                pass
            self._refresh_tray_menu()
            return {"ok": False, "on": autostart_enabled(), "err": str(e)}

    def _refresh_tray_menu(self):
        """面板改了自启之后让托盘的勾选状态立刻跟上（托盘不可用时静默）。"""
        try:
            t = getattr(self, "_tray", None)
            if t:
                t.update_menu()
        except Exception:
            pass


def glass_state():
    """读回当前系统背板类型。

    0/1 = 无背板（我们想要的，DWM 只按像素 alpha 合成）；
    2 = Mica、3 = Acrylic、4 = Tabbed —— 这三个都是「不透明/半透明材质」，
    铺上就把逐像素透明盖住，表现为整窗变灰。
    """
    try:
        hwnd = find_hwnd()
        if not hwnd:
            return None
        v = ctypes.c_int(-1)
        hr = _dwm.DwmGetWindowAttribute(ctypes.wintypes.HWND(hwnd),
                                        DWMWA_SYSTEMBACKDROP_TYPE,
                                        ctypes.byref(v), ctypes.sizeof(v))
        return v.value if hr == 0 else None
    except Exception:
        return None


def _reassert_glass_async(win=None):
    """尺寸/位置变化后异步补一次玻璃板（不能同步 Invoke：调用方可能就在 UI 线程）。

    节流 1 秒：拖动边缘时尺寸每秒变几十次，没必要每次都重设 DWM。
    """
    now = time.time()
    if now - _glass_ts[0] < 1.0:
        return
    _glass_ts[0] = now

    def _run():
        try:
            w = win or _WINDOW
            if w is not None:
                fix_form_transparency(w)
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


_glass_ts = [0.0]
_SINGLE_MUTEX = None


def single_instance_guard():
    """同名_mutex_ 已存在说明还有一只鱼在跑：唤起旧窗、本进程退出。

    没有这把锁时二次启动会出第二只鱼（端口回退让两份实例各自开服）。
    """
    global _SINGLE_MUTEX
    try:
        k = ctypes.windll.kernel32
        k.CreateMutexW.restype = ctypes.wintypes.HANDLE
        k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.wintypes.BOOL, ctypes.wintypes.LPCWSTR]
        _SINGLE_MUTEX = k.CreateMutexW(None, False, "Global\\WhalePet_Single")
        if k.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            h = find_hwnd()
            if h:
                _u32.SetForegroundWindow(h)
            _dbg("second instance -> focus existing, exit")
            return False
    except Exception as e:
        _dbg("mutex guard failed: %r" % (e,))
    return True


def watch_process_failed(win):
    """WebView2 渲染/GPU 进程崩溃后宿主必须自己恢复（官方要求）。

    不订阅的话崩溃后就是白屏错误页，只能重启。这里：
      BrowserProcessExited / RenderProcessExited → 立即 Reload；
      RenderProcessUnresponsive → 连续 3 次才 Reload（事件会每几秒重复发）；
      FrameRenderProcessExited → 忽略（本页没有子框架）。
    Reload 之后补一次玻璃板，避免恢复出来的窗口带灰底。
    """
    try:
        from System import Func, Type
        holder = {"ok": False}

        def _apply():
            try:
                core = win.native.browser.webview.CoreWebView2
                if core is None:
                    return
                state = {"unresponsive": 0}

                def _on_failed(sender, args):
                    try:
                        kind = int(args.ProcessFailedKind)
                        _dbg("webview process failed kind=%s" % kind)
                        if kind in (0, 1):
                            state["unresponsive"] = 0
                            core.Reload()
                            _reassert_glass_async(win)
                        elif kind == 2:
                            state["unresponsive"] += 1
                            if state["unresponsive"] >= 3:
                                state["unresponsive"] = 0
                                core.Reload()
                                _reassert_glass_async(win)
                        else:
                            state["unresponsive"] = 0
                    except Exception as e:
                        _dbg("processfailed handler: %r" % (e,))

                core.ProcessFailed += _on_failed
                holder["ok"] = True
                _dbg("processfailed watcher installed")
            except Exception as e:
                _dbg("processfailed watcher inner: %r" % (e,))

        # CoreWebView2 只允许 UI 线程访问，订阅必须投递过去
        if win.native.InvokeRequired:
            win.native.Invoke(Func[Type](_apply))
        else:
            _apply()
        return holder["ok"]
    except Exception as e:
        _dbg("processfailed watcher failed: %r" % (e,))
        return False


def set_mem_level_async(low):
    """空闲时把 WebView2 内存目标调 Low（丢缓存/换页），交互恢复 Normal。

    CoreWebView2 的成员必须在 UI 线程调，所以投递过去；只在档位切换时调一次。
    不用 TrySuspend：它要求 IsVisible=false，与常驻桌宠冲突（官方文档）。
    """
    def _run():
        try:
            from System import Action
            w = _WINDOW
            if w is None:
                return

            def _apply():
                try:
                    from Microsoft.Web.WebView2.Core import CoreWebView2MemoryUsageTargetLevel as L
                    core = w.native.browser.webview.CoreWebView2
                    core.MemoryUsageTargetLevel = L.Low if low else L.Normal
                    _dbg("mem level -> %s" % ("Low" if low else "Normal"))
                except Exception as e:
                    _dbg("mem level failed: %r" % (e,))

            if w.native.InvokeRequired:
                w.native.Invoke(Action(_apply))
            else:
                _apply()
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


def fix_form_transparency(win):
    """逐像素透明（黑底 + DWM 玻璃板）。

    参考 zeekk0/OpenAmika 的 pet.py（同为 pywebview + Live2D 桌宠）：
    pywebview 的 transparent=True 只把 WebView2 自己的底设成透明，
    宿主 WinForms 窗体仍然是不透明的一块；而且 6.2.1 在暗色主题下会
    主动给窗口加 Mica（DwmSetWindowAttribute 38=2），那就是我们看到的
    #202020 深色底。

    可行组合（缺一不可）：
      1) 窗体 BackColor 涂黑 —— 黑是「全透明」的 alpha；
      2) DwmSetWindowAttribute(38=DWMSBT_NONE) 关掉 Mica；
      3) DwmExtendFrameIntoClientArea(margin 全 -1) 把 DWM 边框扩满客户区，
         由 DWM 按像素 alpha 合成 —— 这才是真正的逐像素透明。
    不要用 TransparencyKey / WS_EX_LAYERED / --disable-gpu：三者都会让
    逐像素合成失效（颜色键在 WebView2 子窗口上根本不生效）。

    还要堵住 pywebview 自己的「主题回调」：6.2.1 winforms.py 在窗体构造时
    订阅了 SystemEvents.UserPreferenceChanged，每次系统偏好变化都调
    update_title_bar_theme() —— 暗色主题写 DwmSetWindowAttribute(38, 2)
    （Mica = 不透明材质），正好把我们设的 38=1(NONE) 覆盖掉，整窗变灰。
    on_system_theme_changed 里是 `self.update_title_bar_theme()` 动态查找，
    所以遮掉实例属性就能把这次「篡改」变成一次自愈。
    """
    try:
        from System import Func, Type
        from System.Drawing import Color

        def _apply():
            f = win.native
            f.BackColor = Color.Black
            try:
                hwnd = ctypes.wintypes.HWND(f.Handle.ToInt64())
            except Exception:
                hwnd = ctypes.wintypes.HWND(int(f.Handle))
            val = ctypes.c_int(DWMSBT_NONE)
            try:
                _dwm.DwmSetWindowAttribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE,
                                           ctypes.byref(val), ctypes.sizeof(val))
            except Exception as e:
                _dbg("  mica off failed: %r" % (e,))
            m = _MARGINS(-1, -1, -1, -1)
            hr = _dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(m))
            _dbg("see_through hwnd=%s hr=%s" % (hwnd.value, hr))
            # 劫持主题回调（幂等：重复赋值无害）
            try:
                if not getattr(f, "_whale_theme_shim", False):
                    f.update_title_bar_theme = lambda *a, **k: fix_form_transparency(win)
                    f._whale_theme_shim = True
                    _dbg("theme shim installed")
            except Exception as e:
                _dbg("  theme shim failed: %r" % (e,))
                # 退路：直接退订系统偏好事件（pythonnet 会缓存同一方法的委托）
                try:
                    from Microsoft.Win32 import SystemEvents
                    SystemEvents.UserPreferenceChanged -= f.on_system_theme_changed
                    _dbg("  theme event unsubscribed instead")
                except Exception as e2:
                    _dbg("  theme unsubscribe failed: %r" % (e2,))
            try:
                # WebView2 的背景会被 GPU 进程重建等事情刷回默认白，顺手重断言
                if getattr(f, "browser", None) is not None:
                    f.browser.webview.DefaultBackgroundColor = Color.Transparent
            except Exception:
                pass
            f.Invalidate(True)

        # 主题事件本身就在 UI 线程上触发，此时再 Invoke 自己会死锁
        if win.native.InvokeRequired:
            win.native.Invoke(Func[Type](_apply))
        else:
            _apply()
        _dbg("transparency: dwm glass applied")
    except Exception as e:
        _dbg("transparency failed: %r" % (e,))


def follow_loop(app_api):
    """视线跟随 + 置顶自愈。

    - 每 120ms 把「光标相对窗口中心的方向」推给页面（-1~1），角色视线跟着鼠标走；
    - 每 5s 重刷一次置顶：窗口最小化/恢复后 TopMost 会丢（实测）。
    """
    user32 = ctypes.windll.user32

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    last = (9.9, 9.9)
    last_top = 0.0
    last_clamp = 0.0
    last_mode = 0.0
    last_glass = 0.0
    last_wh = (0, 0)
    bad_size_since = 0.0
    poll = 0.12
    last_pt = None
    last_gaze_push = time.time()
    mem_low = False
    mem_idle_s = float(os.environ.get("WHALEPET_MEM_IDLE", "300"))
    while True:
        time.sleep(poll)
        try:
            hwnd = find_hwnd()
            if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                poll = 0.3
                continue
            r = ctypes.wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            # 光标没动、也没按键时降到 ~3Hz：视线不需要刷新，
            # 2 秒级的置顶/钳位/模式自愈任务对这点粒度完全不敏感。
            moved = (last_pt is None
                     or abs(pt.x - last_pt[0]) + abs(pt.y - last_pt[1]) > 1)
            last_pt = (pt.x, pt.y)
            dragging = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
            poll = 0.12 if (moved or dragging) else 0.3
            cx, cy = (r.left + r.right) / 2.0, (r.top + r.bottom) / 2.0
            gx = max(-1.0, min(1.0, (pt.x - cx) / max(1.0, (r.right - r.left) / 2.0)))
            gy = max(-1.0, min(1.0, (pt.y - cy) / max(1.0, (r.bottom - r.top) / 2.0)))
            now = time.time()
            # 拖拽期间光标相对窗口几乎不动，但前端要靠 __gaze 当「有人在动」
            # 的心跳来维持渲染帧率，所以按住左键时至少每 0.8s 推一次。
            if (abs(gx - last[0]) > 0.25 or abs(gy - last[1]) > 0.25
                    or (dragging and now - last_gaze_push > 0.8)):
                _eval_async(app_api._window,
                            "window.__gaze && window.__gaze(%.3f, %.3f)" % (gx, gy),
                            drop_if_busy=True)
                last = (gx, gy)
                last_gaze_push = now
            if now - last_mode > 2:
                last_mode = now
                try:
                    want_mini = bool(load_state().get("collapsed"))
                    actual_mini = (r.right - r.left) <= int(MINI_W * (app_api.ratio or 1)) + 12
                    if want_mini != actual_mini:
                        _dbg("mode mismatch: state=%s window=%s -> sync page" % (want_mini, actual_mini))
                        _eval_async(app_api._window,
                                    "window.__forceMode && window.__forceMode(%s)"
                                    % ("true" if want_mini else "false"))
                except Exception as e:
                    _dbg("mode sync failed: %r" % (e,))
            # 尺寸自愈：窗口曾被 WinForms 的 DPI 双重缩放坑成 680×430
            # （应当是 1360×860），页面只剩 340 CSS 宽 → 面板挤成竖条、
            # 上报的点击矩形全错位、看起来像「卡住拖不动」。
            # 连续 2 秒量到异常尺寸就恢复默认，别在用户拖边缘时抢。
            ratio = app_api.ratio or 1.0
            wpx, hpx = r.right - r.left, r.bottom - r.top
            want_mini_now = bool(load_state().get("collapsed"))
            floor_w = int((MINI_W if want_mini_now else MIN_FULL_W) * ratio)
            floor_h = int((MINI_H if want_mini_now else MIN_FULL_H) * ratio)
            if not dragging and (wpx < floor_w or hpx < floor_h):
                # 尺寸不对时命中矩形一定也是错的，先把穿透关掉，
                # 否则「点不到窗口 → 更拖不动 → 一直错」死锁。
                if is_topmost(hwnd) and (user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TRANSPARENT):
                    set_clickthrough(hwnd, False)
                if not bad_size_since:
                    bad_size_since = now
                elif now - bad_size_since > 2:
                    _dbg("bad size %sx%s (floor %sx%s) -> restore" % (wpx, hpx, floor_w, floor_h))
                    app_api.fit_window(MINI_W if want_mini_now else FULL_W,
                                       MINI_H if want_mini_now else FULL_H)
                    bad_size_since = 0.0
            else:
                bad_size_since = 0.0
            if now - last_clamp > 2 and not dragging:
                last_clamp = now
                clamp_to_screen()
            # 玻璃板看门狗：凡是把 38 号属性改回 2/3/4 的（pywebview 主题回调、
            # 系统设置广播、别的程序调 DWM…）当场复位。每 2 秒一次 Get，开销可忽略。
            if now - last_glass > 2 and not os.environ.get("WHALEPET_OPAQUE"):
                last_glass = now
                bs = glass_state()
                if bs is not None and bs != DWMSBT_NONE:
                    _dbg("backdrop drift %s -> %s, re-apply glass" % (bs, DWMSBT_NONE))
                    try:
                        fix_form_transparency(app_api._window)
                    except Exception as e:
                        _dbg("glass re-apply failed: %r" % (e,))
            # 窗口尺寸一变，DWM 的扩边区可能失效（38 仍读回 1，看门狗看不出来），
            # 所以尺寸变化本身也要触发一次重设。外部改尺寸（拖边缘）也能覆盖。
            wh = (r.right - r.left, r.bottom - r.top)
            size_changed = wh != last_wh
            if size_changed:
                if last_wh[0]:
                    _dbg("window size %sx%s -> %sx%s, re-apply glass" % (last_wh + wh))
                    _reassert_glass_async(app_api._window)
                last_wh = wh
            # 空闲内存档：长时间没人动鼠标（无 gaze 推送）就把 WebView2 内存目标
            # 调 Low，让引擎丢缓存/换页；一旦恢复交互立刻回 Normal。
            active = dragging or (now - last_gaze_push < 3) or size_changed
            if mem_low and active:
                mem_low = False
                set_mem_level_async(False)
            elif not mem_low and not active and (now - last_gaze_push) > mem_idle_s:
                mem_low = True
                set_mem_level_async(True)
            if now - last_top > 2:
                last_top = now
                # 每 2 秒对齐一次真实状态：窗口恢复/改样式后置顶会掉
                want = bool(getattr(app_api, "top", True))
                if bool(is_topmost(hwnd)) != want:
                    apply_topmost(want, hwnd)
        except Exception:
            pass

AUTOSTART_RUN_KEY = "WhalePet"   # HKCU\...\Run 下的值名（测试可替换成隔离键名）


def _run_cmd():
    """开机自启要执行的命令：打包后是 exe 本身，源码态是 python + main.py。"""
    if getattr(sys, "frozen", False):
        return '"%s"' % sys.executable
    return '"%s" "%s"' % (sys.executable, os.path.abspath(__file__))


def autostart_enabled():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0, winreg.KEY_READ) as k:
            winreg.QueryValueEx(k, AUTOSTART_RUN_KEY)
        return True
    except Exception:
        return False


def set_autostart(on):
    """只写 HKCU Run，不需要管理员；默认关闭，由托盘菜单 / 面板开关显式开启。"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run",
                            0, winreg.KEY_WRITE) as k:
            if on:
                winreg.SetValueEx(k, AUTOSTART_RUN_KEY, 0, winreg.REG_SZ, _run_cmd())
            else:
                try:
                    winreg.DeleteValue(k, AUTOSTART_RUN_KEY)
                except FileNotFoundError:
                    pass
        _dbg("[autostart] %s" % ("on" if on else "off"))
        return True
    except Exception as e:
        _dbg("[autostart] fail %s" % (e,))
        return False


def run_tray(app_api, win):
    try:
        import pystray
        from PIL import Image
    except Exception:
        return

    def show(icon, item):
        try:
            win.show()
            win.restore()
        except Exception:
            pass

    def toggle(icon, item):
        app_api.toggle_top()

    def quick_note(icon, item):
        """托盘进随手记：先把窗口叫出来（收起状态要先展开，不然面板是 display:none，
        跳了页也看不见），再让前端跳页聚焦输入框。"""
        try:
            if bool(load_state().get("collapsed")):
                app_api.set_mode("full")
            win.show()
            win.restore()
            win.evaluate_js("window.__quickNote && window.__quickNote()")
        except Exception as e:
            _dbg("[tray] quick_note fail %s" % (e,))

    def quit_(icon, item):
        icon.stop()
        app_api.quit()

    def toggle_autostart(icon, item):
        set_autostart(not autostart_enabled())

    image = None
    try:
        image = Image.open(ICON)
    except Exception:
        image = Image.new("RGBA", (64, 64), (92, 159, 191, 255))

    menu = pystray.Menu(
        pystray.MenuItem("显示", show, default=True),
        pystray.MenuItem("随手记", quick_note),
        pystray.MenuItem("切换置顶", toggle),
        pystray.MenuItem("开机自启", toggle_autostart,
                         checked=lambda item: autostart_enabled()),
        pystray.MenuItem("退出", quit_),
    )
    app_api._tray = pystray.Icon("whalepet", image, "鲸鱼娘", menu)
    app_api._tray.run()


def main():
    _dbg("=== main start ===")
    if not single_instance_guard():
        return
    _dbg("schedule importer available=%s" % bool(schedule_import))
    if not os.environ.get("WHALEPET_NO_DPI"):
        init_dpi()
    else:
        global SCALE
        SCALE = get_dpi_scale()
    _dbg("init_dpi SCALE=%s" % SCALE)
    # 透明背景的关键前提：WebView2 必须走软件绘制（GDI）。
    # 用 GPU/DComp 合成时，窗体用 TransparencyKey 抠色会把 WebView2 的内容
    # 一起抠掉（窗口全透明、什么都看不见）；关掉 GPU 后抠色只作用于窗体底色，
    # 角色就能干净地浮在桌面上。实测代价可接受（小窗口 Live2D 仍流畅）。
    # 注意：绝不能加 --disable-gpu。逐像素透明依赖 DWM/WebView2 的合成，
    # 关掉 GPU 后画面走 GDI，透明会失效（踩过）。
    # 不设 WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS：早期为了 file:// 加的
    # --disable-web-security 会被 WebView2 追加进浏览器参数，实测会让网络栈
    # 在几个请求之后整体挂起（模型纹理永远加载不出来）。现在走 http，不需要它。
    st = load_state()
    _dbg("state=%r" % (st,))
    app_api = Api()
    port = start_local_server()
    _dbg("http server on 127.0.0.1:%d  BASE=%s" % (port, BASE))
    # 上次是收起的，就直接以收起尺寸启动，避免先闪一下大面板
    mini0 = bool(st.get("collapsed"))
    if mini0:
        w0, h0 = MINI_W, MINI_H
    else:
        w0 = st.get("wcss") or FULL_W
        h0 = st.get("hcss") or FULL_H
    app_api.cw, app_api.ch = px(w0), px(h0)
    # create_window 的 x/y/width/height 是逻辑像素（winforms 内部会 ×DPI），
    # state.json 里存的是物理像素，这里除回逻辑值。
    x0 = int(int(st.get("x", px(1180))) / SCALE)
    y0 = int(int(st.get("y", px(220))) / SCALE)
    _dbg("create_window: logical %sx%s @ %s,%s" % (w0, h0, x0, y0))
    win = webview.create_window(
        "鲸鱼娘",
        url="http://127.0.0.1:%d/index.html?v=%d" % (port, int(time.time())),
        js_api=app_api,
        width=w0,
        height=h0,
        x=x0,
        y=y0,
        frameless=True,
        easy_drag=False,
        transparent=True,
        shadow=False,
        background_color="#000000",
        on_top=True,
        resizable=True,
        min_size=(MINI_W, MINI_H),
    )
    app_api._window = win
    global _WINDOW
    _WINDOW = win
    app_api._state = st
    try:
        app_api._bridge_port = start_whu_bridge(app_api)
    except Exception as e:
        _dbg('[whu] bridge start fail %r' % (e,))
        app_api._bridge_port = 0

    def on_closed():
        st2 = load_state()
        st2.update({"x": app_api.px, "y": app_api.py})
        save_state(st2)
        app_api.quit()

    win.events.closed += on_closed

    if not os.environ.get("WHALEPET_NO_TRAY"):
        threading.Thread(target=run_tray, args=(app_api, win), daemon=True).start()
    else:
        _dbg("tray disabled by env")

    def on_start():
        """窗口建好后：把位置钳进屏幕内 + 置顶。

        实测（pywebview 6.2.1 winforms.py L209/L217）：create_window 的
        x/y/width/height 是逻辑像素，内部会 ×GetDpiForWindow()/96，
        所以创建时必须传逻辑值（上面 main() 已处理）。
        这里只兜底：GetWindowRect 拿到的是物理像素，若上次存的位置
        加宽度超出屏幕右边界（多屏/改缩放后很常见），就拉回屏幕内。
        """
        _dbg("on_start: enter")
        for _ in range(40):
            time.sleep(0.25)
            hwnd = find_hwnd()
            if hwnd:
                break
        else:
            _dbg("on_start: window never appeared")
            return

        r = ctypes.wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
        w, h = r.right - r.left, r.bottom - r.top
        _dbg("on_start: hwnd=%s size=%sx%s pos=%s,%s" % (hwnd, w, h, r.left, r.top))

        # 屏幕可用区（不含任务栏）
        scr_w = ctypes.windll.user32.GetSystemMetrics(0)
        scr_h = ctypes.windll.user32.GetSystemMetrics(1)
        _dbg("on_start: screen=%sx%s" % (scr_w, scr_h))

        # 钳位必须按【目标尺寸】算：刚建窗时量到的还是 pywebview 的默认小尺寸，
        # 拿它算就会得出「位置合法」，随后再放大就右半截出屏（exe 里踩过）
        tw = app_api.cw or w
        th = app_api.ch or h
        x, y = app_api.px, app_api.py
        x = max(0, min(x, scr_w - tw))
        y = max(0, min(y, scr_h - th))
        app_api.px, app_api.py = x, y
        _dbg("on_start: clamped to %s,%s target=%sx%s" % (x, y, tw, th))

        # pywebview 6.2.1 用 Size 而非 ClientSize（#1657），
        # 680×430 只能拿到 667×394，这里按目标物理尺寸强制纠正
        if not os.environ.get("WHALEPET_NO_FIT"):
            set_rect(w=tw, h=th, x=x, y=y)
            # 再复查一次：窗口管理器可能把尺寸/位置又修正过
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
            w2, h2 = r.right - r.left, r.bottom - r.top
            x2 = max(0, min(app_api.px, scr_w - w2))
            y2 = max(0, min(app_api.py, scr_h - h2))
            if (w2, h2, x2, y2) != (tw, th, x, y):
                _dbg("on_start: recheck %sx%s @ %s,%s" % (w2, h2, x2, y2))
                app_api.px, app_api.py = x2, y2
                set_rect(w=tw, h=th, x=x2, y=y2)
        # 透明设置会动窗体样式（TransparencyKey / BackColor），会重排 z 序，
        # 所以置顶必须放在透明之后设，否则刚设好就被冲掉。
        if not os.environ.get("WHALEPET_OPAQUE") and not os.environ.get("WHALEPET_NO_FORMTRANS"):
            # pythonnet 的 System 模块要等 WinForms 平台在 UI 线程里 bootstrap 完；
            # 收起态启动时窗口尺寸已对，不会走 apply_size，这里就可能抢在它前面，
            # 报 ModuleNotFoundError('System') → 透明失效（黑底）。重试到它就绪。
            for attempt in range(30):
                try:
                    import System  # noqa: F401
                    if getattr(win, "native", None) is not None:
                        break
                except Exception:
                    pass
                time.sleep(0.15)
            else:
                _dbg("WinForms native/System not ready after 4.5s")
            fix_form_transparency(win)
        else:
            _dbg("opaque mode: skin 用页面自己的背景")
        time.sleep(0.3)
        if not os.environ.get("WHALEPET_NO_TOP"):
            apply_topmost(bool(getattr(app_api, "top", True)))
        # 页面启动后可能自己切到收起态（尺寸又变一次），
        # 等它稳定再按真实尺寸做最后一次屏幕内钳制
        time.sleep(1.2)
        clamp_to_screen()
        # 尺寸/位置变过之后 DWM 的扩边区偶尔会失效（表现为整窗变白或黑底），
        # 这里幂等地再补一次；BackColor/关Mica/扩边都是重复执行无害的。
        if os.environ.get("WHALEPET_TRANSPARENT", "1") != "0":
            try:
                fix_form_transparency(win)
            except Exception as e:
                _dbg("transparency retry failed: %r" % (e,))
        time.sleep(1.0)
        # 崩溃自愈 watcher：CoreWebView2 初始化比窗体晚，重试到挂上为止
        for _ in range(20):
            if watch_process_failed(win):
                break
            time.sleep(0.3)
        _eval_async(win, "window.__calState && window.__calState()")
        _dbg("on_start: done")

    threading.Thread(target=on_start, daemon=True).start()
    if not os.environ.get("WHALEPET_NO_CT"):
        threading.Thread(target=clickthrough_loop, args=(app_api,), daemon=True).start()
    else:
        _dbg("clickthrough disabled by env")
    threading.Thread(target=follow_loop, args=(app_api,), daemon=True).start()

    # private_mode=False 才会把 localStorage 落盘（待办、缩放比例、置顶偏好都存在那），
    # 默认的隐私模式下每次启动都是全新档案，数据会全部丢掉。
    # storage_path 指到鲸鱼娘自己的目录（见 _wv2_profile），不再和别人共用
    # %APPDATA%\pywebview\EBWebView：登录态、cookie 只属于这只桌宠。
    # 不要设 user_agent：桌宠登录走的是 PC 版页面（/pc/index），改手机 UA 反而换了她熟悉的流程。
    webview.start(debug=False, gui="edgechromium", private_mode=False,
                  storage_path=str(WV2_PROFILE))


if __name__ == "__main__":
    main()




