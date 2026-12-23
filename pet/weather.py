# 外面的天气：从 open-meteo.com 取，不用钥匙。你在「设置」里写了城市才会取，没写就一次网都不上。
# 发出去的只有城市名（用来找经纬度）和只留一位小数的经纬度（十公里上下）。
#
# 取的活在后台线程里干，取到了往 q 里放，桌面那边自己来拿，这边不碰它的窗口。
# kind 是演戏用的几种：sun 晴、cloud 云、fog 雾、rain 雨、snow 雪、storm 打雷。
import json, queue, threading, time, urllib.parse, urllib.request

import project

from . import lines as L

KINDS = {0: ("sun", "晴"), 1: ("sun", "晴间多云"), 2: ("cloud", "多云"), 3: ("cloud", "阴"), 45: ("fog", "雾"), 48: ("fog", "雾凇"),
         51: ("rain", "毛毛雨"), 53: ("rain", "毛毛雨"), 55: ("rain", "毛毛雨"), 56: ("rain", "冻毛毛雨"), 57: ("rain", "冻毛毛雨"),
         61: ("rain", "小雨"), 63: ("rain", "中雨"), 65: ("rain", "大雨"), 66: ("rain", "冻雨"), 67: ("rain", "冻雨"),
         71: ("snow", "小雪"), 73: ("snow", "中雪"), 75: ("snow", "大雪"), 77: ("snow", "雪粒"),
         80: ("rain", "阵雨"), 81: ("rain", "阵雨"), 82: ("rain", "大阵雨"), 85: ("snow", "阵雪"), 86: ("snow", "大阵雪"),
         95: ("storm", "雷阵雨"), 96: ("storm", "雷雨夹冰雹"), 99: ("storm", "雷雨夹冰雹")}
WET = ("rain", "snow", "storm")


def level(kmh):          # 每小时多少公里 → 风力几级
    return sum(1 for top in (1, 6, 12, 20, 29, 39, 50, 62, 75, 89, 103, 118) if kmh >= top)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": project.NAME})
    for last in (False, True):          # 偶尔会断一下，再试一回
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                return json.loads(r.read().decode("utf-8"))
        except OSError:
            if last:
                raise
            time.sleep(2)


def locate(city):          # 城市名 → (纬度, 经度)
    # 光搜中文城市名，有时只出来几个同名的小村子，真正那个在库里带着「市」字：两种都搜，挑人口最多的
    names = [city]
    if len(city) > 2 and city[-1] == "市":
        names.append(city[:-1])
    elif "\u4e00" <= city[-1] <= "\u9fff" and city[-1] not in "县区旗州盟":
        names.append(city + "市")
    found = []
    for n in names:
        found += get("https://geocoding-api.open-meteo.com/v1/search?count=6&language=zh&name=" + urllib.parse.quote(n)).get("results") or []
    if not found:
        raise LookupError("没有找到这个城市")
    r = max(found, key=lambda r: r.get("population") or 0)
    return round(r["latitude"], 1), round(r["longitude"], 1)


def fetch(lat, lon):
    d = get("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
            "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,wind_gusts_10m,is_day"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
            "&timezone=auto&forecast_days=3" % (lat, lon))
    c, dd = d["current"], d["daily"]
    kind, text = KINDS.get(int(c["weather_code"]), ("cloud", "多云"))
    now = {"t": round(c["temperature_2m"]), "feel": round(c["apparent_temperature"]), "kind": kind, "text": text,
           "wind": level(c["wind_speed_10m"]), "gust": level(c.get("wind_gusts_10m") or 0), "day": bool(c.get("is_day", 1))}
    days = []
    for code, hi, lo, pop in zip(dd["weather_code"], dd["temperature_2m_max"], dd["temperature_2m_min"], dd["precipitation_probability_max"]):
        k, tx = KINDS.get(int(code), ("cloud", "多云"))
        days.append({"kind": k, "text": tx, "hi": round(hi), "lo": round(lo), "pop": pop or 0})
    return {"at": time.time(), "now": now, "days": days}


def show_kind(d):          # 演哪一出：下雨下雪打雷 > 大风 > 雾 > 晴（夜里是月亮）> 云
    n = d["now"]
    if n["kind"] in WET:
        return n["kind"]
    if n["gust"] >= 6 or n["wind"] >= 5:
        return "wind"
    return "moon" if n["kind"] == "sun" and not n["day"] else n["kind"]


def care(d):          # 贴心的那半句
    k, feel = show_kind(d), d["now"]["feel"]
    if k not in WET + ("wind",):
        k = "cold" if feel <= 0 else "hot" if feel >= 32 else k
    return L.WX_CARE[k]


def rows_now(d):          # 现在的天气，排好的两三行（一行不超过十五个字）
    n = d["now"]
    a = "%s %d°" % (L.WX_CLEAR_NIGHT if show_kind(d) == "moon" else n["text"], n["t"])
    if abs(n["feel"] - n["t"]) >= 3:
        a += L.WX_FEEL.format(n=n["feel"])
    w = L.WX_WIND.format(n=n["wind"]) + (L.WX_GUST.format(n=n["gust"]) if n["gust"] >= n["wind"] + 2 else "")
    return [a, w, care(d)]


def rows_days(d):          # 明天、后天，一天一行
    return ["%s　%s %d～%d°" % (name, x["text"], x["lo"], x["hi"]) + (L.WX_MAYBE if x["pop"] >= 50 and x["kind"] in WET else "")
            for name, x in zip((L.WX_TOMORROW, L.WX_AFTER), d["days"][1:3])]


def changed(old, new):          # 跟上一回比，有没有值得冒出来说一声的：开始下了、起大风了、不下了
    a, b = show_kind(old), show_kind(new)
    if b in WET and a != b:
        return care(new)
    if b == "wind" and a not in WET + ("wind",):
        return L.WX_WIND_UP
    if a in WET and b not in WET:
        return L.WX_SNOW_STOP if a == "snow" else L.WX_RAIN_STOP
    return None


class Weather:
    def __init__(self, city, every=1800):
        self.city, self.every, self.q, self.bell, self.spot = city.strip(), every, queue.Queue(), threading.Event(), None

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()
        return self

    def loop(self):
        while True:
            city, wait = self.city, self.every
            if city:
                try:
                    if not self.spot or self.spot[0] != city:
                        self.spot = (city, locate(city))
                    d = fetch(*self.spot[1])
                    if city == self.city:          # 取的时候换了城市：这份不要了
                        self.q.put(("ok", d))
                except LookupError:
                    self.q.put(("lost", None))
                except Exception:          # 没取到：五分钟后再去一回
                    self.q.put(("fail", None))
                    wait = 300
            self.bell.wait(wait)
            self.bell.clear()

    def kick(self, city=None):          # 马上再去看一眼
        if city is not None:
            self.city = city.strip()
        self.bell.set()
