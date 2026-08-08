from datetime import date, datetime
import math
from wechatpy import WeChatClient
from wechatpy.client.api import WeChatMessage, WeChatTemplate
import requests
import os
import random

today = datetime.now().date()
start_date = os.environ['START_DATE']
city = os.environ['CITY']
birthday = os.environ['BIRTHDAY']

app_id = os.environ["APP_ID"]
app_secret = os.environ["APP_SECRET"]
qkey = os.environ.get("QFWEATHER_KEY","")

user_id = os.environ["USER_ID"]
template_id = os.environ["TEMPLATE_ID"]


def get_weather():
    if not qkey or not city:
        return "未知", 25
    # 获取城市locationId
    loc_url = f"https://geoapi.qweather.com/v2/city/lookup?location={city}&key={qkey}"
    loc_resp = requests.get(loc_url,timeout=10).json()
    if loc_resp.get("code") != "200" or len(loc_resp.get("location",[]))==0:
        return "获取失败",25
    location_id = loc_resp["location"][0]["id"]

    # 获取实时天气
    weather_url = f"https://devapi.qweather.com/v7/weather/now?location={location_id}&key={qkey}"
    res = requests.get(weather_url,timeout=10).json()
    if res.get("code")!="200":
        return "获取失败",25
    now = res["now"]
    weather_text = now["text"]
    temp = int(now["temp"])
    return weather_text, temp


def get_count():
    delta = today - datetime.strptime(start_date, "%Y-%m-%d").date()
    return delta.days


def get_birthday():
    next_birth = datetime.strptime(str(today.year) + "-" + birthday, "%Y-%m-%d").date()
    if next_birth < today:
        next_birth = next_birth.replace(year=next_birth.year + 1)
    return (next_birth - today).days


def get_words():
    try:
        resp = requests.get("https://api.shadiao.pro/chp",timeout=10)
        if resp.status_code == 200:
            return resp.json()['data']['text']
    except Exception:
        pass
    return "愿平安喜乐，万事顺意"


def get_random_color():
    return "#%06x" % random.randint(0, 0xFFFFFF)


client = WeChatClient(app_id, app_secret)
wm = WeChatMessage(client)
wea, temperature = get_weather()

data = {
    "weather":{"value":wea},
    "temperature":{"value":temperature},
    "love_days":{"value":get_count()},
    "birthday_left":{"value":get_birthday()},
    "words":{"value":get_words(), "color":get_random_color()}
}
res = wm.send_template(user_id, template_id, data)
print(res)
