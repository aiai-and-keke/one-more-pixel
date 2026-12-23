# 头顶小花：一根小茎顶着一朵花，轻轻晃。
KEY, NAME, NEED = "flower", "头顶小花", 15
HAT = True
ACT = False
SAY = ["头顶开花啦", "要给它浇水吗？", "有蜜蜂来过吗？", "风一吹，它就点头"]
PUT_ON = "发芽了，开花了！"


def hat(d):
    d.rect(6.5, 1.8, 1, 1.2, d.C["E"], dy=d.dy)
    d.cells([".H.", "HYH", ".H."], 5.5, -0.9, dx=round(math.sin(d.t * 2.2) * 0.15 * d.G), dy=d.dy)
