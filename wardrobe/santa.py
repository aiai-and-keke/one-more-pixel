# 圣诞帽：歪向一边，帽尖一颗小绒球。小动作是抬头伸手接雪花。
KEY, NAME, NEED = "santa", "圣诞帽", 0
HAT = True
ACT = True
SAY = ["叮叮当，叮叮当～", "圣诞树上缺一颗星星吗？", "雪花是六个角的哦", "礼物要悄悄地放"]
PUT_ON = "戴上圣诞帽，铃儿响叮当～"
PURR = ["帽子要歪啦", "暖暖的，像在壁炉边上"]


def pose(d):
    d.look_up()
    d.ar = [11.2, 4.6, 0, 0]


def hat(d):
    d.cells(["........zW", ".......RR.", ".....RRRR.", "...RRRRRR.", "..RRRRRRRR"], 2, -2.0, dy=d.dy)
    d.cells(["zccccccccz"], 2, 3.0, dy=d.dy)


def body(d):
    if d.act:
        for i in range(6):
            k = (d.t / 2.6 + i / 6) % 1
            d.rect(1 + i * 2.3 + math.sin(k * 6 + i) * 0.6, -3 + k * 12, 0.5, 0.5, d.C["B"])
