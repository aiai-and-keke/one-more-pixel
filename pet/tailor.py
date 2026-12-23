"""裁缝铺的后门：只在这台电脑上开一个小口（127.0.0.1），把 tailor.html 端给浏览器，网页画的每一笔从这儿递给桌面上那只。

data/handmade.json        缝好的衣服：{"items": [{"id", "name", "say", "act", "pal", "back", "front"}]}
data/handmade_draft.json  没缝完的那一件，网页关了再开还在

一件衣服两层：back 身后（尾巴、翅膀、披风，会被身体挡住）、front 身前（盖在身体、眼睛上面）。
每层 GH 行 × GW 列，一小格是它身上四分之一格；格子里 0 是空，n 是 pal 里第 n 个颜色。
act 是小动作："flap" 扇翅膀、"wag" 摇尾巴（都是身后那层伸到身体两边外面的部分）、"bob" 头顶的一颠一颠（身前那层画在头顶上面的部分）。

桌面那边：Shop(...).start() 起小口；网页有动静就往 q 里放一条，那边每帧自己来取，这边的线程不碰它的窗口。"""
import json, os, queue, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import look

GW, GH, U, X0, Y0 = 88, 64, 0.25, -4.0, -4.0
PORT, PORTS = 47610, 10          # 从这个口开始，被占了就往后试几个
MAX_ITEMS = 80
ACTS = ("", "flap", "bob", "wag")
MADE, DRAFT = "made:", "made:draft"
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
BX, BY, BW, BH = look.BODY


def col(x):          # 身上第 x 格是第几小格
    return int(round((x - X0) / U))


def row(y):
    return int(round((y - Y0) / U))


def rubbed(pal, i, j, v):
    """身前那层里，拿身体的颜色涂在身体上的格子：是把画错的涂掉了，当作没画（不然会挡住它的嘴和腮红）。涂在眼睛上的算数，那是要盖住眼睛。"""
    if not v or pal[v - 1] != look.C["O"]:
        return False
    x, y = X0 + i * U, Y0 + j * U
    return BX <= x < BX + BW and BY <= y < BY + BH and not any(ex <= x < ex + w and ey <= y < ey + h for ex, ey, w, h in look.EYES)


def clean(d):          # 网页递来的一件衣服：只留认得的；尺寸不对就不要
    if not isinstance(d, dict):
        return None
    pal = [c.lower() if isinstance(c, str) and HEX.match(c) else "#020202" for c in (d.get("pal") if isinstance(d.get("pal"), list) else [])][:200]
    pal = ["#020202" if c == "#010101" else c for c in pal]          # #010101 是窗口的透明色，画上去会变成一个洞
    says = d.get("say") if isinstance(d.get("say"), list) else []
    it = {"id": str(d.get("id") or ""), "name": str(d.get("name") or "").strip()[:12] or "我缝的",
          "say": [str(s).strip()[:36] for s in says if str(s).strip()][:12], "act": d.get("act") if d.get("act") in ACTS else "", "pal": pal}
    for layer in ("back", "front"):
        rows = d.get(layer)
        if not isinstance(rows, list) or len(rows) != GH or any(not isinstance(r, list) or len(r) != GW for r in rows):
            return None
        it[layer] = [[v if type(v) is int and 0 < v <= len(pal) else 0 for v in r] for r in rows]
    return prepare(it)


