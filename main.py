import os
import random
import math
import time
import requests
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

GROUP_ID = 208601837
LAT = 56.3977
LON = 39.8970
VK_API = "https://api.vk.ru/method/"

WMO = {
    0: "Ясно", 1: "Преимущественно ясно", 2: "Переменная облачность",
    3: "Пасмурно", 45: "Туман", 48: "Изморозь",
    51: "Морось", 53: "Морось", 55: "Сильная морось",
    61: "Небольшой дождь", 63: "Дождь", 65: "Сильный дождь",
    71: "Небольшой снег", 73: "Снег", 75: "Сильный снег",
    77: "Снежные зёрна",
    80: "Ливень", 81: "Ливень", 82: "Сильный ливень",
    85: "Снегопад", 86: "Сильный снегопад",
    95: "Гроза", 96: "Гроза с градом", 99: "Сильная гроза с градом",
}

MONTH = ["", "января", "февраля", "марта", "апреля", "мая", "июня",
         "июля", "августа", "сентября", "октября", "ноября", "декабря"]
WEEKDAY = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]

SNOW_CODES = {71, 73, 75, 85, 86}


def get_weather():
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": LAT, "longitude": LON,
        "current": "temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m",
    }, timeout=30)
    cur = r.json()["current"]
    code = cur["weather_code"]
    desc = WMO.get(code, "Погода")
    return {
        "temp": round(cur["temperature_2m"]),
        "desc": desc,
        "wind": round(cur["wind_speed_10m"]),
        "hum": round(cur["relative_humidity_2m"]),
        "code": code,
    }


def find_font(size, bold=True):
    if bold:
        candidates = [
            "fonts/Comfortaa-Bold.ttf",
            "fonts/Comfortaa.ttf",
        ]
    else:
        candidates = [
            "fonts/Comfortaa-Regular.ttf",
            "fonts/Comfortaa.ttf",
        ]
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    candidates.append(f"/usr/share/fonts/truetype/dejavu/{name}")

    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_snowflake(d, x, y, s):
    for a in range(0, 360, 60):
        r = math.radians(a)
        d.line([(x, y), (x + math.cos(r) * s, y + math.sin(r) * s)], fill="white", width=2)
    d.ellipse([x - s // 3, y - s // 3, x + s // 3, y + s // 3], fill="white")


def draw_cloud(d, x, y, s):
    offsets = [(-s * 0.55, -s * 0.15), (0, 0), (s * 0.55, -s * 0.15), (s * 0.2, s * 0.35)]
    for dx, dy in offsets:
        d.ellipse([x + dx - s * 0.5, y + dy - s * 0.4, x + dx + s * 0.5, y + dy + s * 0.4], fill="white")


def draw_sun(d, x, y, s):
    d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 200, 80))
    for a in range(0, 360, 45):
        r = math.radians(a)
        d.line([(x, y), (x + math.cos(r) * s * 1.4, y + math.sin(r) * s * 1.4)], fill=(255, 200, 80), width=4)


def draw_card(w):
    W, H = 1000, 560
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)

    for i in range(H):
        t = i / H
        d.rectangle([(0, i), (W, i + 1)], fill=(int(30 + t * 25), int(45 + t * 18), int(80 + t * 25)))

    random.seed(7)
    for _ in range(140):
        x = random.randint(0, W)
        y = random.randint(0, H)
        sz = random.randint(2, 5)
        bright = random.randint(180, 230)
        d.ellipse([x, y, x + sz, y + sz], fill=(bright, bright, bright))

    f_title = find_font(58, True)
    f_date = find_font(28, True)
    f_temp = find_font(230, True)
    f_desc = find_font(50, True)
    f_tag = find_font(36, True)

    d.text((60, 38), "ПОГОДА В ДЕДОВИЧАХ", font=f_title, fill=(235, 245, 255))

    dt = datetime.now()
    d.text((60, 95), f"{dt.day} {MONTH[dt.month]}, {WEEKDAY[dt.weekday()]}", font=f_date, fill=(180, 200, 230))

    if w["temp"] < 0:
        t_str = f"-{abs(w['temp'])}°"
    else:
        t_str = f"+{w['temp']}°"
    d.text((330, 310), t_str, font=f_temp, fill="white", anchor="mm")

    if w["code"] in SNOW_CODES:
        draw_cloud(d, 810, 160, 70)
        draw_snowflake(d, 770, 270, 22)
        draw_snowflake(d, 850, 290, 20)
        draw_snowflake(d, 930, 265, 24)
    elif w["code"] in (0, 1):
        draw_sun(d, 860, 175, 60)
    else:
        draw_cloud(d, 830, 180, 65)

    d.text((60, 445), w["desc"], font=f_desc, fill="white")

    tag = (35, 65, 105)
    d.rounded_rectangle([(60, 515), (460, 558)], radius=22, fill=tag)
    d.text((260, 536), f"Ветер {w['wind']} м/с", font=f_tag, fill="white", anchor="mm")
    d.rounded_rectangle([(530, 515), (940, 558)], radius=22, fill=tag)
    d.text((735, 536), f"Влажность {w['hum']}%", font=f_tag, fill="white", anchor="mm")

    img = img.convert("RGB")
    img.save("weather_card.jpg", "JPEG", quality=92)
    return "weather_card.jpg"


def vk(method, params):
    params = dict(params)
    params["access_token"] = os.environ["VK_TOKEN"]
    params["v"] = "5.199"
    r = requests.get(VK_API + method, params=params, timeout=30)
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"Ошибка VK ({method}): {data['error']}")
    return data["response"]


def vk_upload_and_attach(path):
    data = vk("photos.getWallUploadServer", {"group_id": GROUP_ID})
    url = data["upload_url"]

    up = None
    for attempt in range(1, 4):
        with open(path, "rb") as f:
            r = requests.post(url, files={"photo": ("weather.jpg", f, "image/jpeg")}, timeout=60)
        print(f"Попытка {attempt}: HTTP {r.status_code}, ответ: {r.text[:300]}")
        if r.status_code != 200:
            time.sleep(3)
            continue
        up = r.json()
        if up.get("photo"):
            break
        up = None
        time.sleep(3)

    if not up:
        raise RuntimeError("Сервер VK не принял файл (photo пустой). Смотри ответ выше в логе.")

    item = vk("photos.saveWallPhoto", {
        "group_id": GROUP_ID,
        "server": up["server"],
        "photo": up["photo"],
        "hash": up["hash"],
    })[0]
    return f"photo{item['owner_id']}_{item['id']}"


def post_to_vk(attach, w):
    text = f"Погода в Дедовичах: {w['temp']}°, {w['desc']}. Ветер {w['wind']} м/с, влажность {w['hum']}%."
    resp = vk("wall.post", {
        "owner_id": -GROUP_ID,
        "from_group": 1,
        "message": text,
        "attachments": attach,
    })
    print("Опубликовано, ID поста:", resp.get("post_id"))


def main():
    w = get_weather()
    print("Погода:", w)
    path = draw_card(w)
    attach = vk_upload_and_attach(path)
    post_to_vk(attach, w)


if __name__ == "__main__":
    main()
