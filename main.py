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

user_id = os.environ["USER_ID"]
template_id = os.environ["TEMPLATE_ID"]


def get_weather():
    try:
        # wttr.in 惠州，无需key，海外服务器可访问
        url = "https://wttr.in/Huizhou?format=j1"
        res = requests.get(url, timeout=12).json()
        weather_text = res["current_condition"][0]["weatherDesc"][0]["value"]
        temp = int(res["current_condition"][0]["temp_C"])
        print(f"[debug] weather_text={weather_text}, temp={temp}")
        return weather_text, temp
    except Exception as e:
        print(f"[error] get weather exception: {str(e)}")
        return "天气获取失败", 25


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
