# 它身边的：天气、来串门的小企鹅、旁边站着的小帮手、地上的零食和扔出去的球。
import math

from . import look
from .canvas import BIG_HEART, HEART, V, cells, cv, hc, rect, small
from .look import C
from .poses import BALL, flip
from .state import TEST, live, st

SNACKS = [[".E.", "RRR", ".R."], ["yyy", "yKy", "yyy"], ["HWH", "WHW", "HWH"], [".YY", "YYy", "Yy."]]          # 草莓、饼干、糖、小面包


def snack(t):
    sn = st["snack"]
    if sn:
        k, g = sn.get("fly"), round(V.G * 0.8)
        if k is None:
            cells(SNACKS[sn["kind"]], 16, 8.6 - abs(math.sin(t * 3)) * 0.3, g=g)
        else:          # 被点了就飞进嘴里
            cells(SNACKS[sn["kind"]], 16 - 9.5 * k, 8.6 - math.sin(k * math.pi) * 3 - 1.2 * k, g=g)


def flying_ball(ox):          # 球在屏幕上的位置不跟着它跑
    fe = st["fetch"]
    if fe["stage"] == "show":
        cells(BALL, 11.2, 8.8, g=small(0.55))
    elif fe["stage"] not in ("back", "pick"):
        cells(BALL, (fe["bx"] - (st["px"] - V.WW / 2) - ox) / V.G - 1.1, fe["by"], g=small(0.55))


# ---------------------------------------------------------------- 外面的天气，演在它身边
def weather_pose(f):
    k, t = st["wx_kind"], f.t
    if k == "rain":
        f.ar = [11, 4.3, 0, 0]
    elif k == "snow":
        f.ar = [11, 3.7, 0, 0]
        f.look_up()
    elif k == "storm":          # 捂住耳朵
        f.al, f.ar = [1.6, 4.4, 0, 0], [10.4, 4.4, 0, 0]
    elif k == "wind":          # 被吹得往旁边歪，按住脑袋
        V.OX += round((0.45 + math.sin(t * 8) * 0.14) * f.G)
        f.al, f.ar, f.eyes = [2.0, 2.4, 0, 0], [10.0, 2.4, 0, 0], "squint"
    cold = bool(st["wx"]) and st["wx"]["now"]["feel"] <= 0
    if cold and k != "wind":          # 零度以下：冷得直哆嗦
        V.OX += round(math.sin(t * 34) * 0.07 * f.G)
    f.front.append(lambda: weather(t, k, f.dy, cold))


