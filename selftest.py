# 自测：放一只替身在屏幕外面（不出声、不联网、不动你的数据），把每样演一遍、各拍一张。
#   python selftest.py 存图的文件夹            全部
#   python selftest.py 存图的文件夹 衣服 天气    只演名字里带这几个词的
import contextlib, json, os, sys, tempfile, time

if __name__ == "__main__" and len(sys.argv) < 2:
    raise SystemExit("用法：python selftest.py 存图的文件夹 [只演哪些]")
os.environ["PET_TEST"] = "1"
os.environ["PET_DATA"] = tempfile.mkdtemp(prefix="pet_test_")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(os.environ["PET_DATA"], "position.json"), "w", encoding="utf-8") as _f:
    json.dump({"x": 900, "y": 700, "g": 9}, _f)

from pet import app, boot, canvas, menu, outfits, play, poses, reminders, snap
from pet.canvas import V
from pet.state import book, cfg, live, st
from pet.talk import hearts, say

checks = []


def check(name, ok):
    checks.append((name, bool(ok)))


def reset(wear="", **kw):
    book.update(wear=wear)
    live.update(mode="", act="type", agent=0, gemini=0, codex=0, gear=0)
    st.update(px=900.0, home=900.0, pose="", pose_t=999, pin=None, bub_t=0.0, jump=0.0, walk=0.0, sleep=False, drag=None, dragged=False, hug=False, up=False,
              purr=0.0, shy=0.0, shy_cd=0.0, rubs=[], eat=0.0, snack=None, fetch=None, show=None, offer=None, friend=None, wx_show=0.0, wx_next=None,
              alarm=None, bye=0.0, bye_ask=0.0, rub_cd=0.0, look=0, still=0.0)
    hearts.clear()
    st.update(**kw)


class Mouse:          # 假的鼠标：gx、gy 是它身上第几格，dy 是拖了多少像素
    def __init__(self, gx=7, gy=6, dx=0, dy=0):
        self.x, self.y = round(V.OX + gx * V.G), round(V.OY + gy * V.G)
        self.x_root, self.y_root = 900 + self.x + dx, 500 + self.y + dy


def click(gx=7, gy=6):
    play.on_down(Mouse(gx, gy))
    play.on_up(Mouse(gx, gy))


def do_click():
    reset()
    click()
    check("点一下会说话、会蹦", st["bub_t"] > 0 and st["jump"] > 0)


def do_drag():
    reset(py=700.0)
    play.on_down(Mouse())
    play.on_move(Mouse(dy=-90))
    check("拖一下就拎起来，不算举高高", st["dragged"] and not st["up"])


def do_lift():
    reset(py=700.0)
    play.on_down(Mouse())
    for d in (-60, -90, -60, -90, -60, -90, -60):
        play.on_move(Mouse(dy=d))
    check("上下颠才算举高高", st["up"])


def do_drop():
    play.on_up(Mouse(dy=-60))
    check("松手落回去", st["drag"] is None and not st["up"])


def do_hug():
    reset()
    play.on_down(Mouse())
    st["down_t"] -= 1


def do_rub():
    reset()
    for i in range(40):
        play.on_hover(Mouse(7 + (i % 2) * 3))
    check("蹭一蹭会眯眼", st["purr"] > 0)


def do_blush():
    reset()
    for _ in range(3):
        st.update(rub_cd=0.0, rub=0.0, rub_xy=None)
        do_rub_more()
    check("一口气摸三下会害羞", st["shy"] > 0)


def do_rub_more():
    for i in range(40):
        play.on_hover(Mouse(7 + (i % 2) * 3))


def do_snack():
    reset(snack={"kind": 1})
    click(17.3, 9.6)
    check("点零食就吃", st["snack"] and st["snack"].get("fly") is not None)


def do_helper():
    reset()
    live.update(agent=1)


