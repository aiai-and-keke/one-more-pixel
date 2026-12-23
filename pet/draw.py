# 一帧怎么画：先问它这会儿在干嘛，让 poses.py 把手脚表情摆好，再从后往前一层层画。
import math

from . import look, outfits, poses, scenes, tailor
from .canvas import V, cells, cv, hc, rect, runs, small
from .look import C
from .state import book, live, st
from .talk import draw_bubble, draw_hearts


def mode_now():          # 它这会儿在干嘛，排在前面的先演
    if st["drag"] is not None and st["dragged"]:
        return "drag"
    if st["fetch"]:
        return "fetch"
    if st["show"]:
        return st["show"]["kind"]
    if st["eat"] > 0:
        return "eat"
    if st["friend"] or st["hug"] or st["shy"] > 0 or st["wx_show"] > 0:
        return "idle"          # 正跟你玩呢，手上的活先放下
    if live["mode"] in ("work", "think"):
        return live["mode"]
    if st["sleep"]:
        return "sleep"
    return "walk" if st["walk"] > 0 else "idle"


class Frame:          # 这一帧；衣服文件里的 d 也是它
    rect, cells, hc = staticmethod(rect), staticmethod(cells), staticmethod(hc)
    C = C

    def __init__(self, t, now):
        self.t, self.now, self.G = t, now, V.G
        self.m = mode_now()
        self.dy = round((1 - math.cos(t / 1.8 * 2 * math.pi)) * V.S)          # 呼吸
        self.lx, self.ly = st["look"] * round(2 * V.S), 0
        self.al, self.ar = [*look.HANDS[0], 0, 0], [*look.HANDS[1], 0, 0]
        self.lift = [0, 0, 0, 0]          # 四条腿各抬多高
        self.eyes, self.mouth = "open", None
        self.behind, self.mid, self.front = [], [], []
        self.petted = st["purr"] > 0
        self.happy = self.petted or st["jump"] > 0 or st["eat"] > 0
        self.shy = self.act = self.carrying = self.sleeves = False          # sleeves：穿着套头的衣服，手是衣服上画的
        self.moving = st["jump"] > 0 or self.m in ("walk", "dance", "fetch")

    def up(self, n):          # 往上抬 n 格
        self.dy -= round(n * self.G)

    def look_up(self):
        self.ly = -round(2 * V.S)

    def look_right(self):
        self.lx = round(2 * V.S)

    @property
    def mouth_busy(self):          # 嘴正忙着：衣服上的小嘴、舌头先不画
        return self.mouth is not None

    def palms(self):          # 看得见手心的手：(列, 行, dx, dy)。捂着脸的时候是手背朝外
        return [(a[0], a[1], a[2], self.dy + a[3]) for a in (self.al, self.ar) if not (self.shy and a[1] < 5.5)]


def pose(f, wear, pal):          # 把手脚表情摆好
    m = f.m
    if m == "drag":
        poses.drag(f)
    elif m == "sleep":
        f.dy, f.eyes = 0, "line"
    elif m == "walk":
        k = int(f.t * 6) % 2
        f.lift = [k, 1 - k, 1 - k, k]
    elif m == "eat":
        f.eyes, f.mouth = "squint", [(6.5, 7.4, 1, 0.5 + 0.5 * (int(f.t * 8) % 2), "K")]
        if st["eat"] < 0.9:
            f.up(-abs(math.sin(f.t * 16)) * 0.3)
    elif m == "work":
        poses.WORK.get(live["act"], poses.keyboard)(f)
    elif m in ("sing", "dance"):
        (poses.sing if m == "sing" else poses.dance)(f)
    elif m == "fetch":
        poses.fetch(f, wear in outfits.WARD and outfits.WARD[wear].get("MOUTH_FETCH"))
    elif m == "idle":
        if pal:
            scenes.friend_pose(f, pal)
        elif st["hug"]:
            poses.hug(f)
        elif st["shy"] > 0:
            f.shy = True
            poses.shy(f)
        elif st["wx_show"] > 0:
            scenes.weather_pose(f)
        elif st["alarm"]:
            pass
        elif st["pose"] == "outfit" and outfits.has_act(wear):
            f.act = True
            if wear in outfits.WARD:
                outfits.paint(wear, "pose", f)
            else:
                made_pose(f, outfits.MADE[wear]["act"])
        elif st["pose"] in poses.IDLE:
            poses.IDLE[st["pose"]](f)
    if st["jump"] > 0:
        f.up(math.sin(min(st["jump"], 1) * math.pi) * 2.2)
    if f.petted and f.eyes == "open":
        f.eyes = "squint"


