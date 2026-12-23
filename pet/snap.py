# 给它拍照：窗口放在屏幕外面也拍得到，不挡你干活。只用系统自带的东西，存成 PNG。
import ctypes, struct, zlib
from ctypes import wintypes


class Img:          # rows：一行一条 bytes，一个像素三个字节（红绿蓝）
    def __init__(self, w, h, rows):
        self.w, self.h, self.rows = w, h, rows

    def crop(self, x0, y0, x1, y1):
        return Img(x1 - x0, y1 - y0, [r[x0 * 3:x1 * 3] for r in self.rows[y0:y1]])

    def box(self, bg):          # 跟底色不一样的那一块：(左, 上, 右, 下)；全是底色返回 None
        blank, x0, x1, ys = bg * self.w, self.w, 0, []
        for y, r in enumerate(self.rows):
            if r != blank:
                ys.append(y)
                a = next(i for i in range(self.w) if r[i * 3:i * 3 + 3] != bg)
                b = next(i for i in range(self.w, 0, -1) if r[i * 3 - 3:i * 3] != bg)
                x0, x1 = min(x0, a), max(x1, b)
        return (x0, ys[0], x1, ys[-1] + 1) if ys else None

    def save(self, path):
        def part(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
        head = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        raw = b"".join(b"\0" + r for r in self.rows)
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", zlib.compress(raw, 9)) + part(b"IEND", b""))


def rgb(color):          # "#eef1f6" → 三个字节
    return bytes.fromhex(color.lstrip("#"))


def sheet(imgs, cols):          # 一样大的几张拼成一大张
    w, h = imgs[0].w, imgs[0].h
    rows = []
    for i in range(0, len(imgs), cols):
        line = imgs[i:i + cols]
        for y in range(h):
            rows.append(b"".join(im.rows[y] for im in line) + line[-1].rows[0][:3] * (w * (cols - len(line))))
    return Img(w * cols, len(rows), rows)


def grab(hwnd):
    u, g, H = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), wintypes.HANDLE
    for fn, res, args in ((u.GetDC, H, [H]), (u.ReleaseDC, ctypes.c_int, [H, H]), (u.PrintWindow, wintypes.BOOL, [H, H, ctypes.c_uint]),
                          (g.CreateCompatibleDC, H, [H]), (g.CreateCompatibleBitmap, H, [H, ctypes.c_int, ctypes.c_int]), (g.SelectObject, H, [H, H]),
                          (g.DeleteObject, wintypes.BOOL, [H]), (g.DeleteDC, wintypes.BOOL, [H]),
                          (g.GetDIBits, ctypes.c_int, [H, H, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint])):
        fn.restype, fn.argtypes = res, args
    r = wintypes.RECT()
    u.GetWindowRect(H(hwnd), ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    dc = u.GetDC(None)
    mem, bmp = g.CreateCompatibleDC(dc), g.CreateCompatibleBitmap(dc, w, h)
    old = g.SelectObject(mem, bmp)
    u.PrintWindow(hwnd, mem, 2)
    g.SelectObject(mem, old)
    info = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    g.GetDIBits(mem, bmp, 0, h, buf, info, 0)
    g.DeleteObject(bmp)
    g.DeleteDC(mem)
    u.ReleaseDC(None, dc)
    px, out = buf.raw, bytearray(w * h * 3)
    out[0::3], out[1::3], out[2::3] = px[2::4], px[1::4], px[0::4]
    return Img(w, h, [bytes(out[y * w * 3:(y + 1) * w * 3]) for y in range(h)])