def helper_click():
    x0, x1, y0, kind = st["minis"][0]
    e = Mouse()
    e.x, e.y = (x0 + x1) // 2, y0 + 20
    play.on_down(e)
    play.on_up(e)
    check("点小帮手它会说话", kind == "agent" and st["bub_t"] > 0)


def weather(kind, t=12, feel=None, day=True, wind=2):
    n = {"t": t, "feel": t if feel is None else feel, "kind": kind, "text": {"rain": "中雨", "snow": "小雪", "sun": "晴", "cloud": "阴", "fog": "雾", "storm": "雷阵雨"}[kind],
         "wind": wind, "gust": wind + 1, "day": day}
    d3 = {"kind": "rain", "text": "小雨", "hi": 6, "lo": 1, "pop": 80}
    reset(wx={"at": time.time(), "now": n, "days": [d3, d3, d3]})
    cfg["city"] = "测试"
    play.show_weather()


def friend_at(sec, lift=""):
    reset()
    play.start_friend(lift)
    st["friend"].update(t0=time.time() - sec, hat="bow")


def work(act):
    reset()
    live.update(mode="work", act=act)


def show(kind, sec):
    reset()
    play.start_show(kind)
    st["show"]["t0"] -= sec


def fetch(stage, wear=""):
    reset(wear)
    play.start_fetch()
    st["fetch"].update(stage=stage, bx=st["px"] + 9 * V.G, by=5.0, t=0.0, tx=st["px"] + 60 * V.G, home=st["px"] - 60 * V.G)
    if stage == "fly":
        st["fetch"]["t"] = 0.1


class FakeRegistry:          # 开机自启那一项只在这个假的里面写，不碰你电脑上真的
    HKEY_CURRENT_USER = KEY_SET_VALUE = REG_SZ = 0
    kept = {}
    OpenKey = CreateKey = staticmethod(lambda *a: contextlib.nullcontext())

    def QueryValueEx(self, k, name):
        if name not in self.kept:
            raise FileNotFoundError
        return self.kept[name], 1

    def SetValueEx(self, k, name, _, kind, value):
        self.kept[name] = value

    def DeleteValue(self, k, name):
        if self.kept.pop(name, None) is None:
            raise FileNotFoundError


def items(m, path=()):          # 菜单里每一个点得动的：[(一层层的位置, 名字)]
    out = []
    for i in range(m.index("end") + 1):
        kind = m.type(i)
        if kind == "cascade":
            out += items(m.nametowidget(m.entrycget(i, "menu")), path + (i,))
        elif kind == "command" and m.entrycget(i, "state") != "disabled":
            out.append((path + (i,), m.entrycget(i, "label").strip()))
    return out


def press(at):          # 重新开一回菜单，点那一项；返回点了以后有没有动静
    m = top = menu.build()
    for i in at[:-1]:
        m = m.nametowidget(m.entrycget(i, "menu"))
    look = lambda: json.dumps([{k: v for k, v in st.items() if k != "minis"}, book, cfg, V.G, menu.asking(), FakeRegistry.kept], default=str)
    before = look()
    m.invoke(at[-1])
    happened = look() != before
    top.destroy()
    return happened