def draw_eyes(f):
    kind, dy = f.eyes, f.dy
    if kind == "open":
        if f.t % 3.7 <= 3.55:          # 隔几秒眨一下
            for x, y, w, h in look.EYES:
                rect(x, y, w, h, C["K"], dx=f.lx, dy=dy + f.ly)
        return
    for x, y, w, h in look.EYES:
        if kind == "smile":
            cells([".K.", "K.K"], x - 0.5, y + 0.4, dy=dy, g=small(0.5))
        elif kind == "line":
            rect(x - 0.25, y + 1.5, w + 0.5, 0.5, C["K"], dy=dy)
        elif kind == "squint":
            rect(x - 0.25, y + 0.75, w + 0.5, 0.5, C["K"], dy=dy)
        elif kind == "wide":
            rect(x - 0.25, y - 0.25, w + 0.5, h + 0.5, C["K"], dy=dy)
            rect(x + 0.1, y, 0.5, 0.5, C["W"], dy=dy)
    if kind in ("smile", "squint"):          # 开心的时候脸上两团红
        rect(3, 7, 1.5, 0.6, C["P"], dy=dy)
        rect(9.5, 7, 1.5, 0.6, C["P"], dy=dy)


# ---------------------------------------------------------------- 裁缝铺里自己画的
def made_pose(f, act):          # 小动作：穿上先演一遍，平时闲着也会演
    k = (f.t % 3.4) / 3.4
    f.happy = True
    if act == "flap":          # 蹲一下、飞起来悬着、落地
        f.up(-0.35 if k < 0.15 else 1.4 + 0.2 * math.sin(f.t * 9) if k < 0.85 else 0)
    elif act == "bob":          # 两只手扶着头顶，一蹦一蹦
        f.up(abs(math.sin(f.t * 3.7)) * 0.45)
        f.al, f.ar = [1, 2.6, 0, 0], [11, 2.6, 0, 0]


def made_layer(rs, **kw):
    runs(rs, tailor.X0, tailor.Y0, tailor.U, **kw)


def made_back(f, it):
    left, right, t = look.BODY[0], look.BODY[0] + look.BODY[2], f.t
    made_layer(it["_bM"], dy=f.dy)
    if it["act"] == "flap":          # 左右两半绕着身体两边一张一合：害羞了收起来，开心了扇得快，平时四秒多扇两下
        if f.shy:
            s = 0.62
        elif f.act:
            s = 1 - 0.3 * abs(math.sin(t * 16))
        elif f.happy:
            s = 1 - 0.25 * abs(math.sin(t * 12))
        else:
            s = 1 - 0.2 * abs(math.sin(t % 4.2 * 2 * math.pi)) if t % 4.2 < 1 else 1.0
        made_layer(it["_bL"], dy=f.dy, sx=s, pivot=left)
        made_layer(it["_bR"], dy=f.dy, sx=s, pivot=right)
    elif it["act"] == "wag":          # 一上一下、一伸一缩地摇
        s = math.sin(t * (17 if f.happy else 5))
        up = round(s * 0.16 * f.G)
        made_layer(it["_bL"], dy=f.dy + up, sx=1 - 0.07 * (1 - s), pivot=left)
        made_layer(it["_bR"], dy=f.dy - up, sx=1 - 0.07 * (1 + s), pivot=right)
    else:
        made_layer(it["_bL"] + it["_bR"], dy=f.dy)


