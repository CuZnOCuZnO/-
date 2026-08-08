from datetime import date, datetime
import math
from wechatpy import WeChatClient
from wechatpy.client.api import WeChatMessage, WeChatTemplate
import requests
import os
import random

today = datetime.now().date()
start_date = os.environ['START_DATE']
# 不再需要 CITY 环境变量，直接固定为惠州
birthday = os.environ['BIRTHDAY']

app_id = os.environ["APP_ID"]
app_secret = os.environ["APP_SECRET"]
qkey = os.environ.get("QFWEATHER_KEY", "")

user_id = os.environ["USER_ID"]
template_id = os.environ["TEMPLATE_ID"]


def get_weather():
    """
    固定获取惠州的实时天气和温度
    如果 KEY 无效或请求失败，返回 ("获取失败", 25)
    """
    if not qkey:
        print("⚠️ 错误：QFWEATHER_KEY 未设置")
        return "未知", 25

    # 直接使用城市名 "惠州" 查询，无需先查 location_id
    weather_url = f"https://devapi.qweather.com/v7/weather/now?location=惠州&key={qkey}"
    try:
        res = requests.get(weather_url, timeout=10).json()
        # 检查返回码
        if res.get("code") != "200":
            print("❌ 天气接口返回错误:", res)
            return "获取失败", 25

        now = res["now"]
        weather_text = now["text"]   # 例如：晴、多云
        temp = int(now["temp"])      # 温度（摄氏度）
        return weather_text, temp
    except Exception as e:
        print("❌ 请求天气异常:", e)
        return "获取失败", 25


def get_count():
    """计算恋爱天数"""
    delta = today - datetime.strptime(start_date, "%Y-%m-%d").date()
    return delta.days


def get_birthday():
    """计算距离下一个生日的天数"""
    next_birth = datetime.strptime(str(today.year) + "-" + birthday, "%Y-%m-%d").date()
    if next_birth < today:
        next_birth = next_birth.replace(year=next_birth.year + 1)
    return (next_birth - today).days


def get_words():
    """从 api.shadiao.pro 获取每日情话，失败时返回默认文案"""
    try:
        resp = requests.get("https://api.shadiao.pro/chp", timeout=10)
        if resp.status_code == 200:
            return resp.json()['data']['text']
    except Exception:
        pass
    return "愿平安喜乐，万事顺意"


def get_random_color():
    """生成随机十六进制颜色"""
    return "#%06x" % random.randint(0, 0xFFFFFF)


# ---------- 主程序 ----------
client = WeChatClient(app_id, app_secret)
wm = WeChatMessage(client)

wea, temperature = get_weather()

data = {
    "weather": {"value": wea},
    "temperature": {"value": temperature},
    "love_days": {"value": get_count()},
    "birthday_left": {"value": get_birthday()},
    "words": {"value": get_words(), "color": get_random_color()}
}

res = wm.send_template(user_id, template_id, data)
print("✅ 发送结果：", res)
