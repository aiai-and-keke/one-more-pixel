"""加衣服的三条命令（细的在 加衣服.md）：
  python fitting.py new 雨靴 boots    在 wardrobe 里放一个 boots.py 的空样子
  python fitting.py boots            只演这一件，浅底、深底各拍一排，拼成 fitting/boots.png
  python fitting.py wear boots       桌面上那只重新出来，穿上这一件"""
import glob, math, os, random, re, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
HINT = {"SAY": "穿着这件的时候说的话，写四五句", "PUT_ON": "穿上那一下说的一句", "PURR": "被摸的时候说的，写两三句"}
TEMPLATE = '''# {name}：长什么样，写一句
KEY, NAME, NEED = "{key}", "{name}", 0          # NEED：攒够几颗爱心才能穿，0 是直接能穿
HAT = False          # 头顶有东西就写 True（它想事情时头顶那三个点会让开）
ACT = False          # 有自己的小动作就写 True：pose 里摆手脚表情，body 里 if d.act: 画多出来的东西
SAY = ["{SAY}"]
PUT_ON = "{PUT_ON}"
PURR = ["{PURR}"]

# 格子：身子是 x 3～11、y 3～9；眼睛在 x 4～5 和 9～10、y 5～7；两只手在 x 1～3 和 11～13、y 6～8；腿 y 9～11，脚底是 11。
#       头顶往上是负的（帽子一般从 y -2 画到 3）。右边 x 12～17 空着，可以放道具。
# 颜色：d.C["R"] 这样拿，每个字母是什么颜色在 pet/look.py 里。
# 画法：d.rect(x, y, 宽, 高, 颜色, dy=d.dy)                    一块；跟着呼吸一起一伏的都带 dy=d.dy，放在地上的不带
#       d.hc(["一行行字母", "点是空着"], x, y, dy=d.dy, u=0.5)   小格子拼的图，u 是一小格有多大
#       d.t 是一直往上走的秒数，会动的用 math.sin(d.t * 快慢)；d.happy 是正开心；d.mouth_busy 是嘴正忙着


def hat(d):          # 头上的
    pass


def body(d):          # 身上、身边的
    d.rect(3, 7.2, 1.5, 0.6, d.C["P"], dy=d.dy)          # 两团腮红
    d.rect(9.5, 7.2, 1.5, 0.6, d.C["P"], dy=d.dy)


# def back(d):          画在身子后面的（尾巴、披风、翅膀）
# def under(d):         画在身上、两只手底下的（围巾）
# def pose(d):          小动作的手脚表情，比如 d.ar = [11, 3, 0, 0]（右手举到第 11 列第 3 行）、d.eyes = "smile"、d.up(0.3)（抬起来 0.3 格）
'''


def find(name):          # 文件名、KEY、中文名都认
    names = []
    for f in sorted(glob.glob(os.path.join(ROOT, "wardrobe", "*.py"))):
        with open(f, encoding="utf-8") as fh:
            src = fh.read()
        m = re.search(r'KEY\s*,\s*NAME\s*,\s*NEED\s*=\s*"([^"]+)"\s*,\s*"([^"]+)"', src)
        base = os.path.splitext(os.path.basename(f))[0]
        names.append(base)
        if name == base or m and name in m.groups():
            return f, src
    raise SystemExit("wardrobe 里没有叫「%s」的。有这些：%s" % (name, "、".join(names)))


def check(f, src):          # 不开窗口先过一遍：写的对不对、画的时候会不会出错、有没有不认得的颜色字母
    from pet.look import C
    ns = {"math": math, "random": random, "HEART": ["H.H", "HHH", ".H."], "BIG_HEART": [".HH..HH.", "HHHHHHHH", ".HHHHHH.", "..HHHH..", "...HH..."]}
    exec(compile(src, f, "exec"), ns)
    bad, n = set(), [0]

    class Hand:
        m, G, eyes, lx, ly = "idle", 9, "open", 0, 0
        happy = petted = moving = carrying = shy = mouth_busy = False

        def __init__(self, t, act):
            self.t, self.act, self.dy, self.al, self.ar, self.C, self.lift = t, act, 0, [1, 6, 0, 0], [11, 6, 0, 0], C, [0] * 4

        def up(self, n): pass
        def look_up(self): pass
        def look_right(self): pass
        def palms(self): return [(1, 6, 0, 0), (11, 6, 0, 0)]
        def rect(self, x, y, w, h, color, dx=0, dy=0): n[0] += 1

        def hc(self, rows, x0, y0, dx=0, dy=0, u=0.5, g=None):
            n[0] += 1
            if len({len(r) for r in rows}) > 1:
                print("  提醒：这张小图每行不一样长，右边会缺一块：%s" % rows[0])
            bad.update(ch for r in rows for ch in r if ch != "." and ch not in C)
        cells = hc

    for act in (False, True):
        for t in (0.0, 0.7, 1.9, 3.3):
            for part in ("pose",) * act + ("back", "under", "hat", "body"):
                if part in ns:
                    ns[part](Hand(t, act))
    if bad:
        print("  提醒：这几个颜色字母不认得，那几格会空着：" + " ".join(sorted(bad)))
    if not n[0]:
        print("  提醒：里面什么都没画")
    for k, tip in HINT.items():
        v = ns.get(k)
        if not v or tip in v:
            print("  提醒：%s（%s）还没写" % (k, tip))
    return ns


def main(a):
    if len(a) == 3 and a[0] in ("new", "新"):
        if not re.fullmatch(r"[a-z][a-z0-9_]*", a[2]):
            raise SystemExit("英文名用小写字母，比如 boots")
        dst = os.path.join(ROOT, "wardrobe", a[2] + ".py")
        if os.path.exists(dst):
            raise SystemExit("已经有 wardrobe/%s.py 了" % a[2])
        text = TEMPLATE.replace("{name}", a[1]).replace("{key}", a[2])
        for k, tip in HINT.items():
            text = text.replace("{%s}" % k, tip)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(text)
        print("放好了：wardrobe/%s.py\n照里面的说明画，画完：python fitting.py %s" % (a[2], a[2]))
    elif len(a) == 2 and a[0] in ("wear", "穿"):
        ns = check(*find(a[1]))
        import petctl
        petctl.send("restart")
        time.sleep(4)
        petctl.send("wear", ns["KEY"])
        print("它在的话，几秒里就会穿着「%s」重新出来" % ns["NAME"])
    elif len(a) == 1:
        f, src = find(a[0])
        ns = check(f, src)
        import selftest
        from pet.state import data
        key = ns["KEY"]
        poses = [(lambda: selftest.reset(key), "站着"), (lambda: selftest.reset(key, pose="wave"), "挥手")]
        if ns.get("ACT"):
            poses += [(lambda: selftest.reset(key, pose="outfit"), "小动作")] + [(lambda: None, "小动作")] * 3
        got = selftest.shoot(poses, ("#eef1f6", "#262833"), wait=0.7)
        os.makedirs(os.path.join(ROOT, "fitting"), exist_ok=True)
        dst = os.path.join(ROOT, "fitting", key + ".png")
        selftest.together(got, len(poses)).save(dst)
        print("拍好了：%s（上排浅底、下排深底；从左到右：站着、挥手%s）" % (dst, "、小动作四帧" if ns.get("ACT") else ""))
        if os.path.exists(data("error.log")):
            with open(data("error.log"), encoding="utf-8") as fh:
                print("画的时候出错了：\n" + fh.read())
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
