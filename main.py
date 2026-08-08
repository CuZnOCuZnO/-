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
    # 惠州经纬度
    lat = 23.12
    lon = 114.42
    code_map = {
        0:"晴天",1:"大部晴朗",2:"局部多云",3:"阴天",
        45:"雾",48:"霜雾",
        51:"小雨",53:"中雨",55:"大雨",
        61:"阵雨",63:"强阵雨",65:"暴雨",
        71:"小雪",73:"中雪",75:"大雪",
        80:"雷阵雨",81:"强雷阵雨",82:"特大雷阵雨"
    }
    # 主接口
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code&timezone=Asia%2FShanghai"
        res = requests.get(url, timeout=15)
        data = res.json()
        curr = data["current"]
        temp = int(curr["temperature_2m"])
        w_code = curr["weather_code"]
        weather_text = code_map.get(w_code, "未知天气")
        print(f"[debug] Open‑Meteo成功 天气:{weather_text},温度:{temp}")
        return weather_text, temp
    except Exception as e:
        print(f"[error]主接口失败 {str(e)}")

    # 兜底备用
    try:
        url2 = "https://wttr.in/Huizhou?format=j1"
        res2 = requests.get(url2,timeout=15).json()
        en_text = res2["current_condition"][0]["weatherDesc"][0]["value"]
        temp2 = int(res2["current_condition"][0]["temp_C"])
        map2 = {"Sunny":"晴天","Clear":"晴朗","Partly cloudy":"局部多云","Cloudy":"多云","Overcast":"阴天","Rain":"下雨","Light rain":"小雨","Heavy rain":"大雨","Mist":"薄雾","Fog":"雾"}
        weather_text2 = map2.get(en_text, en_text)
        print(f"[debug]兜底接口成功 weather={weather_text2},temp={temp2}")
        return weather_text2, temp2
    except Exception as e2:
        print(f"[error]两个接口全部失败 {str(e2)}")
        return "天气获取失败",25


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
