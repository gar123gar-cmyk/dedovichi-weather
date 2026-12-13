# -*- coding: utf-8 -*-
import os
import requests
from PIL import Image, ImageDraw, ImageFont

GROUP_ID = 208601837
LAT = 56.3977   # Дедовичи, широта
LON = 39.8970   # Дедовичи, долгота
VK_API = "https://api.vk.ru/method/"

# ---------- ПОГОДА ----------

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

def get_weather():
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": LAT,
        "longitude": LON,
        "current": "temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m",
    }, timeout=30)
    cur = r.json()["current"]
    desc = WMO.get(cur["weather_code"], "Погода")
    return {
        "temp": round(cur["temperature_2m"]),
        "desc": desc,
        "wind": round(cur["wind_speed_10m"]),
        "hum": cur["relative_humidity_2m"],
    }

# ---------- КАРТИНКА ----------

def find_font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"] if bold else ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf"]
    for n in names:
        for path in ["/usr/share/fonts/truetype/dejavu/" + n, n]:
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()

def draw_card(w):
    W, H = 800, 450
    t = w["temp"]
    bg = (28, 44, 70) if t < 0 else (200, 120, 40)
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)

    f_big = find_font(150, bold=True)
    f_mid = find_font(48, bold=True)
    f_small = find_font(30)

    d.text((W // 2, 90), "ПОГОДА В ДЕДОВИЧАХ", font=f_mid, fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, 240), "{}\u00B0".format(t), font=f_big, fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, 340), w["desc"], font=f_mid, fill=(240, 240, 240), anchor="mm")
    d.text((W // 2, 405),
           "Ветер {} м/с   Влажность {}%".format(w["wind"], w["hum"]),
           font=f_small, fill=(220, 220, 220), anchor="mm")

    img.save("weather_card.png")
    return "weather_card.png"

# ---------- ВКонтакте ----------

def vk(method, params):
    params = dict(params)
    params["access_token"] = os.environ["VK_TOKEN"]
    params["v"] = "5.199"
    r = requests.get(VK_API + method, params=params, timeout=30)
    data = r.json()
    if "error" in data:
        raise RuntimeError("Ошибка VK ({}): {}".format(method, data["error"]))
    return data["response"]

def vk_upload_and_attach(path):
    # 1. Адрес загрузки
    data = vk("photos.getWallUploadServer", {"group_id": GROUP_ID})
    upload_url = data["upload_url"].strip()

    # 2. Загружаем фото
    with open(path, "rb") as f:
        r = requests.post(upload_url,
                          files={"photo": ("weather_card.png", f, "image/png")},
                          timeout=60)
    print("Статус загрузки:", r.status_code)
    print("Ответ сервера загрузки:", r.text[:500])
    try:
        up = r.json()
    except ValueError:
        raise RuntimeError("Сервер загрузки вернул не JSON — смотри ответ выше")
    if "error" in up:
        raise RuntimeError("Ошибка загрузки фото: " + str(up["error"]))

    # 3. Сохраняем фото на стену
    item = vk("photos.saveWallPhoto", {
        "group_id": GROUP_ID,
        "server": up["server"],
        "photo": up["photo"],
        "hash": up["hash"],
    })[0]
    return "photo{}_{}".format(item["owner_id"], item["id"])

def post_to_vk(attach):
    w = get_weather()
    text = ("Погода в Дедовичах: {}°, {}, ветер {} м/с, влажность {}%\n"
            "Хорошего дня! \u26C5").format(w["temp"], w["desc"].lower(), w["wind"], w["hum"])
    resp = vk("wall.post", {
        "owner_id": -GROUP_ID,
        "from_group": 1,
        "message": text,
        "attachments": attach,
    })
    print("Опубликовано, ID поста:", resp.get("post_id"))

# ---------- ЗАПУСК ----------

def main():
    w = get_weather()
    print("Погода: {}°, {}, ветер {} м/с".format(w["temp"], w["desc"].lower(), w["wind"]))

    path = draw_card(w)
    attach = vk_upload_and_attach(path)
    post_to_vk(attach)

if __name__ == "__main__":
    main()
