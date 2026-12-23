# 它的每一个动作，一个函数一样：闲着的小动作（IDLE）、干活的样子（WORK）、唱歌跳舞这些。
#
# f 是这一帧（draw.py 的 Frame）。动作只管把这几样摆好，draw 按先后画出来：
#   f.al、f.ar     两只手在哪：[列, 行, 再挪几个像素, 几个像素]
#   f.lx、f.ly     眼珠往哪边看（像素）
#   f.eyes        open 睁着、smile 弯弯的、line 闭着、squint 眯成缝、wide 睁圆
#   f.mouth       嘴：[(x, y, 宽, 高, 颜色字母), ...]
#   f.behind、f.mid、f.front   画在身子后面、手和帽子之间、最前面的东西（一个个函数）
import math, random

from .canvas import BIG_HEART, HEART, V, cells, cv, hc, rect, small, spark
from .look import C
from .state import st

BERRY = (["..EE..", ".EEEE.", "RRRRRR", "RyRRyR", ".RRRR.", ".RyRR.", "..RR.."],          # 草莓：整颗 → 一口一口 → 只剩尖尖
         ["R...RR", "RyRRyR", ".RRRR.", ".RyRR.", "..RR.."], [".R.RR.", ".RRRR.", ".RyRR.", "..RR.."],
         [".RRRR.", ".RyRR.", "..RR.."], [".RRRR.", ".RyRR.", "..RR.."])
BIG_STAR = (["....Y....", "....Y....", "...YYY...", "..YYYYY..", "YYYYcYYYY", "..YYYYY..", "...YYY...", "....Y....", "....Y...."],
            [".........", "....Y....", "...YYY...", "..YYYYY..", ".YYYcYYY.", "..YYYYY..", "...YYY...", "....Y....", "........."])
KITE = ["...R...", "..RYR..", ".RRYRR.", "RYYYYYR", ".RRYRR.", ".RRYRR.", "..RYR..", "..RYR..", "...R..."]
SCOPE = ["ssYSSSY.", "ssYSSSYb", "ssYSSSYb", "ssYSSSY."]
PLANE = ["BB.......", "BWBBB....", "BWWWWBBB.", ".BWWWWWWB", "..BWWBBB.", "...BB...."]
BALL = [".RR.", "RWRR", "RRRR", ".RR."]


def flip(rows):
    return [r[::-1] for r in rows]


def progress(f, sec):          # 这一轮演到哪儿（0～1），从换到这个动作的那一刻算起；自测时可以钉住
    return st["pin"] if st["pin"] is not None else ((f.t - st["p0"]) % sec) / sec


