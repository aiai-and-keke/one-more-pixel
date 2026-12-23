# 跟它玩：点、摸、拖、举高高、抱抱、喂零食、扔球、唱歌跳舞、小企鹅来串门、看天气。
import math, random, time, winsound

from . import lines as L
from . import outfits, poses, scenes, weather
from .canvas import MAX_G, MIN_G, V, place, save_pos, set_g
from .state import TEST, book, cfg, here, read_json, save_book, st, today
from .talk import fill, pop_hearts, say, say_rows, wrap

SHOWS = {"sing": ("song", L.SING_START), "dance": ("dance", L.DANCE_START)}
WX = weather.Weather("" if TEST else str(cfg["city"]))


def reward():          # 每次玩一下攒一颗，一秒半里只算一回
    if st["rub_cd"] <= 0:
        st["rub_cd"] = 1.5
        outfits.gain(1)


def ago(sec):
    h, m = int(sec // 3600), int(sec % 3600 // 60)
    return L.HOUR_MIN.format(h=h, m=m) if h else L.MIN.format(m=m)


# ---------------------------------------------------------------- 鼠标
def on_down(e):
    if not st["bye"]:
        st["drag"] = (e.x_root, e.y_root, st["px"], st["py"])
        st.update(dragged=False, down_t=time.time(), up=False, up_n=0, hug=False, shake=None)


def hold(now):          # 按住不动：抱抱
    if st["drag"] is not None and not st["dragged"] and not st["hug"] and now - st["down_t"] > 0.8 \
            and not (st["bye"] or st["alarm"] or st["fetch"] or st["friend"] or st["show"]):
        st.update(hug=True, hug_t=0.0, sleep=False, walk=0.0, still=0.0, shy=0.0)
        say(L.HUG)
        pop_hearts(10)


def on_move(e):
    d = st["drag"]
    if not d or st["hug"]:          # 抱着的时候手抖一下不算拎
        return
    if not st["dragged"]:
        if math.hypot(e.x_root - d[0], e.y_root - d[1]) < 6 * V.S:
            return
        st.update(dragged=True, sleep=False, walk=0.0, fetch=None)
        say(L.PICK_UP, 1.6)
    st["px"] = min(V.SW - 6 * V.G, max(6 * V.G, d[2] + e.x_root - d[0]))
    st["py"] = min(V.SH, max(14 * V.G, d[3] + e.y_root - d[1]))
    place()
    shake(e.y_root, time.time())


def shake(y, now):          # 拎着上下颠：一秒多里掉头三回才算举高高，光往上拖只是搬家
    step = 1.5 * V.G          # 走过一格半才算掉了头
    if st["up"]:
        if abs(st["px"] - st["up_x"]) > 14 * V.G:          # 举着又横着走远了：是要给它搬家
            st["up"] = False
        elif (y - st["up_y"]) * st["up_dir"] > 0:
            st["up_y"] = y
        elif abs(y - st["up_y"]) > step:
            st["up_dir"], st["up_y"] = -st["up_dir"], y
            if st["up_dir"] < 0:          # 从下往上那一回算颠一下
                st["up_n"] += 1
                pop_hearts(4)
                if st["up_n"] in (2, 5, 9):
                    say(L.UP_MORE[(2, 5, 9).index(st["up_n"])], 2.2)
        return
    b = st["shake"]
    if not b or now - b["t"] > 0.6 or abs(st["px"] - b["x"]) > 5 * V.G:          # 停了一下、横着走远了：重新数
        b = st["shake"] = {"t": now, "t1": now, "x": st["px"], "y": y, "dir": 0, "n": 0, "low": st["py"]}
    moved = y - b["y"]
    if b["dir"] == 0:
        if abs(moved) > step:
            b.update(dir=1 if moved > 0 else -1, y=y, t=now)
    elif moved * b["dir"] > 0:
        b.update(y=y, t=now)
    elif abs(moved) > step:
        if b["n"] == 0:
            b["t1"] = now
        b.update(dir=-b["dir"], y=y, t=now, n=b["n"] + 1)
    b["low"] = max(b["low"], st["py"])
    if b["n"] >= 3 and now - b["t1"] < 1.6:
        st.update(up=True, up_n=1, up_dir=b["dir"], up_y=y, up_x=st["px"], up_base=b["low"], shake=None)
        say(L.UP, 2.4)
        pop_hearts(8)


def on_up(e):
    dragged, was = st["dragged"], st["drag"]
    st["drag"], st["dragged"] = None, False
    if not was or st["bye"]:
        return
    if st["hug"]:
        st["hug"] = False
        say(L.HUG_END, 2.4)
        return reward()
    if dragged:
        if st["up"]:          # 举高高完了：落回颠之前的高度
            st["up"], st["py"], st["jump"] = False, st["up_base"], 0.001
            place()
            say(L.UP_DOWN, 2.6)
            pop_hearts(6)
            reward()
        else:
            say(L.PUT_DOWN, 2.2)
        st["home"] = st["px"]
        return save_pos()
    click(e)


def click(e):
    if st["alarm"]:          # 点了就是看到了
        from . import reminders
        reminders.seen()
        st["jump"] = 0.001
        say(L.ALARM_SEEN)
        return pop_hearts(6)
    if on_snack(e):
        return feed(3)
    for x0, x1, y0, kind in st["minis"]:          # 点旁边的小帮手，它说自己在干嘛
        if x0 <= e.x <= x1 and e.y >= y0:
            say(L.HELPER_SAY[kind], 2.4)
            return pop_hearts(2)
    if st["show"]:          # 唱着跳着被点：冒心，不打断
        return pop_hearts(5)
    if st["offer"]:          # 它刚问「要不要听」，点了就开始
        return start_show(st["offer"][0])
    st["jump"] = 0.001
    if st["sleep"]:
        st["sleep"], st["still"] = False, 0.0
        say(L.WAKE)
    else:
        say(random.choice(words()))
    pop_hearts(6)
    reward()


def words():          # 这会儿能说的话；穿着衣服多说几句那件衣服的
    return L.WORDS + outfits.words("SAY") * 3


def on_hover(e):          # 不按键在它身上蹭：摸摸
    if st["drag"] is not None or st["bye"]:
        return
    if st["rub_xy"]:
        st["rub"] += math.hypot(e.x - st["rub_xy"][0], e.y - st["rub_xy"][1])
    st["rub_xy"] = (e.x, e.y)
    if st["rub"] <= 22 * V.G or st["rub_cd"] > 0:
        return
    now = time.time()
    st.update(rub=0.0, rub_cd=2.0, purr=1.6, sleep=False)
    today()["rub"] += 1
    pop_hearts(2)
    outfits.gain(1)
    st["rubs"] = [x for x in st["rubs"] if now - x < 9] + [now]
    if len(st["rubs"]) >= 3 and st["shy_cd"] <= 0:          # 一口气被摸了好几下：害羞
        st["rubs"] = []
        blush(L.SHY_RUB)
    elif st["bub_t"] <= 0:
        say(outfits.words("PURR") * 2 + L.PURR, 1.6)


def on_leave(e):
    st["rub_xy"] = None


def over_me(x, y):          # 屏幕上这个点是不是在它身上
    x0, y0 = st["px"] - V.WW / 2 + V.OX, st["py"] - 11 * V.G
    return x0 + 2 * V.G <= x <= x0 + 12 * V.G and y0 + 2 * V.G <= y <= y0 + 11 * V.G


def blush(line, sec=3.0):          # 害羞：捂脸冒热气；四十秒里不再害羞第二回
    st.update(shy=sec, shy_cd=40.0, sleep=False, walk=0.0)
    say(line, sec)
    pop_hearts(3)


def resize(d):
    g = min(MAX_G, max(MIN_G, V.G + d))
    if g != V.G:
        set_g(g)
        place()
        save_pos()
        say(L.BIGGER if d > 0 else L.SMALLER, 1.2)


# ---------------------------------------------------------------- 零食
def on_snack(e):
    x, y = (e.x - V.OX) / V.G, (e.y - V.OY) / V.G
    return bool(st["snack"]) and st["snack"].get("fly") is None and 15.3 <= x <= 19.3 and 7.6 <= y <= 11.6


def drop_snack():          # 地上掉一颗，等你点
    st["snack"], st["walk"] = {"kind": random.randrange(len(scenes.SNACKS))}, 0.0


def feed(bonus):          # 飞进嘴里；bonus 是这一口给几颗爱心
    if st["snack"] is None:
        drop_snack()
    st["snack"].update(fly=0.0, bonus=bonus)
    st["sleep"], st["walk"] = False, 0.0
    today()["fed"] += 1


def feed_menu():          # 右键喂：每天头五颗各给两颗爱心，再多就只是开心
    feed(2 if today()["fed"] < 5 else 0)


def snack_step(now, dt):
    sn = st["snack"]
    if not sn or sn.get("fly") is None:
        return
    sn["fly"] += dt * 2.5
    if sn["fly"] >= 1:
        st.update(snack=None, eat=1.3, snack_at=now + random.uniform(1200, 2400))
        say(L.SNACK_EAT if sn["bonus"] else L.SNACK_FULL, 2.6)
        pop_hearts(5)
        outfits.gain(sn["bonus"])


# ---------------------------------------------------------------- 扔球
def start_fetch():          # 往宽的那边扔出去，它跑过去捡回来
    if st["fetch"] or st["bye"] or st["friend"]:
        return
    stop_show()
    d = 1 if V.SW - st["px"] >= st["px"] else -1
    dist = min(16 * V.G, (V.SW - st["px"] if d > 0 else st["px"]) - 8 * V.G)
    if dist < 6 * V.G:
        return say(L.FETCH_TIGHT)
    st["fetch"] = {"stage": "fly", "t": 0.0, "dir": d, "look": d, "x0": st["px"], "tx": st["px"] + d * dist, "bx": st["px"], "by": 2.0, "home": st["px"]}
    st.update(sleep=False, walk=0.0, still=0.0, offer=None)
    say(L.FETCH_GO, 1.6)


def cancel_fetch():          # 捡到一半要躲起来：先回原地
    if st["fetch"]:
        st["px"], st["fetch"] = st["fetch"]["home"], None
        place()


def fetch_step(dt):
    fe = st["fetch"]
    fe["t"] += dt

    def run_to(goal):
        d = 170 * V.S * dt
        there = abs(goal - st["px"]) <= d
        st["px"] = goal if there else st["px"] + (d if goal > st["px"] else -d)
        place()
        return there

    if fe["stage"] == "fly":          # 一个大抛物线，落地再弹一小下
        k = min(1.0, fe["t"] / 0.9)
        fe["bx"] = fe["x0"] + (fe["tx"] - fe["x0"]) * k
        fe["by"] = 8.8 - (math.sin(k / 0.7 * math.pi) * 7 if k < 0.7 else math.sin((k - 0.7) / 0.3 * math.pi) * 1.5)
        if k >= 1:
            fe.update(stage="wait", t=0.0)
    elif fe["stage"] == "wait":
        if fe["t"] > 0.25:
            fe["stage"] = "run"
    elif fe["stage"] == "run":
        if run_to(fe["tx"] - fe["dir"] * 1.2 * V.G):
            fe.update(stage="pick", t=0.0)
    elif fe["stage"] == "pick":
        if fe["t"] > 0.35:
            fe.update(stage="back", look=-fe["dir"])
    elif fe["stage"] == "back":
        if run_to(fe["home"]):
            fe.update(stage="show", t=0.0, look=0)
            st["jump"] = 0.001
            pop_hearts(6)
            say(outfits.words("FETCH") or L.FETCH_BACK, 2.6)
            today()["fetch"] += 1
            outfits.gain(1 if today()["fetch"] <= 5 else 0)          # 每天头五回各攒一颗
    elif fe["t"] > 2.6:
        st["fetch"] = None


# ---------------------------------------------------------------- 唱歌、跳舞
def start_show(kind):
    name, hello = SHOWS[kind]
    info = read_json(here("songs", name + ".json"), {})
    stop_show()
    st["offer"] = None
    if not info:
        return say(L.SONG_LOST, 2)
    st["show"] = {"kind": kind, "t0": time.time(), "beat": info["beat"], "dur": info["dur"], "times": info.get("times", []), "line": -1}
    st.update(sleep=False, walk=0.0, still=0.0, eat=0.0, jump=0.001)
    say(hello, 1.4)
    if not TEST:
        try:
            winsound.PlaySound(here("songs", name + ".wav"), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except RuntimeError:
            pass


def stop_show(done=False):
    sh = st["show"]
    if not sh:
        return
    st["show"] = None
    if not TEST:
        try:
            winsound.PlaySound(None, 0)
        except RuntimeError:
            pass
    if done:
        st["shows"] += 1
        say(L.SING_END if sh["kind"] == "sing" else L.DANCE_END)
        st["jump"] = 0.001
        pop_hearts(10)
        if st["shows"] <= 3:          # 每次放出来头三回给爱心
            outfits.gain(2)


def show_step(now):          # 歌词一句句冒出来
    sh = st["show"]
    k = now - sh["t0"]
    if k >= sh["dur"]:
        return stop_show(True)
    n = sum(1 for x in sh["times"] if x <= k) - 1
    if n != sh["line"] and 0 <= n < len(L.LYRICS):
        sh["line"] = n
        end = sh["times"][n + 1] if n + 1 < len(sh["times"]) else sh["dur"]
        say(L.LYRICS[n], end - k + 0.2)


# ---------------------------------------------------------------- 好朋友小企鹅
def start_friend(lift=None):          # lift："me" 小企鹅举它、"it" 它举小企鹅、"" 不举；不说就随机
    if st["friend"]:
        return say(L.FRIEND_HERE, 2)
    if st["bye"] or st["fetch"]:
        return
    stop_show()
    st["friend"] = {"t0": time.time(), "side": 1 if V.SW - st["px"] > 13 * V.G else -1, "said": 0,
                   "lift": random.choice(("me", "it", "")) if lift is None else lift, "hat": random.choice(("bow", "flower", "crown"))}
    st.update(sleep=False, walk=0.0, still=0.0, offer=None, jump=0.001, shy=0.0, wx_show=0.0)
    say(L.FRIEND_HELLO)


def friend_up():          # 右键叫来举高高：这回它举我，下回我举它
    who = st["lift_next"]
    if not st["friend"]:
        st["lift_next"] = "it" if who == "me" else "me"
    start_friend(who)


def friend_step(now):
    b = st["friend"]
    k = now - b["t0"]
    st["walk"], st["still"] = 0.0, 0.0
    if b["said"] == 0 and k >= 4.2:
        b["said"] = 1
        pop_hearts(10)
        say(L.FRIEND_HUG, 1.8)
    elif b["said"] == 1 and k >= 8.5:
        b["said"] = 2
        b["two"] = {"me": L.FRIEND_LIFT_ME, "it": L.FRIEND_LIFT_IT}.get(b["lift"]) or random.sample(L.FRIEND, 2)
        say(b["two"][0])
    elif b["said"] == 2 and k >= 13:
        b["said"] = 3
        say(b["two"][1])
    elif b["said"] == 3 and k >= 17:
        b["said"] = 4
        say(L.FRIEND_BYE, 3.2)
    if k >= scenes.FRIEND_SEC:
        st["friend"], st["friend_at"] = None, now + random.uniform(2400, 4800)
        today()["friend"] += 1
        outfits.gain(2 if today()["friend"] <= 3 else 0)


# ---------------------------------------------------------------- 天气
def play_weather(d, sec):
    st.update(wx_kind=weather.show_kind(d), wx_show=sec, sleep=False, pose="wave", pose_t=sec)


def show_weather():          # 先说现在的，过几秒接着说明天后天
    d = st["wx"]
    if not str(cfg["city"]).strip():
        return say(L.WX_NO_CITY, 5)
    if not d:
        st["wx_asked"] = True
        WX.kick()
        return say(L.WX_WAIT, 4)
    if time.time() - d["at"] > 2400 and not TEST:
        WX.kick()
    say_rows(weather.rows_now(d), 7)
    play_weather(d, 7.0)
    st["wx_next"] = (time.time() + 7.3, weather.rows_days(d))


def weather_step():          # 后台取回来的，一秒来拿一回
    while not WX.q.empty():
        what, v = WX.q.get_nowait()
        if what != "ok":
            if st["wx_asked"]:
                st["wx_asked"] = False
                say(L.WX_LOST if what == "lost" else L.WX_FAIL, 5)
            continue
        old, st["wx"] = st["wx"], v
        if st["wx_asked"]:          # 刚问过，或者刚写上城市：报一遍
            st["wx_asked"] = False
            show_weather()
        elif old and st["bub_t"] <= 0 and not st["show"] and not st["friend"]:
            tip = weather.changed(old, v)
            if tip:
                say(tip, 5)
                play_weather(v, 6.0)


# ---------------------------------------------------------------- 小本本、回窝
def notebook():
    td = today()
    say(L.NOTEBOOK, 9, time=ago(td["sec"]), rub=td["rub"], fetch=td["fetch"], fed=td["fed"])


def replay():
    say(book["said"] or L.NO_REPLAY, 10)


def ask_bye():          # 菜单里「回窝」容易点错：八秒里再点一次才真走
    if time.time() - st["bye_ask"] < 8:
        bye()
    else:
        st["bye_ask"], st["sleep"] = time.time(), False
        say(L.BYE_ASK, 6)


def bye():
    stop_show()
    if not st["bye"]:
        st.update(bye=1.8, bye_ask=0.0, sleep=False, alarm=None)
        say(L.BYE, 2)
        pop_hearts(8)


def tell_free(now):          # 头一回出来，打完招呼说一句「这个是免费的」；没挂满五秒就被别的话盖掉了，安静下来再说一遍，说完整了就再也不说
    if book["told_free"] or TEST:
        return
    if st["free_at"] and st["bubble"] == wrap(L.FREE):
        if now - st["free_at"] > 5:
            book["told_free"] = True
            save_book()
    elif st["bub_t"] <= 0 and not (st["show"] or st["alarm"] or st["friend"] or st["hidden"] or st["bye"]):
        st["free_at"] = now
        say(L.FREE, 14)


# ---------------------------------------------------------------- 陪着
def company(now, idle):          # 一秒一回：你在电脑前，它每十分钟自己攒一颗；每天第一次见面送三颗；离开半个钟头以上回来，它说等了多久
    if idle >= 120:
        return
    gone, st["last_seen"] = now - st["last_seen"], now
    td = today()
    if book["seen_day"] != td["day"]:
        book["seen_day"] = td["day"]
        if not st["hidden"]:
            st["jump"] = 0.001
            pop_hearts(8)
            say(L.FIRST_SEEN, 5)
        return outfits.gain(3)
    if gone >= 1700 and not st["hidden"] and not st["show"] and not st["alarm"]:
        st["sleep"], st["jump"] = False, 0.001
        pop_hearts(10)
        say(L.WELCOME_BACK, 6, time=ago(gone))
    td["sec"] += 1
    st["keep"] += 1
    if st["keep"] < 600:
        return
    st["keep"] = 0
    book["keep_n"] += 1
    if not st["hidden"]:
        pop_hearts(2)
        if book["keep_n"] % 6 == 0 and st["bub_t"] <= 0 and not st["show"]:
            say(L.KEEP)
    outfits.gain(1)


def auto_wear():          # 开了「每天自己挑衣服」：每天第一次看到就换一件攒到的、跟昨天不一样的
    day = today()["day"]
    if not cfg["auto_wear"] or book["auto_day"] == day:
        return
    book["auto_day"] = day
    got = [k for k in outfits.have() if k != book["wear"]]
    if got:
        k = random.choice(got)
        name = outfits.MADE[k]["name"] if k in outfits.MADE else outfits.WARD[k]["NAME"]
        outfits.put_on(k, fill(L.AUTO_WEAR, name=name))
    else:
        save_book()


def idle_step(now, dt, mx, my):          # 没人理它的时候：走走、换个小动作、说句话、问要不要听歌、地上掉颗零食
    if st["still"] > 300 and not st["sleep"]:          # 鼠标五分钟没动：打瞌睡
        st["sleep"], st["walk"] = True, 0.0
    if st["sleep"] or st["eat"] > 0:
        return
    if st["walk"] > 0:          # 只在你放它的地方附近溜达，别走远了挡东西
        st["walk"] -= dt
        x = st["px"] + st["dir"] * 88 * V.S * dt
        if 6 * V.G < x < V.SW - 6 * V.G and abs(x - st["home"]) < 9 * V.G:
            st["px"] = x
        else:
            st["dir"] = -st["dir"]
        st["look"] = st["dir"]
        place()
    else:
        st["pose_t"] -= dt
        if st["pose_t"] <= 0:
            st["pose"], st["pose_t"] = poses.next_pose(outfits.has_act(book["wear"]))
            st["p0"] = now - st["t0"]
            if random.random() < 0.3 and st["snack"] is None:
                st["walk"], st["dir"] = random.uniform(2, 4.5), random.choice((-1, 1))
    if TEST:
        return
    if st["offer"] and now > st["offer"][1]:
        st["offer"] = None
    quiet, near = st["bub_t"] <= 0, st["still"] < 60
    if quiet and now > st["chat_at"]:
        say(random.choice(words()), 3.5)
        st["chat_at"] = now + random.uniform(300, 600)
    elif quiet and near and not st["offer"] and now > st["offer_at"]:          # 不自己突然出声：先问，点了才唱
        k = random.choice(("sing", "dance"))
        st["offer"], st["offer_at"], st["jump"] = (k, now + 10), now + random.uniform(2400, 4800), 0.001
        say(L.SING_OFFER if k == "sing" else L.DANCE_OFFER, 10)
    elif quiet and st["shy_cd"] <= 0 and 4 <= st["still"] < 6 and over_me(mx, my):          # 鼠标停在它身上一动不动：害羞
        blush(L.SHY_STARE)
    elif quiet and near and cfg["friend"] and not st["offer"] and now > st["friend_at"]:
        start_friend()
    elif st["snack"] is None and st["still"] < 120 and now > st["snack_at"]:
        drop_snack()
        if quiet:
            say(L.SNACK_DROP, 4)
