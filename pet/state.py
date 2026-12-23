# 它记着的东西：设置、小本子、这会儿在干嘛。各个文件都从这里拿同一份。
import datetime, json, os, random, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST = os.environ.get("PET_TEST", "")          # 自测：不出声、不联网、不认进程，窗口放在屏幕外面
DATA = os.path.abspath(os.environ.get("PET_DATA") or os.path.join(ROOT, "data"))          # 你自己的数据都在这个文件夹里，不进 git
os.makedirs(DATA, exist_ok=True)


def here(*n):
    return os.path.join(ROOT, *n)


def data(*n):
    return os.path.join(DATA, *n)


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, type(default)) else default
    except Exception:
        return default


def write_json(path, v):          # 先写旁边的临时文件再换过去：写到一半断电也不会留下半个文件
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False)
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def log(what):          # pythonw 没有地方打字，出了错记在这里
    try:
        path = data("error.log")
        if os.path.exists(path) and os.path.getsize(path) > 200000:
            os.remove(path)
        with open(path, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), what))
    except Exception:
        pass


cfg = {"call": "主人", "city": "", "friend": False, "auto_wear": False}          # 设置
cfg.update({k: v for k, v in read_json(data("settings.json"), {}).items()})

book = {"hearts": 0, "wear": "", "auto_day": "", "seen_day": "", "keep_n": 0, "today": {}, "said": "", "told_free": False}          # 小本子
book.update({k: v for k, v in read_json(data("notebook.json"), {}).items() if k in book and isinstance(v, type(book[k]))})

trying = {"on": False, "prev": ""}          # 正在裁缝铺里试穿还没缝好的那件；prev 是试穿前身上那件


def save_cfg():
    write_json(data("settings.json"), cfg)


def save_book():
    write_json(data("notebook.json"), dict(book, wear=trying["prev"]) if trying["on"] else book)


def today():          # 今天的小本本；换了一天就翻新的一页
    d = datetime.date.today().isoformat()
    if book["today"].get("day") != d:
        book["today"] = {"day": d}
    for k in ("sec", "rub", "fetch", "fed", "friend"):
        book["today"].setdefault(k, 0)
    return book["today"]


T0 = time.time()
st = {
    "px": 0.0, "py": 0.0, "home": 0.0,                       # 站在哪（脚底中间）；home 是你放它的地方，它只在附近溜达
    "bubble": "", "bub_t": 0.0, "free_at": 0.0,                              # 泡泡里的话、还要挂几秒
    "pose": "stars", "pose_t": 6.0, "p0": 0.0, "pin": None,          # 闲着的小动作、还演几秒、从什么时候开始演；pin 是自测时钉住的进度
    "jump": 0.0, "walk": 0.0, "dir": 1, "look": 0,
    "still": 0.0, "last_m": (0, 0), "sleep": False,
    "drag": None, "dragged": False, "down_t": 0.0, "hug": False, "hug_t": 0.0,
    "up": False, "up_n": 0, "up_dir": 0, "up_y": 0.0, "up_x": 0.0, "up_base": 0.0, "shake": None,
    "purr": 0.0, "rub": 0.0, "rub_xy": None, "rub_cd": 0.0, "rubs": [], "shy": 0.0, "shy_cd": 0.0,
    "eat": 0.0, "snack": None, "snack_at": T0 + 60, "fetch": None,
    "show": None, "shows": 0, "offer": None, "offer_at": T0 + random.uniform(1500, 3000),
    "friend": None, "friend_at": T0 + random.uniform(1200, 2400), "lift_next": "me",
    "wx": None, "wx_show": 0.0, "wx_kind": "", "wx_next": None, "wx_asked": False,
    "alarm": None, "hidden": False, "last_seen": T0, "keep": 0, "bye": 0.0, "bye_ask": 0.0,
    "t0": T0, "chat_at": T0 + 300, "minis": [], "work_say": 0.0, "last_act": "", "top_at": 0.0,
}
live = {"mode": "", "act": "type", "agent": 0, "gemini": 0, "codex": 0, "gear": 0}          # 后台任务：helpers.py 填，draw 照着画
