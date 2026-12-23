# 说话的泡泡、冒出来的小爱心。
import random

from .canvas import C, HEART, V, cv
from .state import book, cfg, st

try:          # 装了 Pillow 的话，泡泡里的字画成小图，彩色表情也显示得出来；没装就用 Tk 写字，别的都一样
    from . import bubble
except Exception:
    bubble = None

hearts = []


def fill(s, **kw):
    s = str(s).replace("{you}", str(cfg["call"])).replace("{hearts}", str(book["hearts"]))
    for k, v in kw.items():
        s = s.replace("{%s}" % k, str(v))
    return s


def wrap(s, n=15):          # 中文不会自己换行：每 n 个字断一行，最多三行
    s = " ".join(str(s).split())
    rows = [s[i:i + n] for i in range(0, len(s), n)]
    if len(rows) > 3:
        rows = rows[:2] + [rows[2][:n - 1] + "…"]
    return "\n".join(rows)


def say(s, sec=3.0, **kw):          # s 可以是一句，也可以是一袋里随便挑一句
    if isinstance(s, (list, tuple)):
        s = random.choice(s)
    st["bubble"], st["bub_t"] = wrap(fill(s, **kw)), sec


def say_rows(rows, sec):          # 排好行的几句，不再断
    st["bubble"], st["bub_t"] = "\n".join(fill(r) for r in rows), sec


def pop_hearts(n):
    for _ in range(n):
        hearts.append({"x": V.WW / 2 + random.uniform(-4, 3) * V.G, "y": V.OY + random.uniform(1, 4) * V.G,
                       "vx": random.uniform(-1.6, 1.6) * V.S, "vy": random.uniform(-4.5, -2.5) * V.S,
                       "g": random.uniform(0.35, 0.6) * V.G, "c": random.choice(["#ff7fa8", "#ff5f93", "#ffb3cc", "#e58aa8"]), "life": 1.5})


def hearts_step(dt):
    for h in hearts[:]:
        h["x"] += h["vx"] * dt * 30
        h["y"] += h["vy"] * dt * 30
        h["vy"] += 0.1 * V.S * dt * 30
        h["life"] -= dt
        if h["life"] < 0.5:
            h["g"] *= 0.9
        if h["life"] <= 0:
            hearts.remove(h)


def draw_hearts():
    for h in hearts:
        g = max(2, round(h["g"]))
        for y, r in enumerate(HEART):
            for x, ch in enumerate(r):
                if ch == "H":
                    cv.box(h["x"] + x * g, h["y"] + y * g, h["x"] + x * g + g, h["y"] + y * g + g, h["c"])


def draw_bubble(lift):          # lift：举高高的时候泡泡往上让几格
    if st["bub_t"] <= 0 and not st["alarm"]:
        return
    G, px = V.G, max(14, round(1.7 * V.G))
    cx, by = V.WW // 2, V.OY - 3.9 * G - round(lift * G)
    tid = None
    if bubble:
        try:
            tid = cv.put("image", (cx, by), {"image": bubble.image(st["bubble"], px, C["n"]), "anchor": "s"})
        except Exception:
            tid = None
    if tid is None:
        tid = cv.text(cx, by, st["bubble"], ("Microsoft YaHei UI", -px, "bold"), C["n"], anchor="s")
    x0, y0, x1, y1 = cv.c.bbox(tid)
    left = st["px"] - V.WW / 2          # 站在屏幕边上时泡泡往里挪，别被屏幕切掉
    half = (x1 - x0) / 2 + 1.5 * G
    shift = max(0, half + 4 - (cx + left)) - max(0, cx + left + half + 4 - V.SW)
    if shift:
        cv.move(tid, shift, 0)
        x0, x1 = x0 + shift, x1 + shift
    b, edge, white = max(2, round(2.5 * V.S)), C["P"], C["W"]
    ty = y1 + 0.7 * G
    cv.box(x0 - 1.2 * G - b, y0 - 0.7 * G - b, x1 + 1.2 * G + b, ty + b, edge)
    cv.box(x0 - 1.2 * G, y0 - 0.7 * G, x1 + 1.2 * G, ty, white)
    cv.box(cx - G * 0.6 - b, ty, cx + G * 0.6 + b, ty + G * 0.6 + b, edge)
    cv.box(cx - G * 0.6, ty - b, cx + G * 0.6, ty + G * 0.6, white)
    cv.box(cx - G * 0.25 - b, ty + G * 0.6, cx + G * 0.25 + b, ty + G * 1.1 + b, edge)
    cv.box(cx - G * 0.25, ty + G * 0.6 - b, cx + G * 0.25, ty + G * 1.1, white)
    cv.c.tag_raise(tid)
