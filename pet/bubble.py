# 把泡泡里的字画成一张小图。要装 Pillow；没装的话 talk.py 会退回 Tk 写字。
# 为什么不直接写字：微软雅黑里没有表情，Tk 也画不出彩色的字。这里一个字一个字挑真有它的字体。
import os

from PIL import Image, ImageDraw, ImageFont, ImageTk

_fonts, _has, _done = {}, {}, {}


def font(name, px):
    if (name, px) not in _fonts:
        _fonts[name, px] = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name), px)
    return _fonts[name, px]


def has(f, ch):          # 没有的字画出来跟空字一样，是个方框
    if (id(f), ch) not in _has:
        a, b = f.getmask(ch), f.getmask("\ue000")
        _has[id(f), ch] = a.size != b.size or bytes(a) != bytes(b)
    return _has[id(f), ch]


def pick(ch, f):          # t 雅黑、e 彩色表情、s 符号（♡ ♪ 这种）
    o = ord(ch)
    if o in (0xFE0F, 0x200D, 0x20E3):
        return "e"
    if (o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF) and has(f["e"], ch):
        return "e"
    return "t" if has(f["t"], ch) or not has(f["s"], ch) else "s"


def split(line, f):          # 一行切成「同一种字体」的一段段
    out = []
    for ch in line:
        k = pick(ch, f)
        if out and out[-1][0] == k:
            out[-1][1] += ch
        else:
            out.append([k, ch])
    return out


def image(text, px, color):
    key = (text, px, color)
    if key not in _done:
        f = {"t": font("msyhbd.ttc", px), "e": font("seguiemj.ttf", px), "s": font("seguisym.ttf", px)}
        asc, desc = f["t"].getmetrics()
        lh = asc + desc + max(2, px // 6)
        rows = [split(r, f) for r in text.split("\n")]
        ws = [sum(f[k].getlength(s) for k, s in r) for r in rows]
        w, h = int(max(ws)) + 4, lh * len(rows) + 2
        im = Image.new("RGB", (w, h), "#ffffff")
        d = ImageDraw.Draw(im)
        for i, r in enumerate(rows):
            x = (w - ws[i]) / 2
            for k, s in r:
                d.text((x, i * lh + asc), s, font=f[k], fill=color, anchor="ls", embedded_color=k == "e")
                x += f[k].getlength(s)
        if len(_done) > 40:
            _done.clear()
        _done[key] = ImageTk.PhotoImage(im)
    return _done[key]