def weather(t, k, dy, cold):
    if k in ("rain", "storm"):
        if k == "storm":          # 一团乌云，隔一会儿一道闪电
            hc(["...ssss.....sss...", ".ssSSSSsssssSSSss.", "sSSSSSSSSSSSSSSSSs", "sSSSSSSSSSSSSSSSSs", ".ssssssssssssssss."], 1.6, -2.4, u=0.6)
            if TEST or int(t * 2.2) % 3 == 0:
                hc(["..YY", ".YY.", "YYYY", "..YY", ".YY.", ".Y.."], 12.2, 0.4, u=0.45)
        else:          # 一把小红伞，伞柄斜着接到右手
            rect(8.35, -1.2, 0.3, 0.5, C["n"], dy=dy)
            hc([".......RRRRRRRR.......", "....RRRRHRRRRHRRRR....", "..RRRRRRHRRRRHRRRRRR..",
                ".RRRRRRRHRRRRHRRRRRRR.", "RRRRRRRRHRRRRHRRRRRRRR", "RRR.RRRR.RRRR.RRRR.RRR"], 3.0, -0.8, dy=dy)
            for i in range(4):
                rect(8.5 + i * 0.75, 2.2 + i * 0.55, 0.8, 0.6, C["n"], dy=dy)
        for i in range(13):
            x, y = (i * 1.67 + 0.6) % 20 - 3.5, (t * 8.5 + i * 3.1) % 13.5 - 3.5
            if (k == "rain" and 2.7 < x < 14.2 and y > -0.6) or (k == "storm" and y < 0.8):          # 伞底下淋不到；打雷的雨从云底下开始落
                continue
            rect(x, y, 0.3, 0.85, C["B"])
    elif k == "snow":
        flakes = [((i * 1.57 + math.sin(t * 1.2 + i) * 0.7 + 0.4) % 20 - 3.5, (t * 1.7 + i * 1.29) % 13.5 - 3.5, 0, 0.5 if i % 3 else 0.7)
                  for i in range(13)]
        for x, y, d, q in flakes + [(11.8, 3.0, dy, 0.6)]:          # 浅蓝芯、蓝边，深浅桌面上都看得见；最后那片接在手心里
            rect(x - 0.12, y - 0.12, q + 0.24, q + 0.24, C["B"], dy=d)
            rect(x, y, q, q, C["b"], dy=d)
    elif k == "wind":
        for i in range(7):
            x, y, n = (t * 15 + i * 4.1) % 29 - 9, 0.4 + i * 1.55 + math.sin(t * 3 + i) * 0.2, 2.8 + (i % 3) * 0.9
            rect(x, y, n, 0.3, C["S"])
            rect(x + 1.2, y + 0.5, n * 0.5, 0.22, C["G"])
        for i, c in enumerate("fYaf"):          # 被吹跑的小叶子
            p = (t * 0.9 + i * 0.29) % 1
            rect(-7 + p * 27, 1.5 + i * 2.3 + math.sin(p * 9 + i) * 1.1, 0.9, 0.5, C[c])
    elif k == "sun":
        big = ["..Y..Y..", ".......Y", "Y.YYYY..", "..YYYY.Y", "Y.YYYY..", "..YYYY.Y", "Y.......", "..Y..Y.."]
        small_sun = [".Y....Y.", "..YYYY..", ".YYYYYY.", ".YYYYYY.", ".YYYYYY.", ".YYYYYY.", "..YYYY..", ".Y....Y."]
        hc(big if int(t * 3) % 2 else small_sun, 12.4, -2.8, u=0.62)
        rect(3.5, 4.9, 2.2, 1.7, C["K"], dy=dy)          # 小墨镜
        rect(8.3, 4.9, 2.2, 1.7, C["K"], dy=dy)
        rect(5.7, 5.2, 2.6, 0.3, C["K"], dy=dy)
        rect(3.8, 5.1, 0.5, 0.3, C["W"], dy=dy)
        rect(8.6, 5.1, 0.5, 0.3, C["W"], dy=dy)
    elif k == "moon":
        hc(["..YYY.", ".YY...", "YY....", "YY....", ".YY...", "..YYY."], 12.6, -2.8, u=0.62)
        for i, (x, y) in enumerate(((1.0, -1.8), (-1.8, 1.2), (16.2, 3.0), (9.4, -2.6), (-0.6, 5.0))):
            if int(t * 2 + i) % 3:
                rect(x, y, 0.45, 0.45, C["Y"])
    elif k == "cloud":
        hc(["...zzzz.....", ".zzzzzzzzz..", "zzzzzzzzzzzz", ".GGGGGGGGGG."], 10.4 + math.sin(t * 0.7) * 1.2, -2.6, u=0.6)
        hc(["..zzz...", "zzzzzzz.", ".GGGGGG."], -2.4 - math.sin(t * 0.5) * 0.8, -0.8, u=0.6)
    elif k == "fog":
        for i in range(4):
            x, n = -4 + math.sin(t * 0.5 + i * 1.3) * 1.6, (i % 2) * 3
            rect(x, 2.4 + i * 2.1, 9 + n, 0.5, C["z"])
            rect(x + 10.5 + n, 2.4 + i * 2.1, 5, 0.5, C["z"])
    if cold and k not in ("rain", "snow", "storm"):          # 嘴边两小团白气
        for q in (0.0, 0.5):
            p = (t * 0.7 + q) % 1
            g = 0.5 + p * 0.5
            rect(10.9 + p * 1.2, 6.8 - p * 2.2, g + 0.2, g + 0.2, C["B"], dy=dy)
            rect(11.0 + p * 1.2, 6.9 - p * 2.2, g, g, C["b"], dy=dy)


