# 青蛙帽：两只大眼睛鼓在头顶。小动作是伸舌头粘小飞虫。
KEY, NAME, NEED = "frog", "青蛙帽", 120
HAT = True
ACT = True
SAY = ["呱～", "呱呱，要下雨了吗？", "荷叶在哪儿呀", "我现在有四只眼睛"]
PUT_ON = "呱！变成小青蛙啦"
PURR = ["呱……好痒", "青蛙的头可以摸哦"]


def pose(d):          # 盯着小飞虫
    d.look_right()
    d.look_up()


def hat(d):
    d.rect(3, 2.2, 8, 1.2, d.C["E"], dy=d.dy)
    d.rect(3, 3.1, 8, 0.3, d.C["f"], dy=d.dy)
    d.cells([".ff.", "fWWf", "fWKf", "EEEE"], 2.8, -0.9, dy=d.dy)
    d.cells([".ff.", "fWWf", "fKWf", "EEEE"], 7.2, -0.9, dy=d.dy)


def body(d):
    if not d.act:
        return
    C, k = d.C, (d.t % 3.0) / 3.0
    fx, fy = 13.5 + math.sin(d.t * 3) * 0.6, 2.2 + math.sin(d.t * 5) * 0.5
    reach = k / 0.1 if k < 0.1 else 1 - (k - 0.1) / 0.1 if k < 0.2 else 0
    if k >= 0.55 or k < 0.1:
        d.rect(fx, fy, 0.5, 0.5, C["K"])
        d.rect(fx - 0.4, fy - 0.4, 0.5, 0.4, C["B"])
        d.rect(fx + 0.4, fy - 0.4, 0.5, 0.4, C["B"])
    if reach > 0:          # 舌头伸出去、卷回来
        d.rect(6.3, 7.2, 1.4, 0.9, C["K"], dy=d.dy)
        for i in range(10):
            u = i / 9 * reach
            d.rect(6.75 + (fx - 7) * u, 7.35 + (fy - 7.6) * u, 0.5, 0.5, C["R"])
    elif k < 0.55:          # 嚼嚼
        d.rect(6.5, 7.4, 1, 0.4 + 0.3 * (int(d.t * 8) % 2), C["K"], dy=d.dy)