def prepare(it):          # 算好画的时候要用的（名字带 _ 的，不存盘）：一行里连着的同色并成一条，再按「哪一块会动」拆开
    lines = {}
    for layer in ("back", "front"):
        out = []
        for j, r in enumerate(it[layer]):
            if layer == "front":
                r = [0 if rubbed(it["pal"], i, j, v) else v for i, v in enumerate(r)]
            i = 0
            while i < GW:
                k = i + 1
                while k < GW and r[k] == r[i]:
                    k += 1
                if r[i]:
                    out.append((i, j, k, it["pal"][r[i] - 1]))
                i = k
        lines[layer] = out
    left, right, top, foot = col(BX), col(BX + BW), row(BY), row(BY + BH)

    # 身后那层：身体左边外面、正后面、右边外面三块
    it["_bL"], it["_bM"], it["_bR"] = [], [], []
    for i, j, k, c in lines["back"]:
        if i < left:
            it["_bL"].append((i, j, min(k, left), c))
        if k > right:
            it["_bR"].append((max(i, right), j, k, c))
        if k > left and i < right:
            it["_bM"].append((max(i, left), j, min(k, right), c))

    def cover(x, y, w, h):          # 身前那层把身上这一块盖住了几成
        js, xs = range(row(y), row(y + h)), range(col(x), col(x + w))
        return sum(1 for j in js for i in xs if it["front"][j][i]) / max(1, len(js) * len(xs))

    # 套头的衣服：两只手平时待的地方都被盖住了，它自己的手就不画，衣服上画的手跟着手走；四条腿都盖住了，衣服上画的脚跟着腿抬
    it["_arms"] = all(cover(x, y, look.HAND, look.HAND) >= 0.6 for x, y in look.HANDS)
    it["_legs"] = all(cover(*leg) >= 0.6 for leg in look.LEGS)

    def arm_cols(cols):          # 身体外面的列里，画得很高的那几列是衣服的边、不是手：不超过三格半高的才算
        return {i for i in cols if 0 < sum(1 for j in range(top, foot) if it["front"][j][i]) * U <= 3.5}

    colsL, colsR = arm_cols(range(0, left)), arm_cols(range(right, GW))
    mids = [x + w / 2 for x, y, w, h in look.LEGS]
    cuts = [-10 ** 6] + [col((a + b) / 2) for a, b in zip(mids, mids[1:])] + [10 ** 6]
    it["_head"], it["_mid"], it["_armL"], it["_armR"], it["_foot"] = [], [], [], [], [[] for _ in look.LEGS]
    for i, j, k, c in lines["front"]:
        if j < top:
            it["_head"].append((i, j, k, c))
        elif j >= foot and it["_legs"]:
            for n in range(len(cuts) - 1):
                a, b = max(i, cuts[n]), min(k, cuts[n + 1])
                if a < b:
                    it["_foot"][n].append((a, j, b, c))
        elif j < foot and it["_arms"]:
            side = lambda q: "_armL" if q in colsL else "_armR" if q in colsR else "_mid"
            a = i
            while a < k:
                b = a + 1
                while b < k and side(b) == side(a):
                    b += 1
                it[side(a)].append((a, j, b, c))
                a = b
        else:
            it["_mid"].append((i, j, k, c))
    it["_hat"] = any(it[layer][j][i] for layer in ("back", "front") for j in range(row(-1.5), row(2)) for i in range(col(BX + 0.5), col(BX + BW - 1.5)))
    it["_n"] = len(lines["back"]) + len(lines["front"])
    return it


def bare(it):          # 存盘、递给网页的样子
    return {k: v for k, v in it.items() if not k.startswith("_")}