def right_click():          # 每一项真的点一次，在三种时候：刚来、爱心攒满、正在唱歌
    boot.winreg = FakeRegistry()
    keep = dict(cfg), dict(book), V.G, st["wx"]
    dead, n = [], 0
    for when in ("刚来", "攒满", "唱歌"):
        def ready():
            reset(wx=None)
            menu.close_all()
            book.update(hearts=0 if when == "刚来" else 999, said="" if when == "刚来" else "你好")
            if when == "攒满":
                st["wx"] = {"at": time.time(), "now": {"t": 9, "feel": 9, "kind": "sun", "text": "晴", "wind": 1, "gust": 1, "day": True}, "days": []}
            if when == "唱歌":
                play.start_show("sing")
        ready()
        m = menu.build()
        todo = items(m)
        m.destroy()
        for at, label in todo:
            ready()
            n += 1
            if not press(at):
                dead.append("%s：%s" % (when, label))
    check("右键菜单点了 %d 下，每一项都有动静%s" % (n, "，没动静的：" + "、".join(dead) if dead else ""), not dead)

    menu.close_all()          # 三个问话的小窗口：写上、按回车，看记住没有
    answers = []
    for label, words in ((menu.M["call"], ["船长"]), (menu.M["city"], ["北京"]), (menu.M["remind"], ["25", "喝水"])):
        m = menu.build()
        at = next(a for a, x in items(m) if x == label)
        m.destroy()
        press(at)
        for w in words:
            answers.append(menu.answer(w))
    left = [it["text"] for it in reminders.read_json(reminders.path(), [])]
    check("问话的小窗口写了就记住", all(answers) and cfg["call"] == "船长" and cfg["city"] == "北京" and left == ["喝水"])
    cfg.update(keep[0])
    book.update(keep[1])
    canvas.set_g(keep[2])
    reset(wx=keep[3])


def bye():
    reset()
    play.ask_bye()
    check("回窝先问一句", not st["bye"])


NAMES = {"wave": "挥手", "float_hearts": "飘爱心", "hop": "蹦蹦", "flower": "小花", "hold_heart": "抱爱心", "stars": "星星", "yawn": "哈欠", "hum": "哼歌", "bubbles": "吹泡泡",
         "butterfly": "蝴蝶", "bounce_ball": "拍球", "rope": "跳绳", "kite": "风筝", "strawberry": "草莓", "telescope": "望远镜", "knit": "织围巾", "cocoa": "热可可", "paper_plane": "纸飞机"}
PINS = {"strawberry": (0.05, 0.3, 0.9), "telescope": (0.1, 0.8), "knit": (0.5, 0.93), "cocoa": (0.2, 0.55), "paper_plane": (0.3, 0.9)}


def plan():
    out = [(do_click, "玩_点"), (do_rub, "玩_摸"), (do_blush, "玩_害羞"), (do_drag, "玩_拎起来"), (do_drop, "玩_放下"), (do_lift, "玩_举高高"), (do_drop, "玩_落地"),
           (do_hug, "玩_抱抱"), (lambda: play.on_up(Mouse()), "玩_抱完"), (do_snack, "玩_零食"), (lambda: reset(eat=9.0), "玩_吃")]
    out += [(lambda s=s: fetch(s), "玩_扔球_" + s) for s in ("fly", "back")] + [(lambda: fetch("back", "dog"), "玩_狗狗叼球")]
    out += [(lambda: show("sing", 3), "唱歌"), (lambda: show("dance", 7.2), "跳舞"), (lambda: reset(sleep=True), "打瞌睡"), (lambda: reset(walk=9.0), "走路")]
    for p in poses.IDLE:
        for i, k in enumerate(PINS.get(p, (None,))):
            out.append((lambda p=p, k=k: reset(pose=p, pin=k), "动作_%s%s" % (NAMES.get(p, p), i + 1 if p in PINS else "")))
    out += [(lambda a=a: work(a), "干活_" + a) for a in poses.WORK] + [(lambda: (reset(), live.update(mode="think")), "干活_think")]
    for k in outfits.WARD:
        out.append((lambda k=k: reset(k), "衣服_%s" % outfits.WARD[k]["NAME"]))
        if outfits.WARD[k].get("ACT"):
            out.append((lambda k=k: reset(k, pose="outfit"), "衣服_%s_小动作" % outfits.WARD[k]["NAME"]))
    for it in outfits.SHOP.items:
        k = it["id"]
        out += [(lambda k=k: reset(k), "自己画的_站着"), (lambda k=k: reset(k, pose="wave"), "自己画的_挥手"), (lambda k=k: reset(k, shy=3.0), "自己画的_害羞"), (lambda k=k: reset(k, pose="outfit"), "自己画的_小动作")]
    out += [(do_helper, "帮手_小作品"), (helper_click, "帮手_点一下"), (lambda: (reset(), live.update(gemini=1)), "帮手_双子座"), (lambda: (reset(), live.update(codex=1)), "帮手_Codex"),
            (lambda: (reset(), live.update(gear=3)), "帮手_小齿轮"), (lambda: (reset(), live.update(agent=2, gemini=1, codex=1, gear=5)), "帮手_都来了"),
            (lambda: (reset(), live.update(codex=3)), "帮手_三个Codex")]
    out += [(lambda: weather("rain"), "天气_雨"), (lambda: weather("snow", -3, -7), "天气_雪"), (lambda: weather("storm"), "天气_打雷"), (lambda: weather("cloud", wind=6), "天气_大风"),
            (lambda: weather("sun", 20), "天气_晴"), (lambda: weather("sun", 8, day=False), "天气_晴夜"), (lambda: weather("cloud"), "天气_阴"), (lambda: weather("fog", 2, -1), "天气_雾_冷")]
    out += [(lambda: friend_at(4.8), "小企鹅_贴贴"), (lambda: friend_at(7), "小企鹅_并排"), (lambda: friend_at(9.6, "me"), "小企鹅_举我"), (lambda: friend_at(9.6, "it"), "小企鹅_我举它"), (lambda: friend_at(17.3), "小企鹅_挥手")]
    out += [(lambda: reset(alarm={"when": "", "text": "该喝水啦"}, bubble="该喝水啦"), "提醒_响着"), (lambda: (click(), check("点一下提醒就收起来", not st["alarm"])), "提醒_看到了")]
    out += [(lambda: (reset(), say("一句很长很长的话，看看三行放不放得下，放不下的话最后那一行会用省略号收尾，不会顶出去", 9)), "长话"), (right_click, "右键"), (bye, "回窝_先问")]
    return out


