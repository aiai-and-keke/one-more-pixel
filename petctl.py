"""从命令行、从你自己的脚本里跟它说话：
  python petctl.py say "编译好啦"       让它蹦一下、说这句话（三行以内，四十来个字）
  python petctl.py wear 猫猫装          穿哪件，写名字或英文名都行；什么都不写就是脱掉
  python petctl.py remind 18:30 "吃饭"  到点提醒；写 25 就是 25 分钟以后
  python petctl.py restart             改了代码，让它重新出来
  python petctl.py quit                回窝"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pet.state import data, write_json


def send(do, arg=""):          # 往 data/inbox 里放一张小纸条，它一秒内看到
    os.makedirs(data("inbox"), exist_ok=True)
    return write_json(data("inbox", "%d.json" % time.time_ns()), {"do": do, "arg": arg, "at": time.time()})


def main(a):
    if a[:1] == ["say"] and len(a) > 1:
        send("say", " ".join(a[1:]))
    elif a[:1] == ["wear"]:
        send("wear", " ".join(a[1:]))
    elif a[:1] == ["remind"] and len(a) > 1:
        from pet import reminders
        at = reminders.parse(a[1])
        if not at:
            raise SystemExit("时间没看懂，写成 18:30 或者 25（分钟）这样")
        reminders.add(at, " ".join(a[2:]) or "到点啦")
        print("记住了：", at.strftime("%Y-%m-%d %H:%M"))
    elif a in (["restart"], ["quit"]):
        send(a[0])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
