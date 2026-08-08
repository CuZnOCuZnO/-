from datetime import date, datetime
import math
from wechatpy import WeChatClient
from wechatpy.client.api import WeChatMessage, WeChatTemplate
import requests
import os
import random

# 基础时间定义
today = datetime.now().date()

# 读取环境变量
start_date = os.environ['START_DATE']
birthday = os.environ['BIRTHDAY']
app_id = os.environ["APP_ID"]
app_secret = os.environ["APP_SECRET"]
qkey = os.environ.get("QFWEATHER_KEY", "")
user_id = os.environ["USER_ID"]
template_id = os.environ["TEMPLATE_ID"]

# 固定城市为惠州，不再读取CITY环境变量
def get_weather():
    # 密钥为空直接返回兜底数据
    if not qkey:
        return "晴", 26
    # 固定城市：惠州
    city_name = "惠州"
    try:
        # 1.查询城市ID
        loc_url = f"https://geoapi.qweather.com/v2/city/lookup?location={city_name}&key={qkey}"
        loc_res = requests.get(loc_url, timeout=12).json()
        if loc_res.get("code") != "200":
            return "天气获取失败", 26
        city_id = loc_res["location"][0]["id"]

        # 2.查询实时天气
        weather_url = f"https://devapi.qweather.com/v7/weather/now?location={city_id}&key={qkey}"
        weather_res = requests.get(weather_url, timeout=12).json()
        if weather_res.get("code") != "200":
            return "天气获取失败", 26

        weather_info = weather_res["now"]
        weather_condition = weather_info["text"]
        temperature_num = int(weather_info["temp"])
        return weather_condition, temperature_num
    except Exception:
        # 任意网络/接口异常，兜底固定值，不会程序报错终止
        return "晴", 26

# 计算相恋天数
def get_count():
    start = datetime.strptime(start_date, "%Y-%m-%d").date()
    return (today - start).days

# 计算生日倒计时
def get_birthday():
    birth = datetime.strptime(f"{today.year}-{birthday}", "%Y-%m-%d").date()
    if birth < today:
        birth = birth.replace(year=today.year + 1)
    return (birth - today).days

# 情话接口，防无限递归、超时兜底
def get_words():
    try:
        resp = requests.get("https://api.shadiao.pro/chp", timeout=10)
        if resp.status_code == 200:
            return resp.json()['data']['text']
    except:
        pass
    return "岁岁常欢愉，万事皆胜意"

# 随机字体颜色
def get_random_color():
    return "#%06x" % random.randint(0, 0xFFFFFF)

# 执行推送
if __name__ == "__main__":
    client = WeChatClient(app_id, app_secret)
    wm = WeChatMessage(client)
    weather_text, temp_num = get_weather()
    # 打印日志，方便排查温度是否正常获取
    print(f"【调试日志】惠州天气：{weather_text}，当前温度：{temp_num}℃")

    send_data = {
        "weather": {"value": weather_text},
        "temperature": {"value": f"{temp_num}℃"},
        "love_days": {"value": get_count()},
        "birthday_left": {"value": get_birthday()},
        "words": {"value": get_words(), "color": get_random_color()}
    }
    result = wm.send_template(user_id, template_id, send_data)
    print("推送结果：", result)
