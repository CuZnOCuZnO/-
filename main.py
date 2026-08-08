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
    if not qkey:
        return "未知", 25
    # 固定惠州 LocationID 101280301，不再解析城市名称
    location_id = "101280301"
    try:
        weather_url = f"https://devapi.qweather.com/v7/weather/now?location={location_id}&key={qkey}"
        res = requests.get(weather_url,timeout=10).json()
        print(f"[debug] weather api resp: {res}")
        if res.get("code")!="200":
            return f"天气接口code:{res.get('code')}",25
        now = res["now"]
        weather_text = now["text"]
        temp = int(now["temp"])
        print(f"[debug] weather_text={weather_text}, temp={temp}")
        return weather_text, temp
    except Exception as e:
        print(f"[error] get_weather exception: {str(e)}")
        return "接口异常", 25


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
