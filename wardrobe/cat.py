# 猫猫装：尖耳朵、w 小嘴、铃铛项圈、肉垫、长尾巴。小动作是洗脸。
KEY, NAME, NEED = "cat", "猫猫装", 0
HAT = True
ACT = True
SAY = ["喵～", "喵呜，摸摸我", "我是一只小猫咪", "铃铛叮铃叮铃～", "想晒太阳，想打滚"]
PUT_ON = "喵～变成小猫咪啦，好看吗？"
PURR = ["呼噜呼噜～", "喵……好舒服", "再挠挠下巴嘛"]
FETCH = ["喵～捡回来啦，才不是小狗呢", "喵，球球是我的啦"]


def pose(d):          # 爪子在脸边一下一下蹭
    d.ar = [8.7, 4.8 + abs(math.sin(d.t * 5)) * 1.3, 0, 0]
    d.eyes = "smile"


def back(d):          # 一节深一节浅的长尾巴，尾巴尖往上卷
    sw = math.sin(d.t * (4.5 if d.happy else 2.0))
    for i in range(7):
        k = i / 6
        c = d.C["c"] if i == 6 else d.C["o"] if i % 2 else d.C["O"]
        d.rect(2.3 - i * 0.5 + sw * 0.35 * i * k, 9.4 - i * 0.3 - k ** 3 * 2.4, 0.9, 0.9, c, dy=d.dy)


def hat(d):          # 被摸到时抖一抖
    tw = round(math.sin(d.t * 30) * 0.12 * d.G) if d.petted else 0
    d.hc(["..o...", ".oOo..", ".oOlo.", "oOllOo", "oOllOo"], 3, 0.5, dx=tw, dy=d.dy)
    d.hc(["...o..", "..oOo.", ".olOo.", "oOllOo", "oOllOo"], 8, 0.5, dx=-tw, dy=d.dy)


def body(d):
    C = d.C
    d.rect(6.5, 6.4, 1, 0.5, C["H"], dy=d.dy)
    if not d.mouth_busy:
        d.hc(["K.KK.K", ".K..K."], 6, 6.9, dy=d.dy, u=1 / 3)
    for y in (6.5, 7.2):          # 小胡须
        d.rect(3.0, y, 0.8, 0.25, C["n"], dy=d.dy)
        d.rect(10.2, y, 0.8, 0.25, C["n"], dy=d.dy)
    d.rect(3, 8.25, 8, 0.5, C["R"], dy=d.dy)
    bell = round(math.sin(d.t * 9) * 0.15 * d.G) if d.moving else 0
    d.hc([".YY.", "YYYY", "YyyY", ".YY."], 6.5, 8.3, dx=bell, dy=d.dy, u=0.25)
    for x, y, dx, dy in d.palms():          # 肉垫
        d.rect(x + 0.5, y + 0.5, 1, 1, C["l"], dx=dx, dy=dy)
