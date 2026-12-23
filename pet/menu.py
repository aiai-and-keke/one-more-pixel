# 右键菜单，和几个问你话的小窗口。
import time, tkinter as tk

from . import boot, outfits, play, reminders
from . import lines as L
from .canvas import V, root
from .state import TEST, book, cfg, save_cfg, st
from .talk import say

M = L.MENU
FONT = ("Microsoft YaHei UI", 10)
_open = []


def close_all():
    for w in _open:
        w.destroy()
    _open.clear()


def answer(s):          # 自测用：替人在开着的小窗口里写上 s，点「好」
    for w in _open[-1:]:
        w.box.delete(0, "end")
        w.box.insert(0, s)
        w.ok()
        return True
    return False


def ask(title, text, value, done):          # 问一句话；点「好」或按回车就把写的递给 done
    close_all()
    w = tk.Toplevel(root)
    w.withdraw()          # 摆好了再露面
    _open.append(w)
    w.title(title)
    w.resizable(False, False)
    w.attributes("-topmost", not TEST)
    tk.Label(w, text=text, font=FONT, justify="left").pack(padx=18, pady=(14, 6), anchor="w")
    box = tk.Entry(w, font=("Microsoft YaHei UI", 11), width=30)
    box.insert(0, value)
    box.pack(padx=18)

    def close(e=None):
        if w in _open:
            _open.remove(w)
        w.destroy()

    def ok(e=None):
        s = box.get().strip()
        close()
        done(s)

    w.box, w.ok = box, ok
    row = tk.Frame(w)
    row.pack(padx=18, pady=12, anchor="e")
    tk.Button(row, text="好", font=FONT, width=8, command=ok).pack(side="left", padx=(0, 8))
    tk.Button(row, text="算了", font=FONT, width=8, command=close).pack(side="left")
    w.bind("<Return>", ok)
    w.bind("<Escape>", close)
    w.update_idletasks()
    if TEST:          # 自测的时候放到屏幕外面，也不抢键盘
        w.geometry("+-8000+500")
    else:
        w.geometry("+%d+%d" % ((V.SW - w.winfo_reqwidth()) // 2, V.SH // 3))
        box.focus_force()
    box.select_range(0, "end")
    w.deiconify()


def asking():          # 有小窗口开着：它先别抢到最前面去
    return bool(_open)


def set_call(s):
    if s:
        cfg["call"] = s[:12]
        save_cfg()
        say(L.CALLED)


def set_city(s):
    cfg["city"], st["wx"] = s[:30], None
    save_cfg()
    play.WX.kick(cfg["city"])
    if cfg["city"]:
        st["wx_asked"] = True
        say(L.WX_WAIT, 4)


def remind(s):
    at = reminders.parse(s)
    if not at:
        return say(L.ALARM_BAD, 5)

    def add(text):
        reminders.add(at, text or L.ALARM_DEFAULT)
        say(L.ALARM_SET, when=at.strftime("%H:%M"))
    ask(M["remind"], L.ASK_REMIND_TEXT, "", add)


def toggle(key, on, off):
    cfg[key] = not cfg[key]
    save_cfg()
    say(on if cfg[key] else off, 2.6)


def toggle_auto():
    book["auto_day"] = ""
    toggle("auto_wear", L.AUTO_ON, L.AUTO_OFF)


def toggle_boot():
    want = not boot.is_on()
    try:
        boot.turn_on() if want else boot.turn_off()
        say(L.BOOT_ON if want else L.BOOT_OFF)
    except OSError:
        say(L.BOOT_FAIL)


def tick(on, name):
    return ("✓ " if on else "　") + name


def wear_menu(m):
    w = tk.Menu(m, tearoff=0, font=FONT)
    dot = lambda key, name: ("● " if book["wear"] == key else "　") + name
    w.add_command(label=M["shop"], command=outfits.open_shop)
    w.add_separator()
    w.add_command(label=dot("", M["none"]), command=lambda: outfits.put_on(""))
    made = outfits.SHOP.items
    for it in made[:12]:          # 自己画的排最前面；多了只列最近十二件
        w.add_command(label=dot(it["id"], "✂ " + it["name"]), command=lambda k=it["id"]: outfits.put_on(k))
    if len(made) > 12:
        w.add_command(label=M["more_made"].format(n=len(made) - 12), command=outfits.open_shop)
    w.add_separator()
    for key, name, need in outfits.ward_list():
        if book["hearts"] >= need:
            w.add_command(label=dot(key, name), command=lambda k=key: outfits.put_on(k))
        else:
            w.add_command(label=M["locked"].format(n=need), state="disabled")
    w.add_separator()
    w.add_command(label=tick(cfg["auto_wear"], M["auto_wear"]), command=toggle_auto)
    return w


def settings_menu(m):
    s = tk.Menu(m, tearoff=0, font=FONT)
    s.add_command(label=M["call"], command=lambda: ask(M["call"], L.ASK_CALL, str(cfg["call"]), set_call))
    s.add_command(label=M["city"], command=lambda: ask(M["city"], L.ASK_CITY, str(cfg["city"]), set_city))
    s.add_separator()
    s.add_command(label=tick(cfg["friend"], M["friend_auto"]), command=lambda: toggle("friend", L.FRIEND_ON, L.FRIEND_OFF))
    s.add_command(label=tick(boot.is_on(), M["boot"]), command=toggle_boot)
    s.add_separator()
    s.add_command(label=M["bigger"], command=lambda: play.resize(1))
    s.add_command(label=M["smaller"], command=lambda: play.resize(-1))
    return s


def build():
    m = tk.Menu(root, tearoff=0, font=FONT)
    nxt = next(((name, need) for _, name, need in outfits.ward_list() if book["hearts"] < need), None)
    head = M["hearts"].format(n=book["hearts"]) + (M["next"].format(n=nxt[1] - book["hearts"], name=nxt[0]) if nxt else M["all"])
    m.add_command(label=head, state="disabled")
    m.add_command(label=M["tip_hold"], state="disabled")
    m.add_separator()
    if st["show"]:
        m.add_command(label=M["stop"], command=play.stop_show)
    else:
        m.add_command(label=M["sing"], command=lambda: play.start_show("sing"))
        m.add_command(label=M["dance"], command=lambda: play.start_show("dance"))
    if not st["friend"] and not st["fetch"]:
        m.add_command(label=M["ball"], command=play.start_fetch)
        m.add_command(label=M["friend"], command=play.start_friend)
        m.add_command(label=M["friend_up"], command=play.friend_up)
    m.add_command(label=M["feed"], command=play.feed_menu)
    m.add_cascade(label=M["wear"], menu=wear_menu(m))
    m.add_separator()
    n = st["wx"] and st["wx"]["now"]
    m.add_command(label=M["weather_now"].format(text=n["text"], t=n["t"]) if n else M["weather"], command=play.show_weather)
    m.add_command(label=M["remind"], command=lambda: ask(M["remind"], L.ASK_REMIND_AT, "", remind))
    m.add_command(label=M["notebook"], command=play.notebook)
    if book["said"]:
        m.add_command(label=M["replay"], command=play.replay)
    m.add_separator()
    m.add_cascade(label=M["settings"], menu=settings_menu(m))
    m.add_command(label=M["bye_sure"] if time.time() - st["bye_ask"] < 8 else M["bye"], command=play.ask_bye)
    return m


def on_right(e):
    if st["bye"]:
        return
    m = build()
    try:
        m.tk_popup(e.x_root, e.y_root)
    finally:
        m.grab_release()
        root.after(60000, m.destroy)          # 点完就没用了，过一会儿收掉