def shoot(items, bgs=("#eef1f6",), wait=0.45):          # 把 [(怎么摆, 名字)] 一样样演、一样样拍；每种底色一轮。返回 [(名字, 底色, 图)]
    todo = [(fn, name, bg) for bg in bgs for fn, name in items]
    got, now = [], {"i": -1, "at": 0.0}

    def tick(t):
        if now["i"] >= 0:
            if t < now["at"]:
                return True
            canvas.root.update_idletasks()
            _, name, bg = todo[now["i"]]
            got.append((name, bg, snap.grab(canvas.handle())))
        now["i"] += 1
        if now["i"] >= len(todo):
            return False
        fn, name, bg = todo[now["i"]]
        canvas.canvas.config(bg=bg)
        fn()
        now["at"] = t + wait
        return True

    app.run(tick)
    return got


def together(got, cols, pad=10):          # 裁到有东西的那一块，拼成一张
    x0, y0, x1, y1 = 10 ** 6, 10 ** 6, 0, 0
    for _, bg, im in got:
        b = im.box(snap.rgb(bg))
        if b:
            x0, y0, x1, y1 = min(x0, b[0]), min(y0, b[1]), max(x1, b[2]), max(y1, b[3])
    w, h = got[0][2].w, got[0][2].h
    area = (max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad))
    return snap.sheet([im.crop(*area) for _, _, im in got], cols)


if __name__ == "__main__":
    folder, words = sys.argv[1], sys.argv[2:]
    os.makedirs(folder, exist_ok=True)
    got = shoot([x for x in plan() if not words or any(w in x[1] for w in words)])
    for i, (name, _, im) in enumerate(got):
        im.save(os.path.join(folder, "%03d_%s.png" % (i, name)))
    err = os.path.join(os.environ["PET_DATA"], "error.log")
    check("一路没有出错", not os.path.exists(err))
    for name, ok in checks:
        print("过" if ok else "没过", name)
    if os.path.exists(err):
        with open(err, encoding="utf-8") as f:
            print(f.read())
    print("拍了 %d 张，在 %s" % (len(got), os.path.abspath(folder)))
    sys.exit(0 if all(ok for _, ok in checks) else 1)