# ---------------------------------------------------------------- 小帮手
def mini(kind, cx, base, u, t, mirror=False):
    """画一只小帮手：cx 是中心在第几列，base 是脚底在第几行，u 是它的一小格有多大；
    mirror 左右反过来（贴着屏幕右边时，举着的东西不伸出屏幕）。返回它占的框 (左, 右, 上, 种类)，点它的时候用。"""
    bob = abs(math.sin(t * 3.1)) * 0.18

    def at(rows, gx, gy):
        if mirror:
            rows, gx = flip(rows), 12 - gx - max(map(len, rows))
        hc(rows, cx - 6 * u + gx * u, base - 7 * u - bob + gy * u, u=u)

    wide = 6.5
    if kind == "gear":
        a, b = [".g.g.", "ggggg", ".gzg.", "ggggg", ".g.g."], ["g.g.g", ".ggg.", "ggzgg", ".ggg.", "g.g.g"]
        hc(a if int(t * 3) % 2 else b, cx - 2.5 * u, base - 5 * u, u=u)
        wide = 3
    else:
        c = look.MINI_COLOR[kind]
        hand, up = [c + c, c + c], abs(math.sin(t * 6))
        at([r.replace("C", c) for r in look.MINI], 0, 0)
        at(["PP"], 2.6, 3)
        at(["PP"], 7.4, 3)
        at(hand, 0, 2.2)
        if kind == "agent":          # 小作品：安全帽，小锤子敲呀敲
            at(["...YYYYYY...", "..YYYYYYYY..", ".yYYYYYYYYy."], 0, -1.6)
            at(hand, 10, 1.2 - up * 1.4)
            at(["gggg", "gggg", ".y..", ".y.."], 10.6, -2.4 - up * 1.4)
        elif kind == "gemini":          # 双子座：头顶一颗四角星，举着放大镜左看右看
            sx = math.sin(t * 1.7) * 1.6
            at([".Y.", "YWY", ".Y."], 4.5, -3.6 - math.sin(t * 2.4) * 0.4)
            at(hand, 10 + sx * 0.3, 2.0)
            at([".gg.", "gbbg", "gbbg", ".gg.", "...y"], 11.2 + sx, 0.2)
        else:          # Codex：支着小画架，画布上的颜色一点一点多起来
            at(hand, 10, 1.6 + up)
            at(["K", "y", "y"], 12.2, -0.6 + up)
            at(["yyyyyyy", "yWWWWWy", "yWWWWWy", "yWWWWWy", "yWWWWWy", "yyyyyyy", ".y...y.", ".y...y."], 13.5, -1.5)
            dots = (("R", 1, 1), ("Y", 3, 2), ("B", 2, 3), ("H", 4, 1), ("E", 4, 4), ("R", 1, 4))
            for ch, x, y in dots[:int(t * 1.2) % (len(dots) + 1)]:
                at([ch], 13.5 + x, -1.5 + y)
    right = wide + (8 if kind == "codex" else 0)
    return V.OX + round((cx - wide * u) * V.G), V.OX + round((cx + right * u) * V.G), V.OY + round((base - 9 * u) * V.G), kind


def helpers(t, m, pal):
    t = int(t * 8) / 8          # 小帮手一秒动八下就够了：它们站在两头，动一下整个窗口都要重画
    out, G = [], V.G
    who = [k for k in ("codex", "agent", "gemini") for _ in range(live[k])]
    gears = live["gear"]
    if not st["bye"]:
        for i, (x, y) in enumerate([(-1.1, 11.0), (0.9, 11.0), (-0.1, 9.3)][:gears]):          # 小齿轮挤在左脚边叠成一小堆，多了写「×几」
            out.append(mini("gear", x, y, 0.4, t + (0.34 if i == 1 else 0)))
        if gears > 3:
            cv.text(V.OX + round(-0.7 * G), V.OY + round(6.9 * G), "×%d" % gears, ("Microsoft YaHei UI", -max(13, round(G * 0.85)), "bold"), "#8a7582")

        # 站位（中心在第几列）：左边两个、右边两个。Codex 带着画架占地方，它在左边时那边只站它；
        # 贴着屏幕边、小企鹅来的时候，那一边不站
        def edge(c):          # 第 c 列在屏幕上的横坐标
            return st["px"] - V.WW / 2 + V.OX + c * G

        shift = -2.6 if gears else 0
        left, right = st["px"] - (14 - shift) * G > 0, not pal and m != "fetch"
        spots, mirrored = [], set()
        if left:
            spots = [-7.4 + shift] if who[:1] == ["codex"] else [-4.9, -10.5] if gears else [-4.6, -10.4]
        for c in (18.6, 24.4) if right else ():
            if edge(c + 5.0) <= V.SW:
                spots.append(c)
            elif edge(c + 2.8) <= V.SW:
                spots.append(c)
                mirrored.add(c)
        if who[:1] == ["codex"] and not left:
            spots = spots[:1]
        if 24.4 in spots and who[spots.index(18.6) if 18.6 in spots else 0:][:1] == ["codex"]:
            spots.remove(24.4)          # 右边第一只带着画架，后面那个位置就站不下了
        for i, (k, c) in enumerate(zip(who, spots)):
            out.append(mini(k, c, 11.0, 0.45, t + i * 0.7, mirror=c in mirrored and k != "codex"))
        if len(who) > len(spots):
            x = 26.6 if right and edge(28.2) <= V.SW else -12.6
            font = ("Microsoft YaHei UI", -max(11, G), "bold")
            cv.text(V.OX + round(x * G), V.OY + round(5.5 * G), "+%d" % (len(who) - len(spots)), font, "#b07a66")
    st["minis"] = out


