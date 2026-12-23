# 狗狗装：垂耳朵、黑鼻头、爱心牌项圈、摇尾巴，开心了吐舌头。小动作是叼骨头小碎步。
KEY, NAME, NEED = "dog", "狗狗装", 0
HAT = False
ACT = True
MOUTH_FETCH = True          # 捡球的时候叼在嘴里
SAY = ["汪！", "我是一只小狗狗", "汪汪，尾巴摇给你看", "项圈上挂着小爱心", "要不要扔个球？"]
PUT_ON = "汪！快看，我有尾巴了！"
PURR = ["汪呜……好舒服", "尾巴停不下来啦", "再摸摸嘛汪"]
FETCH = ["汪！捡回来啦，再扔一次嘛", "汪汪！我最会捡球球了"]


def pose(d):
    d.up(abs(math.sin(d.t * 8)) * 0.35)
    d.happy = True


def back(d):
    sw = math.sin(d.t * (17 if d.happy else 6))
    for i in range(5):
        k = i / 4
        d.rect(2.3 - i * 0.6 + sw * 0.3 * i, 9.3 - i * 0.35 - k * k * 1.4, 1.1, 1.1, d.C["e"] if i == 4 else d.C["D"], dy=d.dy)


def body(d):
    C = d.C
    fl = round(math.sin(d.t * (14 if d.happy else 3)) * (0.18 if d.happy else 0.05) * d.G)
    d.rect(3, 8.25, 8, 0.5, C["B"], dy=d.dy)
    d.cells(["DD", "DD", "De", "De", "DD", ".D"], 1.9, 3.3, dy=d.dy + fl)
    d.cells(["DD", "DD", "eD", "eD", "DD", "D."], 10.1, 3.3, dy=d.dy - fl)
    d.rect(6.3, 6.3, 1.4, 0.8, C["K"], dy=d.dy)
    d.rect(6.5, 6.4, 0.4, 0.3, C["W"], dy=d.dy)
    d.hc(HEART, 6.5, 8.4, dy=d.dy, u=1 / 3)
    if d.act and not d.mouth_busy:          # 叼着一根骨头
        d.hc(["W......W", "WWWWWWWW", "W......W"], 5.4, 7.0, dy=d.dy, u=0.4)
    elif d.happy and not d.mouth_busy and not d.carrying:
        d.rect(6.6, 7.7, 0.8, 0.8, C["H"], dy=d.dy)
