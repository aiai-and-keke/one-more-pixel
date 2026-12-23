# 小皇冠：三颗小宝石。
KEY, NAME, NEED = "crown", "小皇冠", 80
HAT = True
ACT = False
SAY = ["本国王宣布：今天放假", "任务栏就是我的城墙", "这颗蓝宝石最亮", "赐你一块小饼干"]
PUT_ON = "嗯哼，请叫我国王"


def hat(d):
    d.cells(["Y.Y.Y.Y", "YYYYYYY", "YHYBYHY"], 3.5, 0.2, dy=d.dy)
