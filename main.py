from datetime import date, datetime
import math
from wechatpy import WeChatClient
from wechatpy.client.api import WeChatMessage, WeChatTemplate
import requests
import os
import random

today = datetime.now().date()
start_date = os.environ['START_DATE']
birthday = os.environ['BIRTHDAY']

app_id = os.environ["APP_ID"]
app_secret = os.environ["APP_SECRET"]
qkey = os.environ.get("QFWEATHER_KEY","")

user_id = os.environ["USER_ID"]
template_id = os.environ["TEMPLATE_ID"]


def get_weather():
    location_id = "101280301"  #惠州
    if not qkey:
        return "未配置和风密钥", "未知"
    try:
        url = f"https://devapi.qweather.com/v7/weather/now?location={location_id}&key={qkey}"
        resp = requests.get(url, timeout=15)
        data = resp.json()
        print(f"【debug和风返回】{data}")
        if data.get("code") != "200":
            return f"天气错误{data.get('code')}", "未知"
        real_now = data["now"]
        weather_txt = real_now["text"]
        temperature = str(int(real_now["temp"]))
        return weather_txt, temperature
    except Exception as err:
        print(f"【天气接口异常】{err}")
        return "天气获取失败", "未知"


def get_count():
    delta = today - datetime.strptime(start_date, "%Y-%m-%d").date()
    return delta.days


def get_birthday():
    next_birth = datetime.strptime(f"{today.year}-{birthday}","%Y-%m-%d")
    if next_birth.date() < today:
        next_birth = datetime.strptime(f"{today.year+1}-{birthday}","%Y-%m-%d")
    return (next_birth.date() - today).days


def get_words():
    try:
        r = requests.get("https://api.shadiao.pro/chp",timeout=10)
        if r.status_code == 200:
            return r.json()["data"]["text"]
    except Exception:
        pass
    return "愿平安喜乐，万事顺遂。"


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
print("推送返回结果：", res)
