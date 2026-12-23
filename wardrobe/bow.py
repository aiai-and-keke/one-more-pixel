# 小蝴蝶结：别在头顶右边。
KEY, NAME, NEED = "bow", "小蝴蝶结", 5
HAT = True
ACT = False
SAY = ["蝴蝶结会不会飞走呀？", "今天是有蝴蝶结的一天", "这边翘起来了吗？"]
PUT_ON = "蝴蝶结别好啦！"


def hat(d):
    d.cells(["HH.HH", "HHRHH", "HH.HH"], 6.5, 0.9, dy=d.dy)
