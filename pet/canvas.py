# 透明的小窗口，和在上面画格子的几样笔。
import ctypes, os
from ctypes import wintypes
import tkinter as tk

from . import look
from .state import TEST, data, read_json, st, write_json

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

KEY = "#010101"          # 窗口里这个颜色是透明的，点得穿
BACK = os.environ.get("PET_BG", "#eef1f6") if TEST else KEY
C = look.C
HEART = ["H.H", "HHH", ".H."]
BIG_HEART = [".HH..HH.", "HHHHHHHH", ".HHHHHH.", "..HHHH..", "...HH..."]
MIN_G, MAX_G = 6, 26

u32 = ctypes.windll.user32
u32.GetAncestor.restype = wintypes.HWND
u32.GetAncestor.argtypes = [wintypes.HWND, ctypes.c_uint]
u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [ctypes.c_uint]
u32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
u32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
u32.IsIconic.argtypes = [wintypes.HWND]
u32.GetForegroundWindow.restype = wintypes.HWND
u32.SetForegroundWindow.argtypes = [wintypes.HWND]
u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]

root = tk.Tk()
root.withdraw()
root.overrideredirect(True)
if TEST:
    root.geometry("+-8000+100")
    root.attributes("-alpha", 0.99)          # 屏幕外面的窗口系统会偷懒不刷新，带一点透明度的才一直是新的
else:
    root.attributes("-topmost", True)
    root.attributes("-transparentcolor", KEY)


class View:          # 一格几个像素、窗口多大、第 0 列第 0 行在窗口里的位置
    SW, SH = root.winfo_screenwidth(), root.winfo_screenheight()
    S = SH / 1250
    G = WW = WH = OX = OY = 0


V = View
_rc = wintypes.RECT()
u32.SystemParametersInfoW(0x30, 0, ctypes.byref(_rc), 0)          # 工作区：不算任务栏
FLOOR = _rc.bottom if _rc.bottom > 0 else V.SH


class SaveDraw:
    """省着画。Tk 的画布每「建一个东西再删掉」都会漏一点内存，每帧删光重画几百个方块，挂一天能漏掉好几个 G。
    所以不删：这一帧的第 n 笔接着用上一帧第 n 笔那个东西，只改位置和变了的选项（没变的连 Tk 都不叫）；
    这一帧没用到的藏起来；笔的种类或选项名变了才真的删了重建。"""

    def __init__(self, c):
        self.c, self.s, self.n, self.at = c, [], 0, {}          # s 里一笔一格：[种类, 编号, 位置, 选项, 选项名, 藏着吗]

    def begin(self):
        self.n = 0

    def move(self, it, dx, dy):
        self.c.move(it, dx, dy)
        if it in self.at:
            self.at[it][2] = None          # 挪过了，记的位置不作数

    def put(self, kind, a, kw):
        i = self.n
        self.n += 1
        ks = tuple(kw)
        if i < len(self.s):
            sl = self.s[i]
            if sl[0] == kind and sl[4] == ks and (sl[2] is None or len(sl[2]) == len(a)):
                it, old = sl[1], sl[3]
                if sl[2] != a:
                    self.c.coords(it, *a)
                    sl[2] = a
                ch = {k: v for k, v in kw.items() if old[k] != v}
                if ch:
                    self.c.itemconfigure(it, **ch)
                    old.update(ch)
                if sl[5]:
                    self.c.itemconfigure(it, state="normal")
                    sl[5] = False
                return it
            self.c.delete(sl[1])
            self.at.pop(sl[1], None)
        it = getattr(self.c, "create_" + kind)(*a, **kw)
        sl = [kind, it, a, dict(kw), ks, False]
        self.at[it] = sl
        if i < len(self.s):          # 插在中间重建的：摆回上一笔的上面，叠的先后才对
            if i:
                self.c.tag_raise(it, self.s[i - 1][1])
            else:
                self.c.tag_lower(it)
            self.s[i] = sl
        else:
            self.s.append(sl)
        return it

    def box(self, x0, y0, x1, y1, color):
        return self.put("rectangle", (x0, y0, x1, y1), {"fill": color, "outline": ""})

    def ring(self, x, y, r, color, width):
        return self.put("oval", (x - r, y - r, x + r, y + r), {"outline": color, "width": width})

    def text(self, x, y, s, font, color, anchor="center", justify="center"):
        return self.put("text", (x, y), {"text": s, "font": font, "fill": color, "anchor": anchor, "justify": justify})

    def end(self):
        for sl in self.s[self.n:]:
            if not sl[5]:
                self.c.itemconfigure(sl[1], state="hidden")
                sl[5] = True


canvas = tk.Canvas(root, bg=BACK, highlightthickness=0)
canvas.pack()
cv = SaveDraw(canvas)


def set_g(g):
    V.G = g
    V.WW, V.WH = 46 * g, 27 * g          # 上面留着放说话的泡泡，两边留着站小帮手
    V.OX, V.OY = V.WW // 2 - 7 * g, V.WH - 13 * g
    canvas.config(width=V.WW, height=V.WH)