# ---------------------------------------------------------------- 好朋友小企鹅来串门
# 摇摇摆摆走进来（0～2.2 秒）→ 走近 → 贴贴（4.2～6.2）→ 并排坐，中间可能举高高（8.6～13）→ 挥手（17）→ 走回去（到 20.6）
FRIEND_SEC = 20.6


def friend_now(now):
    b = st["friend"]
    k = now - b["t0"]
    lift = b["lift"] if 8.6 <= k < 13.0 else ""          # "me" 小企鹅举它、"it" 它举小企鹅
    lk = lh = 0.0
    if lift:          # lk 举到几成高、lh 举起来几格（到顶以后一颠一颠）
        lk = min(1.0, (k - 8.6) / 0.5) if k < 12.4 else max(0.0, 1 - (k - 12.4) / 0.5)
        bounce = abs(math.sin((k - 9.1) * math.pi / 0.8)) * 0.9 if 9.1 <= k < 12.4 else 0.0
        lh = lk * ((7.1 if lift == "me" else 8.6) + bounce)
    return {"k": k, "side": b["side"], "hat": b["hat"], "lift": lift, "lk": lk, "lh": lh, "hug": 4.2 <= k < 6.2, "sit": 6.2 <= k < 17,
            "bubble": lk * {"me": 3.2, "it": 5.4}.get(lift, 0)}


def friend_pose(f, b):
    t = f.t
    f.lx = b["side"] * round(2 * V.S)
    if b["sit"]:
        V.OX += round(math.sin(t * 1.4 * math.pi / 2) * 0.35 * f.G)
        f.eyes = "smile"
    elif b["hug"]:          # 往小企鹅那边靠，牵住它的手
        V.OX += b["side"] * round(0.3 * f.G)
        f.eyes, f.happy = "smile", True
        if b["side"] > 0:
            f.ar = [11.4, 6.4, 0, 0]
        else:
            f.al = [0.6, 6.4, 0, 0]
    if b["lift"] == "me":
        f.up(b["lh"])
        if b["lk"] > 0.3:          # 被举着：张开手当翅膀
            f.al = [0.7, 4.3, 0, round(math.sin(t * 10) * 0.12 * f.G)]
            f.ar = [11.3, 4.3, 0, round(math.sin(t * 10 + 1) * 0.12 * f.G)]
    elif b["lift"] and b["lk"] > 0.3:          # 举着小企鹅：两只手举过头顶托着它的脚
        f.al, f.ar = [3.0, 1.6, 0, 0], [9.0, 1.6, 0, 0]


PENGUIN = ["....NNNNNN....", "..NNNNNNNNNN..", ".NNNNNNNNNNNN.", ".NNNWWNNWWNNN.", "NNNWWWWWWWWNNN", "NNWWWWWWWWWWNN", "NNWWWWWWWWWWNN",
           "NNNWWWWWWWWNNN", "NNNWWWWWWWWNNN", "NNWWWWWWWWWWNN", "NNWWWWWWWWWWNN", ".NWWWWWWWWWWN.", "..NWWWWWWWWN.."]


