# 到点提醒：存在 data/reminders.json，[{"when": "年-月-日 时:分", "text": "……", "done": false}]。到点它举着铃铛一直等，点它才算看到。
import datetime, re

from . import lines as L
from .state import data, read_json, st, write_json
from .talk import fill, wrap

FMT = "%Y-%m-%d %H:%M"


def path():
    return data("reminders.json")


def parse(s, now=None):          # "18:30" 今天（过了就是明天）、"25" 多少分钟以后、"年-月-日 时:分"；看不懂返回 None
    now, s = now or datetime.datetime.now(), s.strip().replace("：", ":")
    try:
        if re.fullmatch(r"\d{1,4}", s):
            return now + datetime.timedelta(minutes=int(s))
        if re.fullmatch(r"\d{1,2}:\d{2}", s):
            h, m = map(int, s.split(":"))
            at = now.replace(hour=h, minute=m, second=0, microsecond=0)
            return at if at > now else at + datetime.timedelta(days=1)
        return datetime.datetime.strptime(s, FMT)
    except (ValueError, OverflowError):
        return None


def add(when, text):
    items = [it for it in read_json(path(), []) if not it.get("done")]          # 顺手把响过的清掉
    items.append({"when": when.strftime(FMT), "text": text.strip()[:60], "done": False})
    write_json(path(), items)


def check():          # 一秒一回
    if st["alarm"]:
        return
    for it in read_json(path(), []):
        try:
            due = not it.get("done") and datetime.datetime.strptime(it["when"], FMT) <= datetime.datetime.now()
        except (KeyError, TypeError, ValueError):
            continue
        if due:
            st["alarm"], st["sleep"], st["bubble"] = it, False, wrap(fill(it.get("text") or L.ALARM_DEFAULT))
            return


def seen():
    a, st["alarm"] = st["alarm"], None
    items = read_json(path(), [])
    for it in items:
        if it.get("when") == a.get("when") and it.get("text") == a.get("text"):
            it["done"] = True
    write_json(path(), items)