# ---------------------------------------------------------------- 闲着的小动作
def wave(f):
    dx = round(abs(math.sin(f.t * 5.2)) * 0.5 * f.G)
    f.ar = [11, 3, dx, -dx // 2]


def float_hearts(f):
    def draw():
        for i, (x, y) in enumerate(((11, 0), (0, 1))):
            k = (f.t / 2.2 + i * 0.5) % 1
            if 0.1 < k < 0.85:
                cells(HEART, x, y, dy=round((0.75 - k * 1.5) * f.G))
    f.behind.append(draw)


def hop(f):
    k = (f.t % 0.9) / 0.9
    h = math.sin((k - 0.45) / 0.55 * math.pi) * 1.5 if k > 0.45 else 0
    f.up(h)
    f.happy = True
    f.behind.append(lambda: rect(3 + 0.5 * (h > 0), 11.2, 8 - (h > 0), 0.4, C["G"]))          # 脚下的影子


def flower(f):
    def draw():
        rect(12, 3, 1, 3, C["E"], dy=f.dy)
        cells([".H.", "HYH", ".H."], 11, 0, dx=round(math.sin(f.t * 3.1) * 0.3 * f.G), dy=f.dy)
    f.mid.append(draw)


def hold_heart(f):
    f.al, f.ar = [2, 8, 0, 0], [10, 8, 0, 0]
    f.front.append(lambda: cells(BIG_HEART, 3, 7, dy=f.dy - round(abs(math.sin(f.t * 4)) * 0.25 * f.G)))


def stars(f):
    def draw():
        for i, (x, y) in enumerate(((0, 1), (12.4, -1), (12.6, 7), (0.2, 8), (6.2, -2.5))):
            if (f.t / 1.6 + i * 0.25) % 1 < 0.5:
                spark(x, y, f.G // 2)
    f.behind.append(draw)


def yawn(f):
    k = f.t % 5
    y = math.sin(k / 2.5 * math.pi) if k < 2.5 else 0.0
    if y > 0:
        f.al, f.ar = [1 - y * 0.5, 6 - y * 4, 0, 0], [11 + y * 0.5, 6 - y * 4, 0, 0]
        f.mouth = [(6.5 - y * 0.4, 7.3, 1 + y * 0.8, 0.4 + y * 1.2, "K")]
    if y > 0.3:
        f.eyes = "smile"
    if y > 0.5:
        font = ("Microsoft YaHei UI", -int(1.3 * f.G), "bold")
        f.mid.append(lambda: cv.text(V.OX + 12.5 * f.G, V.OY + 3 * f.G + f.dy, "哈～", font, C["n"]))


def notes(f, t0, size):          # 飘出来的音符
    font = ("Segoe UI Symbol", -int(size * f.G), "bold")
    for i in range(3):
        k = ((f.now - t0) / 1.7 + i / 3) % 1
        if k < 0.9:
            x, y = 10.5 + k * 3.5 + math.sin(k * 7 + i) * 0.4, 4 - k * 6
            cv.text(V.OX + x * f.G, V.OY + y * f.G + f.dy, "♪" if i % 2 else "♫", font, (C["H"], C["B"], C["Y"])[i])


def hum(f):
    V.OX += round(math.sin(f.t * 1.4 * math.pi / 2) * 0.35 * f.G)
    f.eyes, f.mouth = "smile", [(6.5, 7.5, 1, 0.4, "K")]
    f.mid.append(lambda: notes(f, 0, 1.8))


def bubbles(f):
    f.mouth = [(6.6, 7.4, 0.8, 0.8, "K")]

    def draw():
        for i in range(4):
            k = (f.t / 3.2 + i / 4) % 1
            r, q = (0.35 + k * 0.75) * f.G, max(2, f.G // 4)
            X, Y = V.OX + (8 + k * 6 + math.sin(k * 6 + i) * 0.6) * f.G, V.OY + (7 - k * 8) * f.G
            cv.ring(X, Y, r, C["B"], max(1, f.G // 4))
            cv.box(X - r * 0.5, Y - r * 0.5, X - r * 0.5 + q, Y - r * 0.5 + q, C["W"])
    f.mid.append(draw)


def butterfly(f):          # 小蝴蝶飞 8 字，飞近了伸手够
    bx, by = 6 + math.sin(f.t * 0.9) * 8, 1 + math.sin(f.t * 1.8) * 2.5
    f.lx = round(max(-1, min(1, (bx - 6) / 3)) * 2 * V.S)
    f.ly = -round(2 * V.S) if by < 3 else 0
    if math.sin(f.t * 0.9) > 0.75:
        f.ar = [11, 3, 0, 0]
    wings = ["HH.HH", "HlKlH", ".lKl.", "HH.HH"] if int(f.t * 7) % 2 else ["..H..", ".lKl.", ".lKl.", "..H.."]
    f.mid.append(lambda: cells(wings, bx, by, g=small(0.75)))


def bounce_ball(f):
    h = abs(math.sin(f.t * math.pi / 0.7))
    f.look_right()
    f.ly = round(2 * V.S)
    f.ar = [11.5, 5.5 + (1 - h) * 1.8, 0, 0]
    f.mid.append(lambda: cells(BALL, 12.4, 9.4 - h * 3.2, g=small(0.55)))


def rope(f):          # 绳子转到脚底下的时候正好跳起来
    a = (f.t % 1.1) / 1.1 * 2 * math.pi
    f.up(max(0.0, math.cos(a)) ** 2 * 1.5)
    f.al, f.ar = [0.5, 7, 0, 0], [11.5, 7, 0, 0]

    def draw():
        mid = 4.5 + 7 * math.cos(a)
        for i in range(29):
            u = i / 28
            rect(1.5 + u * 11, 7.5 + (mid - 7.5) * (1 - (2 * u - 1) ** 2), 0.6, 0.6, C["R"], dy=f.dy)
    f.mid.append(draw)


def kite(f):
    f.look_right()
    f.look_up()
    f.ar = [11.4, 3.6 + math.sin(f.t * 2.1) * 0.35, 0, 0]

    def draw():
        x, y, hy = 14.6 + math.sin(f.t * 1.3) * 1.3, -5.6 + math.sin(f.t * 2.1) * 0.6, f.ar[1] + 0.2
        for i in range(1, 20):          # 线
            u = i / 20
            rect(12.6 + (x + 2.1 - 12.6) * u, hy + (y + 3.6 - hy) * u + 4 * u * (1 - u), 0.22, 0.22, C["g"])
        hc(KITE, x, y, u=0.6)
        for i in range(1, 5):          # 尾巴
            rect(x + 1.85 + math.sin(f.t * 5 + i * 0.9) * 0.3 * i, y + 5.3 + i * 0.6, 0.5, 0.5, C["B"] if i % 2 else C["H"])
    f.mid.append(draw)


def strawberry(f):          # 举着看 → 啃三口 → 剩下的尖尖举出去，留给你
    k = progress(f, 9)
    n = 0 if k < 0.16 else 1 if k < 0.36 else 2 if k < 0.56 else 3 if k < 0.74 else 4
    chew = 1 <= n <= 3 and (k - (0.16, 0.36, 0.56)[n - 1]) / (0.2, 0.2, 0.18)[n - 1] >= 0.4
    if chew or n == 4:
        f.eyes = "smile"
    if n in (0, 4):
        f.look_right()
    if chew:
        f.mouth = [(6.5, 7.4, 1, 0.3 + 0.35 * (int(f.t * 6) % 2), "K")]
        f.ar = [10.6, 5.6, 0, 0]
    elif n == 0:
        f.ar = [11, 3.4, 0, 0]
    elif n == 4:
        f.ar = [12.2, 3.6 + math.sin(f.t * 4) * 0.15, 0, 0]
    else:
        f.ar = [9.6, 7.5, 0, 0]

    def draw():
        if 1 <= n <= 3 and not chew:          # 咬的那一下送到嘴边
            hc(BERRY[n], 6.3, 7.0, dy=f.dy)
        else:
            hc(BERRY[n], f.ar[0] - 0.5, f.ar[1] - len(BERRY[n]) * 0.5 + 0.3, dy=f.dy)
        if n == 4:
            cells(HEART, f.ar[0] + 0.1, f.ar[1] - 3.6 - abs(math.sin(f.t * 3)) * 0.4, dy=f.dy, g=small(0.6))
    f.front.append(draw)


def telescope(f):          # 先看右边、再看左边，找到了放下来指着左上角那颗星
    k = progress(f, 10)
    n = 0 if k < 0.3 else 1 if k < 0.6 else 2
    f.lx = round(2 * V.S) * (1 if n == 0 else -1)
    if n == 2:
        f.look_up()
        f.eyes, f.al = "smile", [1, 3, 0, 0]
    elif n == 0:
        f.al, f.ar = [7.4, 6.3, 0, 0], [10.6, 6.1, 0, 0]
    else:
        f.al, f.ar = [1.4, 6.1, 0, 0], [4.6, 6.3, 0, 0]

    def draw():
        if n == 2:
            hc(BIG_STAR[int(f.t * 3) % 2], -3.2, -3.8, u=0.4)
            for i, (x, y) in enumerate(((-4.6, -0.6), (0.9, -4.4))):
                if (f.t / 1.2 + i * 0.5) % 1 < 0.6:
                    spark(x, y, max(2, f.G // 3))
        else:
            bob = round(math.sin(f.t * 1.5) * 0.3 * f.G)
            hc(SCOPE if n == 0 else flip(SCOPE), 8.7 if n == 0 else 1.3, 4.9, dy=f.dy + bob)
    f.front.append(draw)


def knit(f):          # 低头一针一针织，围巾在地上越拖越长；织好了举过头顶
    k = progress(f, 16)
    done = k >= 0.86
    if done:
        f.eyes = "smile"
        f.al, f.ar = [1, 2.6, 0, 0], [11, 2.6, 0, 0]
    else:
        f.ly = round(2 * V.S)
        f.al, f.ar = [3.6, 8.0 + math.sin(f.t * 6) * 0.2, 0, 0], [8.4, 8.0 - math.sin(f.t * 6) * 0.2, 0, 0]

    def finished():
        rect(0.6, 1.5, 12.8, 1.0, C["R"], dy=f.dy)
        for x in (2.2, 5.0, 7.8, 10.6):
            rect(x, 1.5, 0.4, 1.0, C["q"], dy=f.dy)
        for x in (0.6, 12.4):
            rect(x, 2.5, 1.0, 1.3, C["R"], dy=f.dy)
            for j in range(3):
                rect(x + j * 0.4, 3.8, 0.2, 0.4, C["R"], dy=f.dy)
        cells(HEART, 6, -1.8 - abs(math.sin(f.t * 3)) * 0.4, dy=f.dy, g=small(0.6))

    def knitting():
        R, w = C["R"], math.sin(f.t * 6) * 0.2
        rect(6.2, 8.6, 1.6, 2.6, R)
        rect(6.2, 9.5, 1.6, 0.35, C["q"])
        for i in range(8):          # 两根针交叉着
            u = i / 7
            rect(5.2 + 2.6 * u, 8.9 + w - 1.3 * u, 0.3, 0.3, C["D"], dy=f.dy)
            rect(8.5 - 2.6 * u, 8.9 - w - 1.3 * u, 0.3, 0.3, C["D"], dy=f.dy)
        rect(7.7, 7.4 + w, 0.5, 0.5, C["Y"], dy=f.dy)
        rect(5.8, 7.4 - w, 0.5, 0.5, C["Y"], dy=f.dy)
        n = int((0.8 + k / 0.86 * 8) / 0.4)
        for i in range(n):
            rect(6.2 - (i + 1) * 0.4, 10.4, 0.4, 0.8, C["q"] if i % 4 == 3 else R)
        for j in range(3):
            rect(5.85 - n * 0.4, 10.4 + j * 0.3, 0.35, 0.2, R)
        hc([".RR.", "RqRR", "RRqR", ".RR."], 12.4, 9.4, u=0.45)          # 毛线团，牵着一根线
        for i in range(1, 6):
            u = i / 6
            rect(12.4 - 2.6 * u, 10.2 - 1.6 * u + 2 * u * (1 - u), 0.2, 0.2, R)
    f.front.append(finished if done else knitting)


def cocoa(f):          # 吹一吹 → 举起来喝一口 → 放下来眯着眼
    k = progress(f, 8)
    n = 0 if k < 0.45 else 1 if k < 0.7 else 2
    y = 6.6 if n == 1 else 7.9
    if n == 0:
        f.ly, f.mouth = round(2 * V.S), [(6.7, 7.25, 0.6, 0.6, "K")]
    else:
        f.eyes = "smile"
    f.al, f.ar = [3.2, y + 0.3, 0, 0], [8.8, y + 0.3, 0, 0]

    def draw():
        rect(4.8, y - 0.2, 4.4, 2.6, C["y"], dy=f.dy)
        rect(5.0, y, 4, 2.2, C["c"], dy=f.dy)
        rect(5.0, y, 4, 0.35, C["d"], dy=f.dy)
        hc(HEART, 6.25, y + 0.6, dy=f.dy)
        if n == 1:
            return
        rect(5.3, y + 0.05, 3.4, 0.25, C["n"], dy=f.dy)
        for i in range(3):          # 热气，吹的时候歪到一边
            q = (f.t / 1.8 + i / 3) % 1
            rect(5.9 + i * 0.9 + math.sin(q * 6 + i) * 0.25 + (q * 1.3 if n == 0 else 0), y - 0.7 - q * 2.2, 0.5, 0.5, C["W"], dy=f.dy)
    f.front.append(draw)


def paper_plane(f):          # 举着 → 扔出去绕一大圈自己飞回来 → 接住
    k = progress(f, 7)
    n = 0 if k < 0.14 else 1 if k < 0.8 else 2
    a = -0.4 + (k - 0.14) / 0.66 * 2 * math.pi
    x, y = 5.0 + 7.5 * math.cos(a), -2.2 - 2.8 * math.sin(a)
    f.look_up()
    if n == 1:
        f.lx = round(max(-1, min(1, (x - 6) / 3)) * 2 * V.S)
        f.ar = [11, 4.2, 0, 0]
    else:
        f.look_right()
        f.ar = [11.2, 3, 0, 0]
        if n == 2:
            f.eyes = "smile"

    def draw():
        if n == 1:
            for i in range(1, 4):
                rect(7.0 + 7.5 * math.cos(a - i * 0.22), -0.9 - 2.8 * math.sin(a - i * 0.22), 0.35, 0.35, C["B"])
            hc(flip(PLANE) if math.sin(a) > 0 else PLANE, x, y)
        else:
            hc(PLANE, f.ar[0] - 1.0, f.ar[1] - 3.1, dy=f.dy)
            if n == 2:
                cells(HEART, 13.6, -2.2, g=small(0.6))
    f.mid.append(draw)


IDLE = {fn.__name__: fn for fn in (wave, float_hearts, hop, flower, hold_heart, stars, yawn, hum, bubbles, butterfly, bounce_ball, rope,
                                   kite, strawberry, telescope, knit, cocoa, paper_plane)}
LONG = {"strawberry": 18, "telescope": 20, "knit": 16, "cocoa": 16, "paper_plane": 21}          # 从头演到尾的那几样演多少秒（正好演完整轮）


LIVELY = {"hop", "bubbles", "butterfly", "bounce_ball", "rope", "kite", "paper_plane", "outfit"}          # 动得快的那几样


def pace(m, hearts):          # 隔多少毫秒画下一帧。画得越密越费电，所以只在真动得快的时候画密
    if m in ("drag", "fetch", "sing", "dance") or hearts or any(st[k] for k in ("jump", "purr", "hug", "shy", "wx_show", "eat")):
        return 14
    if m == "walk" or st["friend"] or m == "idle" and st["pose"] in LIVELY or st["snack"] and st["snack"].get("fly") is not None:
        return 28
    return 125 if m == "sleep" else 80


def next_pose(has_act):          # 下一个小动作；穿着有小动作的衣服，三成机会演那件衣服的
    if has_act and st["pose"] != "outfit" and random.random() < 0.3:
        return "outfit", random.uniform(8, 14)
    p = random.choice([p for p in IDLE if p != st["pose"]])
    return p, LONG.get(p, random.uniform(12, 28))


# ---------------------------------------------------------------- 干活（后台任务）
def keyboard(f):
    f.al = [1, 7, 0, round(abs(math.sin(f.t * 10.5)) * 0.5 * f.G)]
    f.ar = [11, 7, 0, round(abs(math.cos(f.t * 10.5)) * 0.5 * f.G)]

    def draw():
        cells([".GGGGGGGGGG.", ".GgGgGgGgGg."], 1, 9)
        i = int(f.t / 0.09) % 6
        rect((3, 9, 5, 11, 7, 3)[i], 10 - (i % 2), 1, 1, C["W"])          # 按到的键亮一下
    f.front.append(draw)


def surf(f):          # 边敲边看头上转着的小地球
    keyboard(f)
    f.look_right()
    f.look_up()
    globe = [".BB.", "BEBB", "BBEB", ".BB."] if int(f.t / 0.4) % 2 else [".BB.", "BBEB", "EBBB", ".BB."]
    f.front.append(lambda: cells(globe, 10, -2, dy=-round(abs(math.sin(f.t * 2)) * 0.4 * f.G)))


def read(f):
    f.al, f.ar = [1, 7, 0, 0], [11, 7, 0, 0]
    f.lx, f.ly = round(math.sin(f.t * math.pi) * 0.5 * f.G), round(3 * V.S)

    def draw():
        cells(["WWWWllWWWW", "WWWWllWWWW", "llllllllll"], 2, 7, dy=f.dy)
        for i, (x, y) in enumerate(((3, 7.25), (8, 7.25), (3, 8.25), (8, 8.25))):
            if int(f.t / 0.5) % 4 != i:
                rect(x, y, 3, 0.35, C["w"], dy=f.dy)
    f.front.append(draw)


def write(f):
    f.al, f.ar, f.ly = [1, 8, 0, 0], [11, 8, 0, 0], round(3 * V.S)

    def draw():
        cells(["cccccccccc", "cccccccccc", "dddddddddd"], 2, 9)
        k = (f.t % 1.8) / 1.8
        a, b = min(1, k / 0.45), min(1, max(0, (k - 0.5) / 0.4))
        rect(3, 9.5, 7 * a, 0.35, C["P"])
        rect(3, 10.5, 7 * b, 0.35, C["P"])
        x, y = (3 + 7 * a, 0) if k < 0.5 else (3 + 7 * b, 1)          # 铅笔跟着字走
        rect(x - 0.5, 5.6 + y, 1, 1, C["H"])
        rect(x - 0.5, 6.6 + y, 1, 2, C["Y"])
        rect(x - 0.25, 8.6 + y, 0.5, 0.9, C["K"])
    f.front.append(draw)


def search(f):          # 举着放大镜左右找
    k = (1 - math.cos(f.t / 2.2 * 2 * math.pi)) / 2
    ax, ay = -round(k * 2.5 * f.G), round(k * 0.5 * f.G)
    f.lx, f.ar = -round(k * 3 * V.S), [11, 6, ax, ay]

    def draw():
        cells([".gg.", "gbbg", "gbbg", ".gg."], 10, 1, dx=ax, dy=ay + f.dy)
        rect(11, 5, 1, 1, C["y"], dx=ax, dy=ay + f.dy)
    f.front.append(draw)


def call(f):          # 派小帮手：举手放纸飞机
    f.ar = [11, 4, 0, -round(abs(math.sin(f.t * 4.2)) * 0.4 * f.G)]
    f.look_right()
    f.ly = -round(V.S)

    def draw():
        for i in range(2):
            k = (f.t / 1.5 + i * 0.5) % 1
            if k < 0.8:
                cells(["bbB.", ".BbB"], 10 + k * 5, 2 - k * 4.5)
    f.front.append(draw)


WORK = {"type": keyboard, "web": surf, "read": read, "write": write, "look": search, "call": call}


# ---------------------------------------------------------------- 唱歌、跳舞
def beat(f):
    return (f.now - st["show"]["t0"]) / st["show"]["beat"]


def sing(f):
    b = beat(f)
    V.OX += round(math.sin(b * math.pi / 2) * 0.35 * f.G)
    f.happy, f.eyes = True, "smile"
    f.al, f.ar = [1, 6.5 - abs(math.sin(b * math.pi / 2)) * 1.5, 0, 0], [8.8, 7.4, 0, 0]
    f.mouth = [(6.3, 7.2, 1.4, 1.2, "K"), (6.55, 7.9, 0.9, 0.5, "H")] if b % 1 < 0.6 else [(6.5, 7.5, 1, 0.4, "K")]

    def draw():          # 话筒
        cells(["gGg", "GgG", "gGg"], 9.0, 5.6, dy=f.dy, g=small(0.6))
        rect(9.35, 7.4, 0.5, 0.8, C["K"], dy=f.dy)
        notes(f, st["show"]["t0"], 2.4)
    f.mid.append(draw)


def dance(f):          # 跟着拍子蹦，两只手轮着举；每四小节最后两拍举双手大跳
    b = beat(f)
    big, k = b % 16 >= 14, int(b) % 2
    V.OX += round(math.sin(b * math.pi / 2) * 0.7 * f.G)
    f.dy = 0
    f.up(abs(math.sin(b * math.pi / (2 if big else 1))) * (1.8 if big else 0.8))
    f.lift, f.happy, f.eyes = [k, 1 - k, k, 1 - k], True, "smile"
    f.mouth = [(6.5, 7.5, 1, 0.4, "K")]
    if big:
        f.al, f.ar = [1, 2.5, 0, 0], [11, 2.5, 0, 0]
    else:
        f.al, f.ar = [1, 3 if k else 7, 0, 0], [11, 7 if k else 3, 0, 0]

    def draw():          # 舞台小灯，每拍换一批
        for i, (x, y) in enumerate(((-2.5, 1), (14.5, 0), (-1.5, 6), (15, 6.5), (6, -2.5), (-2.8, 9.5), (15.5, 10))):
            if (i + int(b)) % 3:
                spark(x, y, max(2, f.G // 2), (C["H"], C["B"], C["Y"], C["E"])[(i + int(b)) % 4])
    f.mid.append(draw)


# ---------------------------------------------------------------- 跟你玩的时候
def drag(f):
    k = int(f.t * 5) % 2
    f.dy, f.happy, f.lift = 0, True, [k, 1 - k, k, 1 - k]
    if st["up"]:          # 举高高：眯着眼笑，两只手张开
        f.eyes = "smile"
        f.al = [0.9, 1.9, 0, round(math.sin(f.t * 9) * 0.1 * f.G)]
        f.ar = [11.1, 1.9, 0, round(math.sin(f.t * 9 + 1) * 0.1 * f.G)]
    else:
        f.eyes = "wide"
        f.al, f.ar = [1, 4, 0, 0], [11, 4, 0, 0]


def hug(f):
    V.OX += round(math.sin(f.t * 6) * 0.14 * f.G)
    f.eyes, f.al, f.ar = "smile", [0.7, 5.0, 0, 0], [11.3, 5.0, 0, 0]


def shy(f):          # 捂着脸扭来扭去；快结束的时候放下一只手，从手边偷看
    V.OX += round(math.sin(f.t * 13) * 0.12 * f.G)
    f.mouth = [(6.5, 7.6, 1, 0.3, "K")]
    f.al, f.ar = [3.5, 5.0, 0, 0], ([11, 6, 0, 0] if st["shy"] < 1.3 else [8.5, 5.0, 0, 0])

    def draw():
        rect(3, 7.1, 2.2, 0.8, C["P"], dy=f.dy)
        rect(8.8, 7.1, 2.2, 0.8, C["P"], dy=f.dy)
        for i in range(3):          # 头顶冒热气
            k = (f.t * 0.9 + i / 3) % 1
            rect(4.5 + i * 2.2 + math.sin(k * 6 + i) * 0.3, 2.2 - k * 2.6, 0.7, 0.7, C["l"], dy=f.dy)
        if not f.sleeves:
            for a in (f.al, f.ar):          # 捂着脸的手描一圈深边，不然跟脸一个颜色看不出来
                if a[1] < 5.5:
                    rect(a[0], a[1], 2, 2, C["o"], dy=f.dy)
                    rect(a[0] + 0.25, a[1] + 0.25, 1.5, 1.5, C["O"], dy=f.dy)
    f.front.append(draw)


def fetch(f, in_mouth):          # in_mouth：叼在嘴里，不然抱在怀里
    s, f.happy = st["fetch"]["stage"], True
    f.lx = st["fetch"]["look"] * round(2 * V.S)
    if s in ("run", "back"):
        k = int(f.t * 10) % 2
        f.lift = [k, 1 - k, 1 - k, k]
        f.up(abs(math.sin(f.t * 14)) * 0.3)
    elif s == "pick":
        f.lift = [1, 1, 1, 1]
        f.up(-0.5)
    elif s == "fly":
        f.ar = [11, 3, 0, 0]
    if s == "back":
        f.carrying = True
        if not in_mouth:
            f.al, f.ar = [4.0, 7.6, 0, 0], [8.0, 7.6, 0, 0]
        f.front.append(lambda: cells(BALL, 5.9, 7.0 if in_mouth else 7.3, dy=f.dy, g=small(0.55)))