def friend(t, b):          # 圆滚滚的小企鹅，左上角在 (x, 3.9)，七格宽
    k, sd, G = b["k"], b["side"], V.G
    near, far, close = (15.0, 24.0, 12.2) if sd > 0 else (-8.0, -17.0, -5.2)
    walking = True
    if k < 2.2:
        x = far + (near - far) * k / 2.2
    elif k < 3.2:
        x, walking = near, False
    elif k < 4.2:
        x = near + (close - near) * (k - 3.2)
    elif k < 18.2:
        x, walking = close - (sd * 0.4 if b["hug"] else 0), False
        if b["lift"]:          # 举高高：走到它正下面，或者被它举到头顶上
            x = close + (3.5 - close) * b["lk"]
    else:
        x = close + (far - close) * min(1.0, (k - 18.2) / 2.2)
    step = math.sin(k * 11) if walking else 0.0          # 走路左右摇：脚踩着地，越往上歪得越多
    tilt = step * 0.9 if walking else math.sin(t * 1.4 * math.pi / 2) * 0.25 if b["sit"] and not b["lift"] else 0.0
    dy = round((1 - math.cos(t / 1.5 * 2 * math.pi)) * V.S)
    if b["lift"] == "it":
        dy -= round(b["lh"] * G)
    y, cosy, wave = 3.9, 4.2 <= k < 17, 17 <= k < 18.2

    def at(gx, gy, w, h, c):          # 身上的一块：跟着身子一起歪
        rect(x + gx + tilt * (1 - gy / 6.5), y + gy, w, h, C[c], dy=dy)

    for gx, up in ((1.2, max(0.0, step)), (4.0, max(0.0, -step))):          # 橙色的小脚，走路时一只一只抬
        rect(x + gx, 10.35 - up * 0.5, 1.8, 0.65, C["a"], dy=dy)
    arms = b["lk"] if b["lift"] == "me" else 0.0
    for left in (True, False):          # 两只小翅膀
        out = (sd < 0) == left          # 离它远的那只
        gx = -0.45 if left else 6.55
        if arms > 0.3:          # 举着它：翅膀往上托
            at(gx, 2.8 - 3.4 * arms, 0.9, 3.0, "M")
        elif wave and out:          # 挥手
            at(gx + (-0.7 if left else 0.7), 0.7 - abs(math.sin(t * 6)) * 0.8, 0.9, 2.3, "M")
            at(gx, 2.6, 0.9, 1.0, "M")
        elif walking:          # 走路的时候翅膀往两边张开一点
            at(gx + (-0.6 if left else 0.6), 3.2, 1.2, 0.9, "M")
        else:
            at(gx, 2.9, 0.9, 2.6, "M")
    for j, r in enumerate(PENGUIN):
        hc([r], x + tilt * (1 - j / 13), y + j * 0.5, dy=dy)
    for gx in (1.75, 4.75):
        if cosy:          # 贴着的时候眯眼笑
            hc([".K.", "K.K"], x + gx - 0.1 + tilt * 0.65, y + 2.15, dy=dy, u=0.25)
        else:
            at(gx - sd * 0.12, 2.0, 0.5, 0.9, "K")
    at(2.9, 2.65, 1.2, 0.35, "a")          # 小嘴
    at(3.2, 3.0, 0.6, 0.3, "y")
    at(1.2, 3.0, 0.9, 0.4, "l")          # 腮红
    at(4.9, 3.0, 0.9, 0.4, "l")
    if b["hat"] == "flower":          # 每回来戴的换一样
        hc([".H.", "HYH", ".H."], x + 2.75 + tilt, y - 1.3, dy=dy)
    elif b["hat"] == "crown":
        hc(["Y.Y.Y", "YYYYY", "YHYHY"], x + 2.5 + tilt, y - 1.0, dy=dy, u=0.4)
    else:
        at(0.1, 3.65, 6.8, 0.7, "R")
        at(4.6, 4.3, 0.9, 1.3, "R")
    mid = (x + 10) / 2          # 两只中间
    if b["hug"]:
        g = max(3, round(G * (0.4 + min(1.0, (k - 4.2) * 2) * 0.3 + abs(math.sin(k * 9)) * 0.05)))
        cells(BIG_HEART, mid - 4 * g / G, -2.4 - (k - 4.2) * 0.3, g=g)
    elif b["sit"] and not b["lift"]:
        q = ((k - 6.2) / 2.4) % 1
        if q < 0.8:
            cells(HEART, mid - 1.5 + math.sin(q * 6) * 0.5, 0.5 - q * 4)
