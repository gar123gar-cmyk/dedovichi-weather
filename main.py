import os
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

LAT = 57.88
LON = 29.44

VK_TOKEN = os.environ.get("VK_TOKEN")
VK_VERSION = "5.199"
GROUP_ID = -208601837  # ID группы со знаком минус. Если другая — поменяйте

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]

WMO = {
    0: "Ясно", 1: "Преимущественно ясно", 2: "Переменная облачность", 3: "Пасмурно",
    45: "Туман",
    51: "Морось", 61: "Небольшой дождь", 63: "Дождь", 65: "Сильный дождь",
    66: "Ледяной дождь", 71: "Небольшой снег", 73: "Снег", 75: "Сильный снег",
    80: "Ливень", 85: "Снегопад", 95: "Гроза",
}

def get_weather():
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={"latitude": LAT, "longitude": LON, "current_weather": "true", "timezone": "Europe/Moscow"},
        timeout=30,
    )
    cw = r.json()["current_weather"]
    return cw["temperature"], cw["weathercode"], cw["windspeed"]

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)
    except OSError:
        return ImageFont.load_default()

def draw_card(temp, code, wind):
    t = round(temp)
    if t <= -10:
        c_top, c_bot = (70, 90, 150), (160, 180, 220)
    elif t <= 0:
        c_top, c_bot = (95, 115, 170), (190, 205, 235)
    elif t <= 15:
        c_top, c_bot = (90, 140, 160), (200, 225, 230)
    else:
        c_top, c_bot = (235, 150, 60), (250, 230, 170)

    img = Image.new("RGB", (1080, 720))
    for y in range(720):
        share = y / 719
        color = tuple(int(c_top[i] + (c_bot[i] - c_top[i]) * share) for i in range(3))
        for x in range(1080):
            img.putpixel((x, y), color)

    d = ImageDraw.Draw(img)
    now = datetime.now()
    date_str = now.strftime("%d ") + MONTHS[now.month - 1]

    d.text((60, 50), "Дедовичи", font=font(64, bold=True), fill=(255, 255, 255))
    d.text((60, 120), date_str, font=font(40), fill=(255, 255, 255))
    d.text((60, 280), ("+" if t > 0 else "") + str(t) + "°", font=font(200, bold=True), fill=(255, 255, 255))
    d.text((60, 520), WMO.get(code, "—"), font=font(56, bold=True), fill=(255, 255, 255))
    d.text((60, 600), f"Ветер {round(wind)} м/с", font=font(36), fill=(220, 220, 220))

    img.save("weather_card.png")

def vk_upload_and_attach(path):
    params = {"access_token": VK_TOKEN, "v": VK_VERSION, "group_id": abs(GROUP_ID)}
    r = requests.get("https://api.vk.com/method/photos.getWallUploadServer", params=params, timeout=30)
    print("Ответ getWallUploadServer:", r.json())
    resp = r.json()
    if "error" in resp:
        raise RuntimeError("Ошибка VK: " + str(resp["error"]))
    url = resp["response"]["upload_url"]

    with open(path, "rb") as f:
        r = requests.post(url, files={"photo": ("card.png", f, "image/png")}, timeout=60)
    data = r.json()
    print("Ответ загрузки фото:", data)

    r = requests.get(
        "https://api.vk.com/method/photos.saveWallPhoto",
        params={"access_token": VK_TOKEN, "v": VK_VERSION, "group_id": abs(GROUP_ID),
                "server": data["server"], "photo": data["photo"], "hash": data["hash"]},
        timeout=30,
    )
    resp = r.json()
    print("Ответ saveWallPhoto:", resp)
    if "error" in resp:
        raise RuntimeError("Ошибка VK: " + str(resp["error"]))
    item = resp["response"][0]
    return f"photo{item['owner_id']}_{item['id']}"

def publish(message, attachment):
    r = requests.post("https://api.vk.com/method/wall.post", data={
        "access_token": VK_TOKEN, "v": VK_VERSION,
        "owner_id": GROUP_ID, "message": message,
        "attachments": attachment, "from_group": 1,
    }, timeout=30)
    res = r.json()
    if "error" in res:
        raise RuntimeError("Ошибка VK: " + str(res["error"]))
    print("Опубликовано, ID:", res["response"]["post_id"])

def main():
    if not VK_TOKEN:
        raise RuntimeError("Нет VK_TOKEN")

    t, code, w = get_weather()
    text_t = ("+" if t > 0 else "") + str(round(t))
    desc = WMO.get(code, "—").lower()

    print(f"Погода: {text_t}°, {desc}, ветер {round(w)} м/с")
    draw_card(t, code, w)

    message = f"🌤 Погода в Дедовичах. {text_t}°, {desc}. Ветер {round(w)} м/с."
    attach = vk_upload_and_attach("weather_card.png")
    publish(message, attach)

if __name__ == "__main__":
    main()
