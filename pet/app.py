# 把它放到桌面上：一帧一帧地走，一秒看一眼各处的动静。
import ctypes, glob, hashlib, os, subprocess, sys, time, traceback

import project

from .state import DATA, ROOT, TEST, book, data, log, read_json, save_book, st

AGAIN = "PET_AGAIN"          # 换上新代码重新出来的那只带着它：等旧的走了再出来
INBOX = data("inbox")


def only_one():          # 同一份数据只放一只。返回的东西要一直拿着
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = ctypes.c_void_p
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    name = project.NAME + "-" + hashlib.sha1(DATA.lower().encode("utf-8")).hexdigest()[:16]
    for _ in range(40 if os.environ.pop(AGAIN, "") else 1):
        ctypes.set_last_error(0)
        h = k.CreateMutexW(None, False, name)
        if ctypes.get_last_error() != 183:
            return h
        k.CloseHandle(h)
        time.sleep(0.25)
    return None


def main():
    lock = only_one()
    if not lock:
        return
    try:
        run()
    except Exception:
        log(traceback.format_exc())
        raise


def restart():
    from .canvas import root
    save_book()
    subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(ROOT, "main.pyw")], cwd=ROOT, env=dict(os.environ, **{AGAIN: "1"}))
    root.destroy()


def inbox():          # petctl.py 递进来的小纸条：一张一件事，看完就撕掉。返回 False 是要走了
    from . import lines as L
    from . import outfits, play
    from .talk import pop_hearts, say
    for path in sorted(glob.glob(os.path.join(INBOX, "*.json"))):
        note = read_json(path, {})
        try:
            os.remove(path)
        except OSError:
            continue
        do, arg = note.get("do"), str(note.get("arg") or "")
        if time.time() - (note.get("at") or 0) > 60:          # 它不在的时候攒下的旧纸条，不补演
            continue
        if do == "say" and arg:
            book["said"], st["sleep"], st["jump"] = arg, False, 0.001
            save_book()
            say(arg, 12)
            pop_hearts(4)
        elif do == "wear":
            key = next((k for k, ns in outfits.WARD.items() if arg in (k, ns["NAME"])), None) or next((it["id"] for it in outfits.SHOP.items if arg in (it["id"], it["name"])), None)
            if key or arg == "":
                outfits.put_on(key or "")
        elif do == "restart":
            restart()
            return False
        elif do == "quit":
            say(L.BYE, 2)
            play.bye()
    return True


def run(plan=None):          # plan：自测时每帧来问一次的函数
    from . import canvas, helpers, menu, outfits, play, poses, reminders
    from . import lines as L
    from .canvas import V, canvas as board, place, root
    from .draw import draw, mode_now
    from .talk import hearts, hearts_step, pop_hearts, say, say_rows

    t0 = time.time()
    st.update(t0=t0, chat_at=t0 + 300)
    os.makedirs(INBOX, exist_ok=True)
    helpers.clear()
    say(L.HELLO, 4)

    board.bind("<Button-1>", play.on_down)
    board.bind("<B1-Motion>", play.on_move)
    board.bind("<ButtonRelease-1>", play.on_up)
    board.bind("<Button-3>", menu.on_right)
    board.bind("<MouseWheel>", lambda e: play.resize(1 if e.delta > 0 else -1))
    board.bind("<Motion>", play.on_hover)
    board.bind("<Leave>", play.on_leave)
    root.report_callback_exception = lambda *e: log("".join(traceback.format_exception(*e)))

    clock = {"last": t0, "poll": 0.0, "next": None}

    def poll(now):          # 一秒一回。返回 False 是要走了
        if not st["hidden"] and canvas.u32.IsIconic(canvas.handle()):          # 被别的程序最小化了：自己弹回来
            root.deiconify()
            place()
        if not inbox():
            return False
        helpers.poll(now)
        play.auto_wear()
        play.company(now, canvas.idle_sec())
        play.weather_step()
        reminders.check()
        hide = canvas.fullscreen()          # 有全屏的东西（游戏、视频）就躲起来
        if hide != st["hidden"]:
            st["hidden"] = hide
            if hide:
                play.stop_show()
                play.cancel_fetch()
                root.withdraw()
            else:
                root.deiconify()
                root.attributes("-topmost", True)
        return True

    def frame(now):          # 返回多少毫秒以后再来；None 是走了
        dt = min(0.25, max(0.0, now - clock["last"]))
        clock["last"], t = now, now - t0
        outfits.shop_step(now)
        if now >= clock["poll"] and not TEST:
            clock["poll"] = now + 1.0
            if poll(now) is False:
                return None
        if st["hidden"]:
            return 1000
        if now >= st["top_at"] and not menu.asking():
            st["top_at"] = now + 0.5
            canvas.stay_top()

        for k in ("eat", "purr", "rub_cd", "shy", "shy_cd", "wx_show", "bub_t"):
            st[k] = max(0.0, st[k] - dt)
        if st["jump"] > 0:
            st["jump"] = st["jump"] + dt * 2.4 if st["jump"] < 1 else 0.0
        if st["wx_next"] and now >= st["wx_next"][0]:
            say_rows(st["wx_next"][1], 7)
            st["wx_next"] = None
        hearts_step(dt)
        play.tell_free(now)
        play.snack_step(now, dt)
        play.hold(now)
        if st["hug"]:
            st["hug_t"] += dt
            if st["hug_t"] > 0.9:
                st["hug_t"] = 0.0
                pop_hearts(2)
        if st["fetch"]:
            play.fetch_step(dt)
        if st["friend"]:
            play.friend_step(now)

        mx, my = root.winfo_pointerxy()
        if (mx, my) != st["last_m"]:
            st["last_m"], st["still"] = (mx, my), 0.0
            if st["sleep"] and not TEST:
                st["sleep"] = False
                say(L.WAKE_MOUSE, 1.5)
        else:
            st["still"] += dt

        m = mode_now()
        if st["bye"]:
            st["bye"] -= dt
            if st["bye"] <= 0:
                save_book()
                root.destroy()
                return None
        elif st["drag"] is None:
            st["look"] = 0 if abs(mx - st["px"]) < 6 * V.G else 1 if mx > st["px"] else -1          # 眼睛跟着鼠标左右看
            if st["show"]:
                st["walk"] = 0.0
                play.show_step(now)
            elif m in ("work", "think"):
                st["sleep"], st["walk"] = False, 0.0
                helpers.work_say(now)
            elif st["alarm"]:
                st["walk"] = 0.0
                if st["jump"] <= 0 and int(t) % 3 == 0:
                    st["jump"] = 0.001
            elif m in ("idle", "walk", "sleep") and not st["friend"]:
                st["last_act"] = ""
                play.idle_step(now, dt, mx, my)
        if plan and plan(t) is False:
            root.destroy()
            return None
        draw(t, now)
        if plan:
            return 16
        return poses.pace(m, bool(hearts))

    def step():
        clock["next"] = None
        wait = 200
        try:
            wait = frame(time.time())
        except Exception:          # 哪一帧出了错记一笔，下一帧接着走
            log(traceback.format_exc())
            if plan:
                raise
        if wait is not None:
            clock["next"] = root.after(wait, step)

    def hurry(e):          # 点了它：别等下一帧，马上动
        if clock["next"]:
            root.after_cancel(clock["next"])
            clock["next"] = root.after(1, step)

    for ev in ("<Button-1>", "<ButtonRelease-1>"):
        board.bind(ev, hurry, add="+")
    outfits.SHOP.start()
    if not TEST:
        play.WX.start()
    place()
    canvas.no_focus()
    root.deiconify()
    step()
    root.mainloop()
