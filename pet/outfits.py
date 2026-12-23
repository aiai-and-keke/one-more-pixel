# 衣服：wardrobe 文件夹里一件一个小文件的，和裁缝铺里自己画的。
import glob, math, os, random

from . import lines as L
from . import tailor
from .canvas import BIG_HEART, HEART
from .state import TEST, book, data, here, log, save_book, st, trying
from .talk import pop_hearts, say

WARD = {}          # 钥匙 → 那件衣服的文件里写的东西
MADE = {}          # 钥匙 → 自己画的那件（还有正在试穿的）


def load():
    for path in sorted(glob.glob(here("wardrobe", "*.py"))):
        if os.path.basename(path).startswith("_"):
            continue
        try:
            ns = {"math": math, "random": random, "HEART": HEART, "BIG_HEART": BIG_HEART}
            with open(path, encoding="utf-8") as f:
                exec(compile(f.read(), path, "exec"), ns)
            if ns["KEY"] in WARD:
                raise ValueError("KEY 跟别的衣服重了：" + ns["KEY"])
            WARD[ns["KEY"]] = ns
        except Exception as e:          # 哪件写坏了就不收它，别的照常
            log("收 %s 的时候：%r" % (os.path.basename(path), e))


load()
SHOP = tailor.Shop(data("handmade.json"), here("pet", "tailor.html"), here("pet", "sample_outfit.json"))


def ward_list():          # [(钥匙, 名字, 要几颗爱心)]，门槛低的在前
    return sorted(((k, ns["NAME"], ns.get("NEED", 0)) for k, ns in WARD.items()), key=lambda w: w[2])


def have():          # 现在能穿的
    return [it["id"] for it in SHOP.items] + [k for k, _, need in ward_list() if book["hearts"] >= need]


def sync():          # 裁缝铺的衣柜变了
    MADE.clear()
    for it in SHOP.items + ([SHOP.draft] if SHOP.draft else []):
        MADE[it["id"]] = it


sync()
if book["wear"] and book["wear"] not in MADE and book["wear"] not in WARD:          # 身上那件被拆掉了
    book["wear"] = ""


def paint(wear, part, d):          # 让一件衣服自己画一层；画坏了记一笔，这一层以后不画
    fn = WARD[wear].get(part) if wear in WARD else None
    if fn:
        try:
            fn(d)
        except Exception as e:
            WARD[wear].pop(part, None)
            log("画 %s 的 %s：%r" % (wear, part, e))


def has_act(wear):
    return bool(WARD[wear].get("ACT") if wear in WARD else wear in MADE and MADE[wear]["act"])


def has_hat(wear):
    return bool(WARD[wear].get("HAT") if wear in WARD else wear in MADE and MADE[wear]["_hat"])


def words(part):          # 身上这件自己的话：SAY 平时、PURR 被摸、FETCH 捡球回来
    w = book["wear"]
    if w in WARD:
        return list(WARD[w].get(part, []))
    return list(MADE[w]["say"]) if part == "SAY" and w in MADE else []


def gain(n):          # 攒爱心；刚好够到一件新衣服就说一声
    before = book["hearts"]
    book["hearts"] += n
    for _, name, need in ward_list():
        if before < need <= book["hearts"]:
            say(L.UNLOCK, 6, n=need, name=name)
            st["jump"] = 0.001
            pop_hearts(10)
    save_book()


def put_on(key, line=None):
    trying["on"] = False
    book["wear"] = key
    save_book()
    st["jump"], st["sleep"] = 0.001, False
    if has_act(key):          # 有自己小动作的衣服：穿上先演一遍
        st["pose"], st["pose_t"] = "outfit", 9.0
    if key in MADE:
        say(line or L.PUT_ON_MADE, 2.6, name=MADE[key]["name"])
    else:
        say(line or (WARD[key].get("PUT_ON") or L.PUT_ON if key else L.TAKE_OFF), 2.6)
    pop_hearts(4)


def try_end():          # 不试了：换回试穿前身上那件
    if trying["on"]:
        trying["on"] = False
        if book["wear"] == tailor.DRAFT:
            p = trying["prev"]
            book["wear"] = p if p in MADE or p in WARD else ""


def shop_step(now):          # 裁缝铺的网页有动静（那边的线程只往 q 里放，这边每帧来取）
    while not SHOP.q.empty():
        ev = SHOP.q.get_nowait()
        sync()
        if ev[0] == "try" and SHOP.draft:          # 画一笔，身上就多一笔
            if not trying["on"]:
                trying.update(on=True, prev=book["wear"])
                st["sleep"] = False
                say(L.TRYING, 3)
            book["wear"] = tailor.DRAFT
        elif ev[0] == "stop":
            try_end()
        elif ev[0] == "saved" and ev[1] in MADE:
            try_end()
            put_on(ev[1], L.MADE_NEW)
            pop_hearts(8)
        elif ev[0] == "wear" and (ev[1] == "" or ev[1] in MADE):
            try_end()
            put_on(ev[1])
        elif ev[0] == "del":
            if trying["prev"] == ev[1]:
                trying["prev"] = ""
            if book["wear"] == ev[1]:
                put_on("", L.MADE_GONE)
    if trying["on"] and now - SHOP.draft_at > 75:          # 网页关了、一分多钟没动静：不试了
        SHOP.draft = None
        try_end()
        sync()
    SHOP.wearing = trying["prev"] if trying["on"] else book["wear"]


def open_shop():
    if SHOP.srv:
        if not TEST:
            import webbrowser
            webbrowser.open("http://127.0.0.1:%d/" % SHOP.port)
        say(L.SHOP_OPEN, 4)
    else:
        say(L.SHOP_STUCK, 4)
