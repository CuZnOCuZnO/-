import os
import sys
import json
import requests
from datetime import datetime, timedelta

# ---------- 读取环境变量 ----------
APP_ID = os.getenv('APP_ID')
APP_SECRET = os.getenv('APP_SECRET')
USER_ID = os.getenv('USER_ID')
TEMPLATE_ID = os.getenv('TEMPLATE_ID')
START_DATE = os.getenv('START_DATE')

# 惠州坐标（可修改）
LATITUDE = 23.1115
LONGITUDE = 114.4152

required = ['APP_ID', 'APP_SECRET', 'USER_ID', 'TEMPLATE_ID', 'START_DATE']
missing = [v for v in required if not os.getenv(v)]
if missing:
    print(f"❌ 缺少环境变量: {missing}")
    sys.exit(1)

# ---------- 天气获取 ----------
def get_weather():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "current_weather": True,
        "hourly": "temperature_2m,relativehumidity_2m,apparent_temperature,weathercode,windspeed_10m,winddirection_10m",
        "timezone": "Asia/Shanghai",
        "forecast_days": 1
    }
    print(f"🌤 请求 Open‑Meteo: {url}?latitude={LATITUDE}&longitude={LONGITUDE}&...")
    resp = requests.get(url, params=params, timeout=10)
    print(f"📦 状态码: {resp.status_code}")
    # 打印完整响应（不要截断）
    print(f"📄 完整原始响应:\n{resp.text}")
    resp.raise_for_status()
    data = resp.json()

    current = data.get('current_weather')
    if not current:
        raise Exception("没有 current_weather 字段")

    # 提取基本字段
    temp = current.get('temperature')
    wind_speed = current.get('windspeed')
    wind_dir = current.get('winddirection')
    weather_code = current.get('weathercode')
    current_time = current.get('time')  # 如 "2026-08-08T15:00"

    # 处理风向
    wind_dir_text = "未知风向"
    if wind_dir is not None:
        dirs = ["北风", "东北风", "东风", "东南风", "南风", "西南风", "西风", "西北风"]
        idx = int(round(wind_dir / 45)) % 8
        wind_dir_text = dirs[idx]

    # 处理天气代码（完整 WMO 映射）
    wmo = {
        0: "晴天", 1: "多云", 2: "多云", 3: "阴天",
        45: "雾", 48: "雾",
        51: "小雨", 53: "小雨", 55: "小雨",
        56: "冻雨", 57: "冻雨",
        61: "小雨", 63: "中雨", 65: "大雨",
        66: "冻雨", 67: "冻雨",
        71: "小雪", 73: "中雪", 75: "大雪",
        77: "雪粒",
        80: "阵雨", 81: "阵雨", 82: "阵雨",
        85: "阵雪", 86: "阵雪",
        95: "雷暴", 96: "雷暴", 99: "雷暴"
    }
    weather_text = wmo.get(weather_code, f"未知天气(代码{weather_code})")

    # 尝试从 hourly 中获取湿度、体感温度（匹配当前小时）
    hourly = data.get('hourly', {})
    times = hourly.get('time', [])
    humidity = None
    feels_like = None

    if times and current_time:
        # 将当前时间字符串转为 datetime，取小时
        try:
            target_dt = datetime.fromisoformat(current_time.replace('T', ' '))
            # 在 times 中找匹配
            for i, t in enumerate(times):
                dt = datetime.fromisoformat(t.replace('T', ' '))
                if dt == target_dt:
                    idx = i
                    break
            else:
                # 没精确匹配，取最后一个（通常就是当前小时）
                idx = len(times) - 1
        except Exception:
            idx = len(times) - 1 if times else -1

        if idx != -1:
            humidity = hourly.get('relativehumidity_2m', [None])[idx] if idx < len(hourly.get('relativehumidity_2m', [])) else None
            feels_like = hourly.get('apparent_temperature', [None])[idx] if idx < len(hourly.get('apparent_temperature', [])) else None

    # 格式化输出
    result = {
        'temp': str(temp) if temp is not None else "无数据",
        'feelsLike': str(feels_like) if feels_like is not None else "无数据",
        'humidity': str(humidity) if humidity is not None else "无数据",
        'wind': f"{wind_dir_text} {wind_speed}km/h" if wind_speed is not None else wind_dir_text,
        'weather': weather_text
    }
    return result

# ---------- 微信函数（与之前相同） ----------
def get_access_token(app_id, secret):
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {"grant_type": "client_credential", "appid": app_id, "secret": secret}
    print("🔑 获取微信 access_token...")
    resp = requests.get(url, params=params, timeout=10)
    print(f"📦 状态码: {resp.status_code}")
    print(f"📄 原始响应: {resp.text}")
    resp.raise_for_status()
    data = resp.json()
    if 'access_token' not in data:
        raise Exception(f"微信返回错误: {data.get('errcode')} - {data.get('errmsg')}")
    return data['access_token']

def send_template_message(access_token, openid, template_id, data_dict):
    url = f"https://api.weixin.qq.com/cgi-bin/message/template/send?access_token={access_token}"
    payload = {"touser": openid, "template_id": template_id, "data": data_dict}
    print("📨 发送模板消息...")
    resp = requests.post(url, json=payload, timeout=10)
    print(f"📦 状态码: {resp.status_code}")
    print(f"📄 原始响应: {resp.text}")
    resp.raise_for_status()
    result = resp.json()
    if result.get('errcode') != 0:
        raise Exception(f"微信返回错误: {result.get('errcode')} - {result.get('errmsg')}")
    print("✅ 模板消息发送成功！")

# ---------- 主流程 ----------
def main():
    print("🚀 开始执行天气推送任务 (Open-Meteo 增强版)")

    weather = get_weather()
    print(f"✅ 解析后的天气数据: {weather}")

    # 计算相恋天数
    try:
        start = datetime.strptime(START_DATE, "%Y-%m-%d")
        love_days = (datetime.now().date() - start.date()).days
    except ValueError:
        print(f"❌ START_DATE 格式错误: {START_DATE}")
        sys.exit(1)

    # 组装模板数据
    data = {
        "date": {"value": datetime.now().strftime("%Y-%m-%d")},
        "temp": {"value": weather['temp']},
        "feels": {"value": weather['feelsLike']},
        "hum": {"value": weather['humidity']},
        "wind": {"value": weather['wind']},
        "weather": {"value": weather['weather']},
        "loveDay": {"value": str(love_days)}
    }

    token = get_access_token(APP_ID, APP_SECRET)
    send_template_message(token, USER_ID, TEMPLATE_ID, data)
    print("🎉 任务执行完毕！")

if __name__ == "__main__":
    main()