def made_front(f, it):
    hop = 0.0
    if it["act"] == "bob":          # 头顶上那块比身子慢半拍、颠得高一点
        hop = abs(math.sin(f.t * 3.7 - 0.9)) if f.act else abs(math.sin(f.t * 2.6)) * 0.28
    made_layer(it["_mid"], dy=f.dy)
    for i, rs in enumerate(it["_foot"]):          # 衣服上画的脚跟着腿抬
        made_layer(rs, dy=f.dy - round(f.lift[i] * 0.5 * f.G))
    made_layer(it["_head"], dy=f.dy - round(hop * f.G))
    for rs, a, (hx, hy) in ((it["_armL"], f.al, look.HANDS[0]), (it["_armR"], f.ar, look.HANDS[1])):          # 它的手到哪儿，衣服上画的手跟到哪儿
        made_layer(rs, dx=a[2] + round((a[0] - hx) * f.G), dy=f.dy + a[3] + round((a[1] - hy) * f.G))


# ---------------------------------------------------------------- 一帧
def draw(t, now):
    cv.begin()
    keep_x = V.OX
    wear = book["wear"]
    made = outfits.MADE.get(wear)
    pal = scenes.friend_now(now) if st["friend"] else None
    f = Frame(t, now)
    f.sleeves = bool(made and made["_arms"])
    pose(f, wear, pal)
    dy = f.dy

    # 身后
    if made:
        made_back(f, made)
    else:
        outfits.paint(wear, "back", f)
    for fn in f.behind:
        fn()
    if f.m == "think":
        dots(t, outfits.has_hat(wear))

    # 身子、腿、脸、手
    rect(*look.BODY, C["O"], dy=dy)
    if not (made and made["_legs"]):
        for i, (x, y, w, h) in enumerate(look.LEGS):
            rect(x, y, w, h - f.lift[i] * 0.5, C["O"], dy=dy)
    draw_eyes(f)
    for x, y, w, h, c in f.mouth or ():
        rect(x, y, w, h, C[c], dy=dy)
    outfits.paint(wear, "under", f)
    if not f.sleeves:
        for a in (f.al, f.ar):
            rect(a[0], a[1], look.HAND, look.HAND, C["O"], dx=a[2], dy=dy + a[3])
    for fn in f.mid:
        fn()

    # 头上、身上的衣服
    if f.m == "work" and live["act"] == "type" and not (made and made["_hat"]):
        cells(["....YYYY....", "..YYYYYYYY..", ".yYYYYYYYYy."], 1, 1, dy=dy)          # 敲键盘的时候戴安全帽
    else:
        outfits.paint(wear, "hat", f)
    outfits.paint(wear, "body", f)
    if made:
        made_front(f, made)
    if st["alarm"]:          # 到点了：头上举着小铃铛晃
        cells([".Y.", "YYY", "YYY", "yKy"], 11.5, 0, dx=round(math.sin(t * 9) * 0.3 * f.G), dy=dy)

    # 最前面的、身边的
    for fn in f.front:
        fn()
    if st["fetch"]:
        scenes.flying_ball(keep_x)
    scenes.helpers(t, f.m, bool(pal))
    if pal:
        scenes.friend(t, pal)
    if f.m == "sleep":
        for i in range(3):
            k = (t * 0.45 + i / 3) % 1
            font = ("Consolas", -int((1 + i * 0.4) * f.G * 1.3), "bold")
            cv.text(V.OX + (11 + k * 2.5) * f.G, V.OY + (2 - k * 4) * f.G, "z", font, "#8a9ad8")
    scenes.snack(t)
    draw_hearts()
    draw_bubble(pal["bubble"] if pal else 0)
    cv.end()
    V.OX = keep_x


def dots(t, hat):          # 想事情：三个点轮着亮；头上有东西就从右上角斜着冒出去
    for i in range(3):
        c = C["Z"] if i == int(t / 0.4) % 3 else C["z"]
        if hat:
            rect(11.6 + i * 0.8, 1.0 - i, 0.8, 0.8, c)
        else:
            rect(4 + i * 2, 0.6, 1, 1, c)
