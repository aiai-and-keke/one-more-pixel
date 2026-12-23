# 红围巾：围一圈，垂下来一小截。
KEY, NAME, NEED = "scarf", "红围巾", 40
HAT = False
ACT = False
SAY = ["围巾是自己织的哦", "暖乎乎的", "冷的话分你一半"]
PUT_ON = "围好啦，一点都不冷"


def under(d):          # 画在两只手底下：手捧着东西的时候不会被围巾盖住
    d.rect(3, 7.5, 8, 1, d.C["R"], dy=d.dy)
    d.rect(8.5, 8.5, 1.2, 1.6, d.C["R"], dy=d.dy)
    d.rect(3, 8.2, 8, 0.3, d.C["r"], dy=d.dy)