# ---- 画格子的笔。坐标都按格算，dx、dy 是再挪几个像素
def rect(x, y, w, h, color, dx=0, dy=0):
    X, Y = V.OX + round(x * V.G) + dx, V.OY + round(y * V.G) + dy
    cv.box(X, Y, X + round(w * V.G), Y + round(h * V.G), color)


def cells(rows, x0, y0, dx=0, dy=0, g=None):          # 一个字母一格；g 是一格几个像素
    g = g or V.G
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in C:
                X, Y = V.OX + round(x0 * V.G) + x * g + dx, V.OY + round(y0 * V.G) + y * g + dy
                cv.box(X, Y, X + g, Y + g, C[ch])


def hc(rows, x0, y0, dx=0, dy=0, u=0.5):          # 小格子拼的图，u 是一小格有多大；一行里连着的同色并成一条，不留缝
    for j, r in enumerate(rows):
        Y0, Y1 = V.OY + round((y0 + j * u) * V.G) + dy, V.OY + round((y0 + (j + 1) * u) * V.G) + dy
        i = 0
        while i < len(r):
            ch, k = r[i], i + 1
            while k < len(r) and r[k] == ch:
                k += 1
            if ch in C:
                cv.box(V.OX + round((x0 + i * u) * V.G) + dx, Y0, V.OX + round((x0 + k * u) * V.G) + dx, Y1, C[ch])
            i = k


def runs(rs, x0, y0, u, dx=0, dy=0, sx=1.0, pivot=0.0):          # 裁缝铺画的一层：一条是 (起, 行, 止, 颜色)；sx、pivot 横着绕第 pivot 列收拢张开（扇翅膀）
    for i, j, k, col in rs:
        a, b = pivot + (x0 + i * u - pivot) * sx, pivot + (x0 + k * u - pivot) * sx
        cv.box(V.OX + dx + round(min(a, b) * V.G), V.OY + round((y0 + j * u) * V.G) + dy,
               V.OX + dx + round(max(a, b) * V.G), V.OY + round((y0 + (j + 1) * u) * V.G) + dy, col)


def small(k):          # k 格是几个像素，至少两个
    return max(2, round(V.G * k))


def spark(x, y, q, color=None, dy=0):          # 十字形的小闪光，q 是臂的粗细（像素）
    X, Y, col = V.OX + round(x * V.G), V.OY + round(y * V.G) + dy, color or C["Y"]
    cv.box(X + q, Y, X + 2 * q, Y + 3 * q, col)
    cv.box(X, Y + q, X + 3 * q, Y + 2 * q, col)


# ---- 窗口
def handle():
    return u32.GetAncestor(root.winfo_id(), 2)


def no_focus():          # 点它、它冒出来的时候都不抢你正在打字的那个窗口
    before = u32.GetForegroundWindow()
    root.update_idletasks()
    u32.SetWindowLongW(handle(), -20, u32.GetWindowLongW(handle(), -20) | 0x08000000)
    if before and u32.GetForegroundWindow() == handle():          # Tk 会把程序的第一个窗口顶到前台，当场还回去
        u32.SetForegroundWindow(before)


def place():
    if TEST:
        root.geometry("%dx%d+-8000+100" % (V.WW, V.WH))
    else:
        root.geometry("%dx%d+%d+%d" % (V.WW, V.WH, int(st["px"] - V.WW / 2), int(st["py"] - (V.OY + 11 * V.G))))


def save_pos():
    write_json(data("position.json"), {"x": st["px"], "y": st["py"], "g": V.G})


def stay_top():          # 站回最前面：任务栏、别的置顶窗口被点一下就会盖住它。不抢键盘
    if not TEST:
        u32.SetWindowPos(handle(), wintypes.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)


def fullscreen():          # 前台是不是铺满整个屏幕的东西（游戏、视频）
    h = u32.GetForegroundWindow()
    if TEST or not h:
        return False
    r = wintypes.RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    if r.left > 0 or r.top > 0 or r.right < V.SW or r.bottom < V.SH:
        return False
    buf = ctypes.create_unicode_buffer(64)
    u32.GetClassNameW(h, buf, 64)
    return buf.value not in ("Progman", "WorkerW", "Shell_TrayWnd", "TkTopLevel", "")


class _LastInput(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def idle_sec():          # 键盘鼠标多久没动了
    li = _LastInput()
    li.cbSize = ctypes.sizeof(li)
    if not u32.GetLastInputInfo(ctypes.byref(li)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000


_pos = read_json(data("position.json"), {})
try:
    set_g(min(MAX_G, max(MIN_G, int(_pos["g"]))))
except Exception:
    set_g(max(MIN_G, round(9 * V.S)))
try:
    st["px"], st["py"] = float(_pos["x"]), float(_pos["y"])
    if not (0 < st["px"] < V.SW and 0 < st["py"] <= V.SH):
        raise ValueError
except Exception:
    st["px"], st["py"] = float(V.SW - 24 * V.G), float(FLOOR)          # 头一回：站在右下角的任务栏上面
st["home"] = st["px"]
