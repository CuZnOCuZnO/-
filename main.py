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

# 注意：不再需要 HEFENG_KEY 和 CITY，改用固定坐标
# 惠州坐标（约）
LATITUDE = 23.1115
LONGITUDE = 114.4152

# 必要变量检查
required_vars = {
    'APP_ID': APP_ID,
    'APP_SECRET': APP_SECRET,
    'USER_ID': USER_ID,
    'TEMPLATE_ID': TEMPLATE_ID,
    'START_DATE': START_DATE
}
missing = [k for k, v in required_vars.items() if not v]
if missing:
    print(f"❌ 缺少环境变量: {', '.join(missing)}")
    sys.exit(1)

# ---------- 工具函数 ----------
def get_weather():
    """
    使用 Open-Meteo 免费天气 API（无需 Key）
    文档：https://open-meteo.com/en/docs
    """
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
    try:
        resp = requests.get(url, params=params, timeout=10)
        print(f"📦 状态码: {resp.status_code}")
        print(f"📄 原始响应文本（前500字符）:\n{resp.text[:500]}")
        resp.raise_for_status()
        data = resp.json()

        # 检查是否有 current_weather
        current = data.get('current_weather')
        if not current:
            raise Exception("Open‑Meteo 返回数据中没有 current_weather")

        # 获取当前时间的小时索引（用于查 hourly 数据）
        current_time_str = current.get('time')  # 如 "2026-08-08T15:00"
        if not current_time_str:
            raise Exception("没有当前时间")
        # 转为 datetime 对象，取小时
        current_hour = datetime.fromisoformat(current_time_str.replace('T', ' ')).hour

        # 在 hourly 数组中找到对应小时的湿度、体感温度、风向、天气代码
        hourly = data.get('hourly', {})
        times = hourly.get('time', [])
        # 找到时间索引（精确匹配当前小时）
        try:
            # 将 times 转为 datetime 列表，匹配 current_time_str（按小时）
            target_time = datetime.fromisoformat(current_time_str.replace('T', ' '))
            idx = -1
            for i, t in enumerate(times):
                dt = datetime.fromisoformat(t.replace('T', ' '))
                if dt == target_time:
                    idx = i
                    break
            if idx == -1:
                # 如果没精确匹配，取最后一个（即当前小时）
                idx = len(times) - 1
        except Exception:
            idx = -1
            # 降级：取最后一个
            if times:
                idx = len(times) - 1

        if idx == -1 or idx >= len(times):
            raise Exception("无法匹配小时数据")

        # 提取所需字段
        humidity = hourly.get('relativehumidity_2m', [None])[idx] if hourly.get('relativehumidity_2m') else None
        feels_like = hourly.get('apparent_temperature', [None])[idx] if hourly.get('apparent_temperature') else None
        wind_speed = current.get('windspeed')  # km/h
        wind_dir = current.get('winddirection')  # 度
        weather_code = current.get('weathercode')

        # 将天气代码转为文字描述（简易映射）
        wmo_codes = {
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
        weather_text = wmo_codes.get(weather_code, "未知天气")

        # 风向文字转换
        wind_dir_text = "未知"
        if wind_dir is not None:
            dirs = ["北风", "东北风", "东风", "东南风", "南风", "西南风", "西风", "西北风"]
            idx_dir = int(round(wind_dir / 45)) % 8
            wind_dir_text = dirs[idx_dir]

        result = {
            'temp': current.get('temperature'),          # 温度
            'feelsLike': feels_like,                    # 体感温度
            'humidity': humidity,                       # 湿度
            'wind': f"{wind_dir_text} {wind_speed}km/h" if wind_speed else wind_dir_text,
            'weather': weather_text
        }
        # 处理 None 值，转成字符串
        for k, v in result.items():
            if v is None:
                result[k] = "无数据"
            elif isinstance(v, (int, float)):
                result[k] = str(v)

        return result

    except requests.exceptions.RequestException as e:
        print(f"❌ 请求 Open‑Meteo 失败: {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ 返回非JSON格式: {resp.text[:200]}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 处理天气数据出错: {e}")
        sys.exit(1)

def get_access_token(app_id, secret):
    """获取微信 access_token"""
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {
        "grant_type": "client_credential",
        "appid": app_id,
        "secret": secret
    }
    print("🔑 获取微信 access_token...")
    try:
        resp = requests.get(url, params=params, timeout=10)
        print(f"📦 状态码: {resp.status_code}")
        print(f"📄 原始响应: {resp.text}")
        resp.raise_for_status()
        data = resp.json()
        if 'access_token' not in data:
            raise Exception(f"微信返回错误: {data.get('errcode')} - {data.get('errmsg')}")
        return data['access_token']
    except Exception as e:
        print(f"❌ 获取 access_token 失败: {e}")
        sys.exit(1)

def send_template_message(access_token, openid, template_id, data_dict):
    """发送模板消息"""
    url = f"https://api.weixin.qq.com/cgi-bin/message/template/send?access_token={access_token}"
    payload = {
        "touser": openid,
        "template_id": template_id,
        "data": data_dict
    }
    print("📨 发送模板消息...")
    try:
        resp = requests.post(url, json=payload, timeout=10)
        print(f"📦 状态码: {resp.status_code}")
        print(f"📄 原始响应: {resp.text}")
        resp.raise_for_status()
        result = resp.json()
        if result.get('errcode') != 0:
            raise Exception(f"微信返回错误: {result.get('errcode')} - {result.get('errmsg')}")
        print("✅ 模板消息发送成功！")
        return True
    except Exception as e:
        print(f"❌ 发送模板消息失败: {e}")
        sys.exit(1)

# ---------- 主流程 ----------
def main():
    print("🚀 开始执行天气推送任务 (Open-Meteo)...")

    # 1. 获取天气
    weather = get_weather()
    print(f"✅ 天气数据: {weather}")

    # 2. 计算相恋天数
    try:
        start = datetime.strptime(START_DATE, "%Y-%m-%d")
        today = datetime.now().date()
        love_days = (today - start.date()).days
        if love_days < 0:
            print(f"⚠️ 警告: START_DATE 是未来日期，天数将为负值: {love_days}")
    except ValueError:
        print(f"❌ START_DATE 格式错误，应为 YYYY-MM-DD，当前: {START_DATE}")
        sys.exit(1)

    # 3. 组装模板数据（严格匹配微信模板变量）
    data = {
        "date": {"value": datetime.now().strftime("%Y-%m-%d")},
        "temp": {"value": weather['temp']},
        "feels": {"value": weather['feelsLike']},
        "hum": {"value": weather['humidity']},
        "wind": {"value": weather['wind']},
        "weather": {"value": weather['weather']},
        "loveDay": {"value": str(love_days)}
    }

    # 4. 获取 access_token
    token = get_access_token(APP_ID, APP_SECRET)

    # 5. 发送模板消息（单人）
    send_template_message(token, USER_ID, TEMPLATE_ID, data)

    print("🎉 任务执行完毕！")

if __name__ == "__main__":
    main()