class Shop:
    def __init__(self, path, html, sample=None):
        self.path, self.html, self.port = path, html, PORT
        self.keep_path = os.path.splitext(path)[0] + "_draft.json"
        self.draft, self.draft_at, self.wearing, self.srv = None, 0.0, "", None
        self.q, self.lock = queue.Queue(), threading.Lock()
        src = path if os.path.exists(path) else sample          # 头一回开门，衣柜里放一件示范的
        raw = self.read(src) if src else {}
        items = raw.get("items", []) if isinstance(raw, dict) else []
        self.items = [it for it in map(clean, items if isinstance(items, list) else []) if it and it["id"].startswith(MADE)]
        k = clean(self.read(self.keep_path))
        self.keep = bare(k) if k and k["_n"] else None

    @staticmethod
    def read(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    @staticmethod
    def write(path, v):
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)

    def save(self):
        self.write(self.path, {"items": [bare(it) for it in self.items]})

    def set_keep(self, k):          # 记下 / 清掉没缝完的那一件
        self.keep = k
        if k is not None:
            self.write(self.keep_path, k)
        elif os.path.exists(self.keep_path):
            os.remove(self.keep_path)

    def handle(self, what, d):          # 网页递来的一件事；返回给网页的话
        with self.lock:
            key = str(d.get("id") or "") if isinstance(d, dict) else ""
            if what == "ping":
                if self.draft:
                    self.draft_at = time.time()
                return {"ok": True}
            if what == "stop":
                self.draft = None
                self.q.put(("stop",))
                return {"ok": True}
            if what == "drop":          # 重新画一件，或者画布擦空了
                self.set_keep(None)
                return {"ok": True}
            if what in ("try", "keep", "save"):
                it = clean(d)
                if not it:
                    return {"ok": False, "why": "这件衣服的尺寸不对"}
                if what == "save":
                    return self.sew(it)
                if it["_n"]:
                    self.set_keep(bare(it))
                if what == "try":
                    self.draft, self.draft_at = dict(it, id=DRAFT), time.time()
                    self.q.put(("try",))
                return {"ok": True}
            if what == "wear" and key == "":
                self.draft = None
                self.q.put(("wear", ""))
                return {"ok": True}
            if what in ("wear", "del"):
                if not any(o["id"] == key for o in self.items):
                    return {"ok": False, "why": "衣柜里没有这一件"}
                if what == "del":
                    self.items = [o for o in self.items if o["id"] != key]
                    self.save()
                else:
                    self.draft = None
                self.q.put((what, key))
                return {"ok": True}
        return {"ok": False, "why": "不认识这件事"}

    def sew(self, it):
        if not it["_n"]:
            return {"ok": False, "why": "还一格都没画呢"}
        old = next((i for i, o in enumerate(self.items) if o["id"] == it["id"]), -1)
        if old >= 0:
            self.items[old] = it
        elif len(self.items) >= MAX_ITEMS:
            return {"ok": False, "why": "衣柜放满啦（%d 件），先拆掉一件旧的" % MAX_ITEMS}
        else:
            it["id"] = MADE + str(int(time.time() * 1000))
            self.items.insert(0, it)
        self.save()
        self.draft = None
        self.set_keep(None)
        self.q.put(("saved", it["id"]))
        return {"ok": True, "id": it["id"]}

    def start(self):          # 起小口；几个口都被占了返回 False
        shop = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):          # pythonw 没有地方打字，打了会出错
                pass

            def reply(self, code, body, ctype="application/json; charset=utf-8"):
                if not isinstance(body, bytes):
                    body = json.dumps(body, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def ours(self):          # 只认这间铺子自己的网页，别的网站偷偷往这儿递东西不收
                hosts = ("127.0.0.1:%d" % shop.port, "localhost:%d" % shop.port)
                o = self.headers.get("Origin")
                return self.headers.get("Host") in hosts and (o is None or o in tuple("http://" + h for h in hosts))

            def do_GET(self):
                p = self.path.split("?")[0]
                if not self.ours():
                    return self.reply(403, {})
                if p == "/":
                    with open(shop.html, "rb") as f:
                        return self.reply(200, f.read(), "text/html; charset=utf-8")
                if p == "/api/all":
                    with shop.lock:
                        body = {"items": [bare(it) for it in shop.items], "wearing": shop.wearing}
                    return self.reply(200, body)
                if p == "/api/draft":
                    return self.reply(200, {"draft": shop.keep})
                if p == "/api/look":
                    return self.reply(200, {"name": look.NAME, "body": look.BODY, "legs": look.LEGS, "eyes": look.EYES,
                                            "hands": [[x, y, look.HAND, look.HAND] for x, y in look.HANDS], "color": look.C["O"], "eye": look.C["K"]})
                self.reply(404, {})

            def do_POST(self):
                if not self.ours() or not self.path.startswith("/api/"):
                    return self.reply(403, {})
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    if n > 1500000:
                        return self.reply(413, {})
                    out = shop.handle(self.path[5:], json.loads(self.rfile.read(n).decode("utf-8") or "{}"))
                except Exception:
                    out = {"ok": False, "why": "没存上，再试一次"}
                self.reply(200, out)

        class Server(ThreadingHTTPServer):
            daemon_threads = True
            allow_reuse_address = False          # Windows 上开着它，两个程序会抢到同一个口

        for port in range(PORT, PORT + PORTS):
            try:
                self.srv, self.port = Server(("127.0.0.1", port), Handler), port
                break
            except OSError:
                continue
        else:
            return False
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return True
